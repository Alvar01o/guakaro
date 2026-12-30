# -*- coding: utf-8 -*-
# pylint: disable=redefined-outer-name

import json
import os
import time
import uuid

from pathlib import Path

import pytest

import guake.guake_app

from guake.common import pixmapfile
from guake.guake_app import Guake
from guake.main import run_startup_script


@pytest.fixture
def g(mocker, fs):
    mocker.patch("guake.guake_app.Guake.get_xdg_config_directory", return_value=Path("/foobar"))
    mocker.patch("guake.guake_app.shutil.copy", create=True)
    mocker.patch("guake.guake_app.notifier.showMessage", create=True)
    mocker.patch("guake.guake_app.traceback.print_exc", create=True)
    fs.pause()
    g = Guake()
    fs.add_real_file(pixmapfile("guake-notification.png"))
    fs.add_real_file(pixmapfile("guakaro-menubar.png"))
    fs.resume()
    return g


# Accel Test


def test_accel_search_terminal(g):
    nb = g.get_notebook()
    page = nb.get_nth_page(0)
    assert not page.search_revealer.get_reveal_child()

    g.accel_search_terminal()
    assert page.search_revealer.get_reveal_child()


def test_accel_search_terminal_debounce(g):
    nb = g.get_notebook()
    page = nb.get_nth_page(0)
    assert not page.search_revealer.get_reveal_child()

    g.prev_accel_search_terminal_time = time.time()
    g.accel_search_terminal()
    assert not page.search_revealer.get_reveal_child()


def test_accel_quit_without_prompt(mocker, g):
    # Disable quit prompt
    mocker.patch.object(g.settings.general, "get_boolean", return_value=False)
    mocker.patch("guake.guake_app.Gtk.main_quit")

    g.accel_quit()
    assert guake.guake_app.Gtk.main_quit.call_count == 1


def test_accel_quit_with_prompt(mocker, g):
    # Enable quit prompt
    mocker.patch.object(g.settings.general, "get_boolean", return_value=True)
    mocker.patch("guake.guake_app.PromptQuitDialog")
    mocker.patch("guake.guake_app.Gtk.main_quit")

    g.accel_quit()
    assert guake.guake_app.Gtk.main_quit.call_count == 1


# Save/Restore Tabs


def test_guake_restore_tabs(g, fs):
    d1 = fs.create_dir("/foobar/foo")
    d2 = fs.create_dir("/foobar/bar")
    d3 = fs.create_dir("/foobar/foo/foo")
    d4 = fs.create_dir("/foobar/foo/bar")
    session = {
        "schema_version": 1,
        "timestamp": 1556092197,
        "workspace": {
            "0": [
                [
                    {"directory": d1.path, "label": "1", "custom_label_set": True},
                    {"directory": d2.path, "label": "2", "custom_label_set": True},
                    {"directory": d3.path, "label": d3.path, "custom_label_set": False},
                ]
            ],
            "1": [[{"directory": d4.path, "label": "4", "custom_label_set": True}]],
        },
    }

    fn = fs.create_file("/foobar/session.json")
    with open(fn.path, "w", encoding="utf-8") as f:
        f.write(json.dumps(session))

    g.restore_tabs(fn.name)
    nb = g.notebook_manager.get_notebook(0)
    assert nb.get_n_pages() == 3
    assert nb.get_tab_text_index(0) == "1"
    assert nb.get_tab_text_index(1) == "2"

    nb = g.notebook_manager.get_notebook(1)
    assert nb.get_n_pages() == 1
    assert nb.get_tab_text_index(0) == "4"


def test_guake_restore_tabs_json_without_schema_version(g, fs):
    guake.guake_app.notifier.showMessage.reset_mock()

    fn = fs.create_file("/foobar/bar.json")
    with open(fn.path, "w", encoding="utf-8") as f:
        f.write("{}")

    g.restore_tabs(fn.name)
    assert guake.guake_app.notifier.showMessage.call_count == 1


