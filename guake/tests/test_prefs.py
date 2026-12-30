# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name,unused-argument
import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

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


def test_every_setting_has_a_place(dialog):
    switches = descendants(dialog.window, Gtk.Switch)
    switched = {Gtk.Buildable.get_name(switch.check) for switch in switches}
    missing = set()
    for widget in dialog.get_widgets():
        if isinstance(widget, CONTROLS):
            name = Gtk.Buildable.get_name(widget)
            if name not in switched and not widget.is_ancestor(dialog.window):
                missing.add(name)
    assert missing == (WITHOUT_PLACE if IS_MACOS else {"use_visible_bell"})


def test_switches_change_the_settings(dialog):
    general = dialog.settings.general
    switches = {
        Gtk.Buildable.get_name(switch.check): switch
        for switch in descendants(dialog.window, Gtk.Switch)
    }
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
    switches = {
        Gtk.Buildable.get_name(switch.check): switch
        for switch in descendants(dialog.window, Gtk.Switch)
    }
    switches["window_losefocus"].set_active(True)
    assert switches["lazy_lose_focus"].is_sensitive()
    switches["window_losefocus"].set_active(False)
    assert not switches["lazy_lose_focus"].is_sensitive()
    switches["infinite_history"].set_active(True)
    assert not dialog.get_widget("history_size").is_sensitive()
    switches["infinite_history"].set_active(False)
    assert dialog.get_widget("history_size").is_sensitive()
