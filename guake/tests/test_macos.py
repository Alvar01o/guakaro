# pylint: disable=redefined-outer-name,import-outside-toplevel
import os
import plistlib
import subprocess
import sys
import tempfile

from pathlib import Path
from threading import Thread

import gi
import pytest

from guake.macos import IS_MACOS

if not IS_MACOS:
    pytest.skip("macOS only", allow_module_level=True)

gi.require_version("Gtk", "3.0")
from gi.repository import GLib
from gi.repository import Gio
from gi.repository import Gtk

from guake.common import pixmapfile
from guake.macos import animation
from guake.macos import application
from guake.macos import branding
from guake.macos import dbus
from guake.macos import environment
from guake.macos import hotkeys
from guake.macos import launcher
from guake.macos import login_item
from guake.macos import notifications
from guake.macos import process
from guake.macos import resize
from guake.macos import settings
from guake.macos import welcome
from guake.paths import SCHEMA_DIR


def test_process(tmp_path):
    with subprocess.Popen(["/bin/sleep", "10"], cwd=tmp_path) as child:
        try:
            assert process.get_process_cwd(child.pid) == os.path.realpath(tmp_path)
            assert process.get_process_name(child.pid) == "sleep"
        finally:
            child.kill()
    assert process.get_process_cwd(-1) is None
    assert process.get_process_name(-1) is None


# Remote control


class Service(dbus.service.Object):
    @dbus.service.method("test", in_signature="ss", out_signature="s")
    def join(self, first, second):
        return first + second

    @dbus.service.method("test")
    def no_result(self):
        return object()

    @dbus.service.method("test")
    def fail(self):
        raise ValueError("oops")

    def private(self):
        pass


@pytest.fixture
def service(monkeypatch):
    # The path of a Unix socket is limited to 104 characters, so tmp_path is not suitable
    with tempfile.TemporaryDirectory(prefix="guakaro-", dir="/tmp") as runtime_dir:
        monkeypatch.setenv("GUAKARO_RUNTIME_DIR", runtime_dir)
        bus_name = dbus.service.BusName("test")
        yield Service(bus_name, "/test")
        bus_name.close()


def call_remote(method, *args):
    """Call from another thread, as the server runs in the main loop of this one."""
    result = []

    def run():
        try:
            remote = dbus.SessionBus().get_object("test", "/test")
            result.append(getattr(remote, method)(*args))
        except dbus.DBusException as ex:
            result.append(ex)

    thread = Thread(target=run)
    thread.start()
    while thread.is_alive():
        GLib.MainContext.default().iteration(False)
        thread.join(0.001)
    return result[0]


def test_remote_call(service):
    assert call_remote("join", "ñandú ", "'; \"\n") == "ñandú '; \"\n"
    assert call_remote("no_result") is None


@pytest.mark.parametrize("method", ["fail", "private", "missing"])
def test_remote_error(service, method):
    assert isinstance(call_remote(method), dbus.DBusException)


def test_only_remote_methods_are_exposed(service):
    # pylint: disable=protected-access
    assert "error" in service._dispatch({"method": "__init__"})
    assert "error" in service._dispatch({})


def test_single_instance(service):
    with pytest.raises(dbus.DBusException):
        dbus.service.BusName("test")


def test_no_running_instance(tmp_path, monkeypatch):
    monkeypatch.setenv("GUAKARO_RUNTIME_DIR", str(tmp_path))
    with pytest.raises(dbus.DBusException):
        dbus.SessionBus().get_object("test", "/test")


# Hot keys


@pytest.mark.parametrize(
    "accelerator, expected",
    [
        ("F12", (111, 0)),
        ("<Primary>F1", (122, 1 << 8)),
        ("<Control><Alt><Shift>space", (49, (1 << 12) | (1 << 11) | (1 << 9))),
        ("", None),
        ("disabled", None),
    ],
)
def test_parse_accelerator(accelerator, expected):
    assert hotkeys.parse_accelerator(accelerator) == expected


def test_bind():
    keys = hotkeys.Hotkeys()
    keys.init()
    assert keys.bind("<Control><Alt><Shift>F12", print)
    keys.unbind("<Control><Alt><Shift>F12")
    keys.unbind("not bound")
    assert not keys.bind("", print)


# Settings


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    return tmp_path


@pytest.fixture
def schemas():
    settings.compile_schemas(SCHEMA_DIR)
    return Gio.SettingsSchemaSource.new_from_directory(SCHEMA_DIR, None, False)


