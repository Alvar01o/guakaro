# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name,unused-argument
import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from guake.callbacks import TerminalContextMenuCallbacks
from guake.globals import CUSTOM_ENGINE
from guake.macos import IS_MACOS
from guake.prefs import PrefsDialog
from guake.tests.test_guake import g  # noqa: F401 pylint: disable=unused-import

CONTROLS = (
    Gtk.CheckButton,
    Gtk.ColorButton,
    Gtk.ComboBox,
    Gtk.Entry,
    Gtk.FileChooserButton,
    Gtk.FontButton,
    Gtk.Scale,
    Gtk.TextView,
    Gtk.TreeView,
)
# The first one does not work in Guake either, and the second one is only for X11
WITHOUT_PLACE = {"use_visible_bell", "workspace_specific_tab_sets"}


def descendants(widget, kind):
    found = [widget] if isinstance(widget, kind) else []
    if isinstance(widget, Gtk.Container):
        children = []
        widget.forall(children.append)
        for child in children:
            found += descendants(child, kind)
    return found


@pytest.fixture
def dialog(g, fs):  # noqa: F811
    # The interface, the icons and the list of shells are read from the disk
    fs.pause()
    dialog = PrefsDialog(g.settings)
    yield dialog
    dialog.window.destroy()


def switches_of(dialog):
    return {
        Gtk.Buildable.get_name(switch.check): switch
        for switch in descendants(dialog.window, Gtk.Switch)
        if hasattr(switch, "check")
    }


def test_every_setting_has_a_place(dialog):
    switched = switches_of(dialog)
    missing = set()
    for widget in dialog.get_widgets():
        if isinstance(widget, CONTROLS):
            name = Gtk.Buildable.get_name(widget)
            if name not in switched and not widget.is_ancestor(dialog.window):
                missing.add(name)
    assert missing == (WITHOUT_PLACE if IS_MACOS else {"use_visible_bell"})


def test_switches_change_the_settings(dialog):
    general = dialog.settings.general
    switches = switches_of(dialog)
    for name, key in (
        ("copy_on_select", "copy-on-select"),
        ("window_ontop", "window-ontop"),
        ("use_scrollbar", "use-scrollbar"),
        ("tab_close_buttons", "tab-close-buttons"),
    ):
        before = general.get_boolean(key)
        assert switches[name].get_active() == before
        switches[name].set_active(not before)
        assert general.get_boolean(key) != before
        switches[name].set_active(before)


def test_rows_are_disabled_with_their_control(dialog):
    switches = switches_of(dialog)
    switches["window_losefocus"].set_active(True)
    assert switches["lazy_lose_focus"].is_sensitive()
    switches["window_losefocus"].set_active(False)
    assert not switches["lazy_lose_focus"].is_sensitive()
    switches["infinite_history"].set_active(True)
    assert not dialog.get_widget("history_size").is_sensitive()
    switches["infinite_history"].set_active(False)
    assert dialog.get_widget("history_size").is_sensitive()


@pytest.mark.parametrize("position,engine", [(0, 0), (3, 3), (4, CUSTOM_ENGINE)])
def test_search_engine(dialog, position, engine):
    general = dialog.settings.general
    select = dialog.get_widget("search_engine_select")
    assert select.get_model().iter_n_children(None) == 5
    select.set_active(position)
    assert general.get_int("search-engine") == engine
    assert dialog.get_widget("custom_search").get_sensitive() is (engine == CUSTOM_ENGINE)
    select.set_active(1)
    general.set_int("search-engine", engine)
    dialog.load_configs()
    assert select.get_active() == position


@pytest.mark.parametrize("from_menu", [True, False])
def test_search_on_web_with_the_chosen_engine(g, mocker, from_menu):  # noqa: F811
    opened = mocker.patch("guake.utils.Gtk.show_uri")
    clipboard = mocker.patch("guake.utils.Gtk.Clipboard.get_default")
    clipboard.return_value.wait_for_text.return_value = "exit code 1\n"
    terminal = mocker.Mock()
    mocker.patch.object(g, "get_notebook").return_value.get_current_terminal.return_value = terminal
    g.settings.general.set_int("search-engine", 1)
    if from_menu:
        TerminalContextMenuCallbacks(terminal, g.window, g.settings, None).on_search_on_web()
    else:
        g.search_on_web()
    assert opened.call_args.args[1] == "https://duckduckgo.com/?q=exit+code+1"
    g.settings.general.reset("search-engine")