def test_guake_restore_tabs_with_higher_schema_version(g, fs):
    guake.guake_app.notifier.showMessage.reset_mock()

    fn = fs.create_file("/foobar/bar.json")
    with open(fn.path, "w", encoding="utf-8") as f:
        f.write('{"schema_version": 2147483647}')

    g.restore_tabs(fn.name)
    assert guake.guake_app.notifier.showMessage.call_count == 1


def test_guake_restore_tabs_json_broken_session_file(g, fs):
    guake.guake_app.notifier.showMessage.reset_mock()
    fn = fs.create_file("/foobar/foobar.json")
    with open(fn.path, "w", encoding="utf-8") as f:
        f.write("{")

    g.restore_tabs(fn.name)
    assert guake.guake_app.shutil.copy.call_count == 1
    assert guake.guake_app.notifier.showMessage.call_count == 1


def test_guake_restore_tabs_schema_broken_session_file(g, fs):
    guake.guake_app.notifier.showMessage.reset_mock()

    fn = fs.create_file("/foobar/bar.json")
    d = fs.create_dir("/foobar/foo")
    with open(fn.path, "w", encoding="utf-8") as f:
        f.write(f'{{"schema_version": 1, "workspace": {{"0": [[{{"directory": "{d.path}"}}]]}}}}')

    g.restore_tabs(fn.name)
    assert guake.guake_app.shutil.copy.call_count == 1
    assert guake.guake_app.traceback.print_exc.call_count == 1


def test_guake_save_tabs_and_restore(mocker, g, fs):
    # Disable auto save
    mocker.patch.object(g.settings.general, "get_boolean", return_value=False)

    # Save
    assert not os.path.exists("/foobar/session.json")
    g.add_tab()
    g.rename_current_tab("foobar", True)
    g.add_tab()
    g.rename_current_tab("python", True)
    assert g.get_notebook().get_n_pages() == 3

    g.save_tabs()
    assert os.path.exists("/foobar")
    assert os.path.exists("/foobar/session.json")

    # Restore prepare
    g.close_tab()
    g.close_tab()
    assert g.get_notebook().get_n_pages() == 1

    # Restore
    g.restore_tabs()
    nb = g.get_notebook()
    assert nb.get_n_pages() == 3
    assert nb.get_tab_text_index(1) == "foobar"
    assert nb.get_tab_text_index(2) == "python"


def test_guake_save_tabs_is_atomic(mocker, g, fs):
    # save_tabs must write via a temp file + os.replace so an unclean shutdown
    # can never leave a half-written session.json. After a successful save the
    # real file is valid JSON and no leftover temp file remains. Both the temp
    # file and its directory are fsynced, so the rename survives power loss.
    mocker.patch.object(g.settings.general, "get_boolean", return_value=False)
    fsync = mocker.spy(os, "fsync")

    g.save_tabs()

    assert fsync.call_count == 2
    assert os.path.exists("/foobar/session.json")
    assert not os.path.exists("/foobar/session.json.tmp")
    with open("/foobar/session.json", encoding="utf-8") as f:
        config = json.load(f)
    assert "schema_version" in config


def test_guake_save_tabs_interrupted_keeps_old_session(mocker, g, fs):
    # A save that dies mid-write (here: json.dump fails after a partial write)
    # must leave the previous session.json untouched.
    mocker.patch.object(g.settings.general, "get_boolean", return_value=False)
    old = '{"schema_version": 1, "timestamp": 0, "workspace": {}}'
    fs.create_file("/foobar/session.json", contents=old)

    def partial_dump(obj, f, **kwargs):
        f.write('{"schema_version": ')
        raise OSError("simulated crash")

    mocker.patch("guake.guake_app.json.dump", side_effect=partial_dump)

    with pytest.raises(OSError):
        g.save_tabs()

    with open("/foobar/session.json", encoding="utf-8") as f:
        assert f.read() == old