def test_only_outdated_schemas_are_compiled(tmp_path, mocker):
    run = mocker.patch("guake.macos.settings.compile_schemas")
    schema = tmp_path / "test.gschema.xml"
    schema.touch()
    settings.compile_outdated_schemas(tmp_path)
    assert run.call_count == 1
    (tmp_path / "gschemas.compiled").touch()
    settings.compile_outdated_schemas(tmp_path)
    assert run.call_count == 1
    os.utime(schema, (4e9, 4e9))
    settings.compile_outdated_schemas(tmp_path)
    assert run.call_count == 2


def test_settings_are_stored_in_a_file(config, schemas):
    general = Gio.Settings.new_full(
        schemas.lookup("guake.general", False), settings.settings_backend(), None
    )
    assert general.get_boolean("use-login-shell")
    general.set_int("window-height", 42)
    Gio.Settings.sync()
    assert "window-height=42" in (config / "guakaro" / "settings.ini").read_text()


def test_default_shortcuts_are_valid_and_unique(config, schemas):
    schema = schemas.lookup("guake.keybindings.local", False)
    local = Gio.Settings.new_full(schema, settings.settings_backend(), None)
    seen = {}
    for name in schema.list_keys():
        accelerator = local.get_string(name)
        if not accelerator:
            continue
        parsed = tuple(Gtk.accelerator_parse(accelerator))
        assert parsed[0], f"{name}: {accelerator} is not valid"
        assert parsed not in seen, f"{name} and {seen.get(parsed)} use {accelerator}"
        seen[parsed] = name


def test_restore_preferences_merges(config, tmp_path):
    target = settings.settings_file()
    target.parent.mkdir()
    target.write_text("[general]\nwindow-height=42\nwindow-width=80\n")
    saved = tmp_path / "saved.ini"
    saved.write_text("[general]\nwindow-height=60\n\n[style/font]\nstyle='Menlo 15'\n")
    settings.restore_preferences(saved)
    content = target.read_text()
    assert "window-height=60" in content
    assert "window-width=80" in content
    assert "style='Menlo 15'" in content


# Others


