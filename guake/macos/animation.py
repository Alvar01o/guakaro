# SPDX-License-Identifier: GPL-2.0-or-later
"""Slide the window in and out of the edge of the screen.

The window is moved instead of resized, so the programs in the terminal do not notice it.
"""

import ctypes
import time

from gi.repository import GLib

from guake.macos import application

FRAME_MS = 8


class Point(ctypes.Structure):
    """NSPoint"""

    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class Rect(ctypes.Structure):
    """NSRect. The origin is the bottom left corner."""

    _fields_ = [("origin", Point), ("size", application.Size)]


def ease_out(progress):
    return 1 - (1 - progress) ** 3


def overlaps(first, second):
    """Whether two (x, y, width, height) areas have any point in common"""
    return all(
        first[axis] < second[axis] + second[axis + 2]
        and second[axis] < first[axis] + first[axis + 2]
        for axis in (0, 1)
    )


def hidden_offset(frame, screens, from_bottom):
    """Vertical distance to leave the screen, or 0 if the window would be seen in another one."""
    x, y, width, height = frame
    offset = -height if from_bottom else height
    current = next((screen for screen in screens if overlaps(frame, screen)), None)
    others = [screen for screen in screens if screen is not current]
    # The window also crosses the area between its place and the edge of the screen
    path = (x, min(y, y + offset), width, height + abs(offset))
    return 0 if any(overlaps(path, screen) for screen in others) else offset


def reduce_motion():
    """The user asked macOS to avoid animations"""
    workspace = application.send(
        application.get_class("NSWorkspace"), "sharedWorkspace", restype=ctypes.c_void_p
    )
    return application.send(
        workspace, "accessibilityDisplayShouldReduceMotion", restype=ctypes.c_bool
    )


def get_screens():
    screens = application.send(
        application.get_class("NSScreen"), "screens", restype=ctypes.c_void_p
    )
    return [get_frame(screen) for screen in application.items(screens)]


def get_frame(receiver):
    frame = application.send(receiver, "frame", restype=Rect)
    return (frame.origin.x, frame.origin.y, frame.size.width, frame.size.height)


class SlideAnimation:
    def __init__(self, window):
        self.window = window
        self._source = None
        self._home = None  # frame of the window when it is completely shown
        self._offset = 0
        self._shown = 0.0  # from 0, hidden, to 1, completely shown
        self._restore_constraint = None

    def prepare(self, duration):
        """Prepare a window which is about to be shown, and return whether it has to slide in."""
        if self.is_running():
            # It was still sliding. Continue from there.
            self._stop()
            if not duration:
                self._draw(1.0)
                return False
        elif not duration or self.window.get_visible():
            return False
        else:
            self._shown = 0.0
        # Do not let the window be seen in its final place before sliding in
        self.window.realize()
        application.send(self._ns_window(), "setAlphaValue:", 0.0, argtypes=(ctypes.c_double,))
        return True

    def slide_in(self, duration, from_bottom):
        # Wait for the window to be moved to its place
        GLib.idle_add(self._start_slide_in, duration, from_bottom, priority=GLib.PRIORITY_LOW)

    def _start_slide_in(self, duration, from_bottom):
        if self.window.get_visible():
            self._stop()
            self._find_offset(from_bottom)
            self._run(1.0, duration, None)
        return GLib.SOURCE_REMOVE

    def slide_out(self, duration, from_bottom, on_finished):
        if self._source is None:
            self._find_offset(from_bottom)
            self._shown = 1.0
        self._stop()

        def finish():
            on_finished()
            self._draw(1.0)

        self._run(0.0, duration, finish)

    def cancel(self):
        """Leave the window in its place at once"""
        if self._source is not None:
            self._stop()
            self._draw(1.0)

    def is_running(self):
        return self._source is not None

    def _ns_window(self):
        return application.get_ns_window(self.window)

    def _find_offset(self, from_bottom):
        self._home = get_frame(self._ns_window())
        self._offset = hidden_offset(self._home, get_screens(), from_bottom)

    def _stop(self):
        if self._source is not None:
            GLib.source_remove(self._source)
            self._source = None
            self._restore_constraint()

    def _run(self, target, duration, on_finished):
        start = self._shown
        started = time.monotonic()
        seconds = max(duration * abs(target - start) / 1000, 0.001)

        def step():
            progress = min((time.monotonic() - started) / seconds, 1)
            self._draw(start + (target - start) * ease_out(progress))
            if progress < 1:
                return GLib.SOURCE_CONTINUE
            self._source = None
            if on_finished:
                on_finished()
            self._restore_constraint()
            return GLib.SOURCE_REMOVE

        self._restore_constraint = application.allow_outside_screen(self._ns_window())
        self._draw(start)
        self._source = GLib.timeout_add(FRAME_MS, step, priority=GLib.PRIORITY_HIGH)

    def _draw(self, shown):
        self._shown = shown
        window = self._ns_window()
        x, y, _width, _height = self._home
        # Fade when there is no room to slide
        alpha = 1.0 if self._offset else shown
        origin = Point(x, y + self._offset * (1 - shown))
        application.send(window, "setFrameOrigin:", origin, argtypes=(Point,))
        application.send(window, "setAlphaValue:", alpha, argtypes=(ctypes.c_double,))