def test_guake_save_tabs_filename_with_subdir(mocker, g, fs):
    mocker.patch.object(g.settings.general, "get_boolean", return_value=False)
    fs.create_dir("/foobar/profiles")

    g.save_tabs("profiles/session.json")

    assert os.path.exists("/foobar/profiles/session.json")
    assert not os.path.exists("/foobar/profiles/session.json.tmp")


def test_guake_hide_tab_bar_if_one_tab(mocker, g, fs):
    # Set hide-tabs-if-one-tab to True
    mocker.patch.object(g.settings.general, "get_boolean", return_value=True)

    g.settings.general.set_boolean("hide-tabs-if-one-tab", True)
    assert g.get_notebook().get_n_pages() == 1
    assert g.get_notebook().get_property("show-tabs") is False


def test_load_cwd_guake_yml_not_found_error(g):
    vte = g.get_notebook().get_current_terminal()
    assert g.fm.read_yaml("/foo/.guake.yml") is None
    assert g.load_cwd_guake_yaml(vte) == {}


def test_load_cwd_guake_yml_encoding_error(g, mocker, fs):
    vte = g.get_notebook().get_current_terminal()
    mocker.patch.object(vte, "get_current_directory", return_value="/foo/")
    fs.create_file("/foo/.guake.yml", contents=b"\xfe\xf0[\xb1\x0b\xc1\x18\xda")
    assert g.fm.read_yaml("/foo/.guake.yml") is None
    assert g.load_cwd_guake_yaml(vte) == {}


def test_load_cwd_guake_yml_format_error(g, mocker, fs):
    vte = g.get_notebook().get_current_terminal()
    mocker.patch.object(vte, "get_current_directory", return_value="/foo/")
    fs.create_file("/foo/.guake.yml", contents=b"[[as]")
    assert g.fm.read_yaml("/foo/.guake.yml") is None
    assert g.load_cwd_guake_yaml(vte) == {}


def test_load_cwd_guake_yml(mocker, g, fs):
    vte = g.get_notebook().get_current_terminal()
    mocker.patch.object(vte, "get_current_directory", return_value="/foo/")

    f = fs.create_file("/foo/.guake.yml", contents="title: bar")
    assert g.load_cwd_guake_yaml(vte) == {"title": "bar"}

    # Cache in action.
    f.set_contents("title: foo")
    assert g.load_cwd_guake_yaml(vte) == {"title": "bar"}
    g.fm.clear()
    assert g.load_cwd_guake_yaml(vte) == {"title": "foo"}


def test_guake_compute_tab_title(mocker, g, fs):
    vte = g.get_notebook().get_current_terminal()
    mocker.patch.object(vte, "get_current_directory", return_value="/foo/")

    # Original title.
    assert g.compute_tab_title(vte) == "Terminal"

    # Change title.
    fs.create_file("/foo/.guake.yml", contents="title: bar")
    assert g.compute_tab_title(vte) == "bar"

    # Avoid loading the guake.yml
    mocker.patch.object(g.settings.general, "get_boolean", return_value=False)
    assert g.compute_tab_title(vte) == "Terminal"


# Rename Tab


def test_rename_tab_uuid_with_split_terminals(g):
    nb = g.get_notebook()
    g.add_tab()
    nb.get_nth_page(0).get_terminals()[0].get_parent().split_v()
    terminal = nb.get_nth_page(1).get_terminals()[0]

    g.rename_tab_uuid(str(terminal.get_uuid()), "renamed")

    assert nb.get_tab_text_index(0) != "renamed"
    assert nb.get_tab_text_index(1) == "renamed"


def test_rename_tab_uuid_in_another_workspace(g):
    nb = g.get_notebook()
    terminal = nb.get_nth_page(0).get_terminals()[0]
    g.notebook_manager.set_workspace(1)

    g.rename_tab_uuid(str(terminal.get_uuid()), "renamed")

    assert nb.get_tab_text_index(0) == "renamed"