def test_login_item(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    login_item.refresh(False)
    assert not login_item.agent_file().exists()
    login_item.refresh(True)
    agent = plistlib.loads(login_item.agent_file().read_bytes())
    assert agent["ProgramArguments"] == [sys.executable, "-I", "-m", "guake.main"]
    login_item.refresh(False)
    assert not login_item.agent_file().exists()


def test_login_item_survives_homebrew_upgrades(monkeypatch):
    prefix = "/opt/homebrew"
    monkeypatch.setattr(sys, "executable", f"{prefix}/Cellar/guakaro/0.1.1/libexec/bin/python")
    assert login_item.python_path() == f"{prefix}/opt/guakaro/libexec/bin/python"
    monkeypatch.setattr(sys, "executable", "/src/guakaro/.venv/bin/python")
    assert login_item.python_path() == "/src/guakaro/.venv/bin/python"


def test_notification_markup():
    assert notifications.plain_text("press <b>F12</b> &lt;now&gt;") == "press F12 <now>"
    assert notifications.plain_text(None) == ""


@pytest.mark.parametrize(
    "system, expected", [("es_ES", "es_ES.UTF-8"), ("en_PY", "en_US.UTF-8"), ("", "en_US.UTF-8")]
)
def test_environment(monkeypatch, system, expected):
    for name in ("LC_ALL", "LC_CTYPE", "LANG"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(environment, "_system_language", lambda: system)
    environment.setup_environment()
    assert os.environ.pop("LANG") == expected
    monkeypatch.setenv("LC_CTYPE", "UTF-8")
    environment.setup_environment()
    assert "LANG" not in os.environ


def test_schema_overrides_exist():
    assert Path(settings.OVERRIDES).is_file()


def test_no_monitor(mocker):
    from guake.utils import RectCalculator

    mocker.patch.object(RectCalculator, "get_final_window_monitor", return_value=None)
    settings_mock = mocker.MagicMock()
    settings_mock.general.get_int.return_value = 50
    window = Gtk.Window()
    window.resize(640, 480)
    rect = RectCalculator.set_final_window_rect(settings_mock, window)
    assert rect.width > 0 and rect.height > 0
    window.destroy()


# Starting from a shell


@pytest.mark.parametrize(
    "terminal,verbose,foreground,expected",
    [
        (True, False, False, True),
        (False, False, False, False),
        (True, True, False, False),
        (True, False, True, False),
    ],
)
def test_should_detach(monkeypatch, terminal, verbose, foreground, expected):
    monkeypatch.setattr(sys, "stdout", type("Output", (), {"isatty": lambda self: terminal})())
    monkeypatch.delenv("GUAKARO_FOREGROUND", raising=False)
    if foreground:
        monkeypatch.setenv("GUAKARO_FOREGROUND", "1")
    assert launcher.should_detach(verbose) is expected


def test_start_detached_reports_a_failed_start(monkeypatch, tmp_path):
    monkeypatch.setenv("GUAKARO_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(sys, "executable", "/usr/bin/false")
    assert launcher.start_detached() is None


# Status icon


def test_status_item_follows_the_menu_bar():
    icon = Gtk.StatusIcon()
    icon.set_from_file(pixmapfile("guake-tray.png"))
    try:
        assert application.setup_status_item(pixmapfile("guakaro-menubar.png"), 18)
        assert not application.setup_status_item("/does/not/exist.png", 18)
    finally:
        icon.set_visible(False)


def test_start_detached_ignores_the_code_of_the_shell(monkeypatch, tmp_path):
    # https://github.com/Guake/guake/issues/909
    popen = {}

    def fake_popen(command, **options):
        popen.update(options, command=command)
        raise OSError

    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    with monkeypatch.context() as patch:
        patch.setattr(launcher.subprocess, "Popen", fake_popen)
        with pytest.raises(OSError):
            launcher.start_detached()
    assert "PYTHONPATH" not in popen["env"]
    (tmp_path / "uuid.py").write_text("print('wrong code')")
    output = subprocess.run(
        [*popen["command"], "--version"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "wrong code" not in output


# Animation

SCREEN = (0, 0, 1000, 800)


@pytest.mark.parametrize(
    "frame,screens,from_bottom,expected",
    [
        ((0, 400, 1000, 400), [SCREEN], False, 400),
        ((0, 0, 1000, 300), [SCREEN], True, -300),
        # It would be seen in the other monitor
        ((0, 400, 1000, 400), [SCREEN, (0, 800, 1000, 800)], False, 0),
        ((0, 0, 1000, 300), [SCREEN, (0, -800, 1000, 800)], True, 0),
        # The other monitor is not in the way
        ((0, 400, 1000, 400), [SCREEN, (1000, 0, 1000, 1600)], False, 400),
        ((0, 400, 1000, 400), [SCREEN, (0, 800, 1000, 800)], True, -400),
    ],
)
def test_hidden_offset(frame, screens, from_bottom, expected):
    assert animation.hidden_offset(frame, screens, from_bottom) == expected


def run_main_loop(milliseconds):
    loop = GLib.MainLoop()
    GLib.timeout_add(milliseconds, loop.quit)
    loop.run()


def test_slide_animation():
    window = Gtk.Window(decorated=False)
    window.set_default_size(300, 200)
    window.move(100, 100)
    window.show()
    run_main_loop(300)
    slide = animation.SlideAnimation(window)
    ns_window = application.get_ns_window(window)
    home = animation.get_frame(ns_window)
    hidden = []

    slide.slide_out(60, False, lambda: hidden.append(animation.get_frame(ns_window)))
    run_main_loop(250)
    assert (
        hidden[0][1] >= home[1] + home[3]
        or animation.hidden_offset(home, animation.get_screens(), False) == 0
    )
    # It comes back to its place, where it will be shown the next time
    assert animation.get_frame(ns_window) == home
    assert not slide.is_running()
    window.destroy()


# Height


@pytest.mark.parametrize(
    "movement,at_bottom,expected",
    [
        (100, False, 500),
        (-100, False, 300),
        (-100, True, 500),
        (900, False, 800),
        (-900, False, 80),
    ],
)
def test_dragged_height(movement, at_bottom, expected):
    assert resize.dragged_height(400, movement, 800, at_bottom) == expected


# Name


def test_rename():
    assert branding.rename("Start Guake at login") == "Start Guakaro at login"
    assert branding.rename("guake-toggle and .guake.yml in Guakaro") == (
        "guake-toggle and .guake.yml in Guakaro"
    )


def test_rename_widgets_keeps_the_markup():
    label = Gtk.Label()
    label.set_markup("<b>Guake</b> properties")
    window = Gtk.Window(title="Guake Preferences")
    branding.rename_widgets([label, window])
    assert label.get_label() == "<b>Guakaro</b> properties"
    assert label.get_text() == "Guakaro properties"
    assert window.get_title() == "Guakaro Preferences"


# Welcome


def test_first_run(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert welcome.is_first_run()
    settings.settings_file().parent.mkdir(parents=True)
    settings.settings_file().write_text("[general]\n")
    assert not welcome.is_first_run()


def test_describe_shortcut():
    assert welcome.describe_shortcut("F12", True) == "fn + F12"
    assert welcome.describe_shortcut("F12", False) == "F12"
    assert welcome.describe_shortcut("<Alt>space", True) == "Option (⌥) + Space"
