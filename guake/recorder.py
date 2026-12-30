# SPDX-License-Identifier: GPL-2.0-or-later
"""Save in a file what happens in a terminal, as the text that can be read in it.

What the programs write has colors, corrections and progress bars. Another terminal, which is never
shown, interprets all that, and its lines are the ones saved. It does not receive the programs which
take the whole screen, such as vim, since they do not leave anything when they end.
"""

import logging
import os
import re
import time

from collections import deque

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import GLib
from gi.repository import Gtk
from gi.repository import Vte

log = logging.getLogger(__name__)

MS_BETWEEN_WRITES = 100
SECONDS_TO_FINISH = 3
# What the hidden terminal needs, with room to spare, to show what it has received
SECONDS_TO_SHOW = 1
# Lines already in the file that the hidden terminal can keep
MAX_KEPT = 20000
END_TITLE = "guakaro-end-of-session"
# It also ends a sequence that a program has not finished
END_MARK = f"\x1b\\\x1b]0;{END_TITLE}\x07".encode()

SEQUENCES = re.compile(rb"\x1b\[\?([\d;]*)([hl])|\x1b\[3J|\x1bc")
UNFINISHED = re.compile(rb"\x1b(\[\??[\d;]{0,30})?$")
FULL_SCREEN = {b"47", b"1047", b"1049"}


class ScreenFilter:
    """Remove what is not left in the terminal, or what would remove lines which are"""

    def __init__(self):
        self.pending = b""
        self.full_screen = False

    def feed(self, data):
        data = self.pending + data
        self.pending = b""
        unfinished = UNFINISHED.search(data)
        if unfinished:
            self.pending = unfinished.group()
            data = data.removesuffix(self.pending)
        kept = []
        position = 0
        for match in SEQUENCES.finditer(data):
            if not self.full_screen:
                start = match.start()
                kept.append(data[position:start])
            position = match.end()
            modes = set((match.group(1) or b"").split(b";"))
            if modes & FULL_SCREEN:
                self.full_screen = match.group(2) == b"h"
            elif self.full_screen:
                continue
            elif match.group() == b"\x1bc":
                # Clear the screen, but not the lines before it
                kept.append(b"\x1b[!p\x1b[H\x1b[2J")
            elif match.group() != b"\x1b[3J":
                kept.append(match.group())
        if not self.full_screen:
            kept.append(data[position:])
        return b"".join(kept)


def text_between(terminal, start, end, column=0):
    """Text from the beginning of a row to a column of another one"""
    if (end, column) <= (start, 0):
        return ""
    return terminal.get_text_range_format(Vte.Format.TEXT, start, 0, end, column)[0] or ""