def test_rename_tab_uuid_unknown(g):
    with pytest.raises(ValueError):
        g.rename_tab_uuid(str(uuid.uuid4()), "renamed")


# Problems reported to Guake


def test_blank_tab_name_restores_the_default_one(mocker, g):
    # https://github.com/Guake/guake/issues/2195
    mocker.patch.object(g, "compute_tab_title", return_value="default")
    nb = g.get_notebook()
    nb.rename_page(0, "custom", True)
    nb.rename_page(0, " ", True)
    assert nb.get_tab_text_index(0) == "default"
    assert not nb.get_nth_page(0).custom_label_set


def test_restore_tab_without_name(g):
    # https://github.com/Guake/guake/issues/2195
    nb = g.get_notebook()
    _box, page_num, _terminal = nb.new_page_with_focus(label="", user_set=True, empty=True)
    assert nb.get_tab_text_index(page_num) == "Terminal"


def test_recompute_titles_of_every_tab(mocker, g):
    # https://github.com/Guake/guake/issues/2321
    g.add_tab()
    nb = g.get_notebook()
    nb.get_nth_page(0).get_terminals()[0].get_parent().split_v()
    mocker.patch.object(g, "compute_tab_title", side_effect=lambda terminal: str(terminal.uuid))
    g.recompute_tabs_titles()
    for page_num, page in enumerate(nb.iter_pages()):
        assert nb.get_tab_text_index(page_num) in [str(t.uuid) for t in page.get_terminals()]


def test_save_panes_not_restored_yet(g):
    # https://github.com/Guake/guake/issues/1968
    term = {"type": "term", "directory": "/", "custom_colors": None}
    inner = {"type": "dual_h", "directory": None, "position": 0.3}
    panes = [{"type": "dual_v", "directory": None, "position": 0.7}, inner, term, term, term]
    root, _page_num, _terminal = g.get_notebook().new_page_with_focus(label="x", empty=True)
    root.restore_box_layout(root.child, list(panes))
    saved = []
    root.save_box_layout(root.child, saved)
    assert saved == panes


@pytest.mark.parametrize("script", ["/does/not/exist", "does-not-exist --option", "'", " "])
def test_wrong_startup_script(script):
    # https://github.com/Guake/guake/issues/2217
    run_startup_script(script)


def test_startup_script_with_arguments(mocker):
    popen = mocker.patch("guake.main.subprocess.Popen")
    run_startup_script("tmux new -s 'my session'")
    popen.assert_called_once_with(["tmux", "new", "-s", "my session"])


def test_image_opacity(g):
    manager = g.background_image_manager
    assert manager.set_opacity(0.3, 0.9) == 0.9

    manager.bg_surface = object()
    for image in (0, 0.3, 1):
        for color in (0, 0.5, 1):
            alpha = manager.set_opacity(image, color)
            # The image over the color, over what is behind the window
            assert alpha == pytest.approx((1 - image) * color)
            assert (1 - alpha) * manager.alpha == pytest.approx(image)
    manager.bg_surface = None


def test_image_looks_the_same_after_updating(g):
    general, background = g.settings.general, g.settings.styleBackground
    values = background.get_int("transparency"), general.get_int("background-image-opacity")
    general.set_string("background-image-file", "/image.png")
    background.set_int("transparency", 92)
    general.reset("background-image-opacity")
    g.set_image_opacity()
    assert general.get_int("background-image-opacity") == 8
    assert background.get_int("transparency") == 100

    # Only once
    background.set_int("transparency", 50)
    g.set_image_opacity()
    assert background.get_int("transparency") == 50
    assert general.get_int("background-image-opacity") == 8
    general.reset("background-image-file")
    background.set_int("transparency", values[0])
    general.set_int("background-image-opacity", values[1])
