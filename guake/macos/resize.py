# SPDX-License-Identifier: GPL-2.0-or-later
"""Change the height of the window by dragging its edge."""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gdk
from gi.repository import Gtk

from guake.globals import ALIGN_BOTTOM
from guake.utils import RectCalculator

THICKNESS = 5
MINIMUM_PERCENT = 10


def dragged_height(height, movement, total, at_bottom):
    """Height of the window after moving the pointer, within the limits of the screen."""
    height += -movement if at_bottom else movement
    return int(max(total * MINIMUM_PERCENT / 100, min(height, total)))


class ResizeHandle(Gtk.EventBox):
    def __init__(self, guake):
        super().__init__()
        self.guake = guake
        self.settings = guake.settings.general
        self.start = None  # (pointer, height) when the drag started
        self.set_size_request(-1, THICKNESS)
        self.connect("realize", self.on_realize)
        self.connect("button-press-event", self.on_press)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("button-release-event", self.on_release)
        self.add_events(Gdk.EventMask.BUTTON1_MOTION_MASK)
        guake.mainframe.pack_end(self, False, False, 0)
        self.show()
        self.settings.onChangedValue("window-valignment", self.update_position)
        self.update_position()

    def is_at_bottom(self):
        return self.settings.get_int("window-valignment") == ALIGN_BOTTOM

    def update_position(self, *args):
        """Use the edge which is not next to the border of the screen."""
        last = len(self.guake.mainframe.get_children()) - 1
        self.guake.mainframe.set_child_packing(
            self, False, False, 0, Gtk.PackType.START if self.is_at_bottom() else Gtk.PackType.END
        )
        self.guake.mainframe.reorder_child(self, 0 if self.is_at_bottom() else last)

    def on_realize(self, *args):
        self.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "ns-resize"))

    def on_press(self, _widget, event):
        if event.button == 1 and not self.guake.fullscreen_manager.is_fullscreen():
            self.start = (event.y_root, self.guake.window.get_size()[1])
        return True

    def get_workarea(self):
        monitor = self.guake.window.get_display().get_monitor_at_window(
            self.guake.window.get_window()
        )
        return monitor.get_workarea()

    def on_motion(self, _widget, event):
        if self.start is None:
            return False
        pointer, height = self.start
        workarea = self.get_workarea()
        height = dragged_height(
            height, event.y_root - pointer, workarea.height, self.is_at_bottom()
        )
        window = self.guake.window
        window.resize(window.get_size()[0], height)
        if self.is_at_bottom():
            offset = self.settings.get_int("window-vertical-displacement")
            window.move(window.get_position()[0], workarea.y + workarea.height - height - offset)
        return True

    def on_release(self, _widget, event):
        if event.button != 1 or self.start is None:
            return False
        self.start = None
        height = self.guake.window.get_size()[1]
        percent = round(height / self.get_workarea().height * 100)
        self.settings.set_int("window-height", percent)
        RectCalculator.set_final_window_rect(self.guake.settings, self.guake.window)
        return True