class SessionRecorder:
    """Starts and stops with a terminal, but it does not need it to finish the file"""

    active = set()

    def __init__(self, terminal, filename, on_error=None, next_file=None, max_size=0):
        """With next_file, which returns the path of another file, it is an automatic recording:
        it continues there when there are more than max_size bytes, and it is not kept if empty.
        """
        self.filename = filename
        self.next_file = next_file
        self.max_size = max_size
        self.on_error = on_error
        self.terminal = terminal
        self.filter = ScreenFilter()
        self.output = deque()
        self.closed = False
        self.stopping = None
        self.last_output = time.monotonic()
        self.scheduled = False
        self.open_file()

        # Begin with the line of the cursor, in the same place of the screen
        column, row = terminal.get_cursor_position()
        top = max(0, int(terminal.get_vadjustment().get_upper()) - terminal.get_row_count())
        self.create_screen(max(0, row - top), text_between(terminal, row, row, column))
        self.active.add(self)
        self.schedule()

    @staticmethod
    def is_supported():
        return hasattr(Vte.Terminal, "get_text_range_format")

    def open_file(self):
        # A session can have private things
        descriptor = os.open(self.filename, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        self.file = os.fdopen(descriptor, "wb")
        self.saved_size = 0
        self.saved_screen = b""

    def size(self):
        return self.terminal.get_column_count(), self.terminal.get_row_count()

    def create_screen(self, row, line):
        self.screen_size = self.size()
        self.screen = Vte.Terminal()
        self.screen.set_audible_bell(False)
        self.screen.set_size(*self.screen_size)
        self.screen.set_scrollback_lines(-1)
        self.screen.connect("window-title-changed", self.on_title_changed)
        self.screen.feed(b"\r\n" * row + line.encode())
        self.changing_size = None
        self.next_row = row
        self.last_row = row
        self.trimmed_row = 0

    def listen(self, data):
        """Listener of an OutputBridge. It is called from another thread."""
        self.output.append(data)
        self.schedule()

    def schedule(self):
        """There is nothing to do while the terminal does not write"""
        if not self.scheduled:
            self.scheduled = True
            GLib.timeout_add(MS_BETWEEN_WRITES, self.poll)

    def on_title_changed(self, screen):
        if screen.get_property("window-title") == END_TITLE:
            # VTE is still using the screen, which can not be destroyed now
            GLib.idle_add(self.on_output_shown, screen)

    def on_output_shown(self, screen):
        """The screen has shown everything until the mark"""
        if screen is not self.screen or self.closed:
            return GLib.SOURCE_REMOVE
        if self.stopping:
            self.close()
        elif self.changing_size:
            # Its lines would be arranged again, so the next ones go to another screen
            column, row = screen.get_cursor_position()
            top = self.first_row_in_screen()
            line = text_between(screen, row, row, column)
            self.write(row)
            self.create_screen(min(max(0, row - top), self.size()[1] - 1), line)
        return GLib.SOURCE_REMOVE

    def feed_output(self):
        """Give to the screen what has been written, and return if there was something"""
        data = []
        while self.output:
            data.append(self.output.popleft())
            if data[-1] == b"" and not self.stopping:
                self.stopping = time.monotonic()
        text = self.filter.feed(b"".join(data))
        if text:
            self.screen.feed(text)
        return bool(text)

    def poll(self):
        # Before reading the output, since more can come at any time from the other thread
        self.scheduled = False
        if self.update():
            self.schedule()
        return GLib.SOURCE_REMOVE

    def update(self):
        """Return if it has to be called again, even if the terminal does not write more"""
        if self.closed:
            return False
        if self.stopping:
            if time.monotonic() - self.stopping > SECONDS_TO_FINISH:
                self.close()
            return not self.closed
        if self.changing_size:
            return True
        if self.size() != self.screen_size and min(self.size()) > 1:
            # What comes after the change is for the next screen
            self.changing_size = True
            self.screen.feed(END_MARK)
            return True
        if self.feed_output():
            self.last_output = time.monotonic()
        if self.stopping:
            self.screen.feed(END_MARK)
            return True
        if time.monotonic() - self.last_output > SECONDS_TO_SHOW:
            return False
        self.write()
        return not self.closed

    def first_row_in_screen(self):
        """The rows before this one can not change any more"""
        self.last_row = max(self.last_row, self.screen.get_cursor_position()[1])
        return max(self.next_row, self.last_row - self.screen_size[1] + 1)

    def write(self, end=None):
        """Save the lines, or only those before one. The ones in the screen can be saved again."""
        if self.closed:
            return
        first = self.first_row_in_screen() if end is None else end
        lines = text_between(self.screen, self.next_row, first).encode()
        in_screen = b""
        if end is None:
            in_screen = text_between(self.screen, first, first + self.screen_size[1])
            in_screen = in_screen.rstrip().encode()
        if not lines and in_screen == self.saved_screen:
            return
        try:
            self.file.seek(self.saved_size)
            self.file.write(lines + in_screen)
            self.file.truncate()
            self.file.flush()
            self.saved_size += len(lines)
            self.saved_screen = in_screen
            if self.next_file and self.saved_size > self.max_size:
                self.continue_in_another_file()
        except OSError as error:
            log.error("The session can not be saved in %s: %s", self.filename, error)
            self.close(failed=True)
            if self.on_error:
                self.on_error(error)
            return
        self.next_row = max(self.next_row, first)
        if self.next_row - self.trimmed_row > MAX_KEPT:
            self.screen.set_scrollback_lines(self.screen_size[1])
            self.screen.set_scrollback_lines(-1)
            self.trimmed_row = self.next_row

    def continue_in_another_file(self):
        """The lines in the screen, which can still change, go to the next one"""
        self.file.truncate(self.saved_size)
        self.file.close()
        self.filename = self.next_file()
        self.open_file()

    def is_empty(self):
        """There is only a prompt, at most"""
        return not self.saved_size and b"\n" not in self.saved_screen

    def stop(self):
        """Stop as soon as everything written until now is in the file"""
        self.listen(b"")
        self.poll()

    def close(self, failed=False):
        if self.closed:
            return GLib.SOURCE_REMOVE
        if not failed:
            self.write()
        if not self.closed:
            self.closed = True
            self.active.discard(self)
            try:
                if not failed and self.file.tell():
                    self.file.write(b"\n")
                self.file.close()
                if self.next_file and self.is_empty():
                    os.unlink(self.filename)
            except OSError as error:
                log.error("The session can not be saved in %s: %s", self.filename, error)
        return GLib.SOURCE_REMOVE

    @classmethod
    def finish_all(cls):
        """Finish the files before Guakaro quits"""
        for recorder in tuple(cls.active):
            recorder.stop()
        limit = time.monotonic() + SECONDS_TO_FINISH
        while cls.active and time.monotonic() < limit:
            Gtk.main_iteration_do(False)
            time.sleep(0.005)
        for recorder in tuple(cls.active):
            recorder.close()
