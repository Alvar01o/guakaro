# SPDX-License-Identifier: GPL-2.0-or-later
"""Let the programs of a terminal copy to the clipboard, also from another computer (OSC 52).

VTE ignores that sequence, so its output has to be read before VTE does. A second pseudoterminal is
placed between the shell and VTE, and a thread copies the bytes from one to the other. It only looks
for the sequence: what VTE receives is exactly what the programs write.
"""

import base64
import binascii
import fcntl
import logging
import os
import re
import select
import struct
import termios
import threading
import tty

from gi.repository import GLib
from gi.repository import Vte

log = logging.getLogger(__name__)

START = b"\x1b]52;"
END = re.compile(rb"[\x07\x1b]")
# Characters of a sequence, whose text is a third shorter
MAX_LENGTH = 4 * 1024 * 1024
READ_SIZE = 65536
# Stop reading when VTE or the shell do not read what is for them
MAX_PENDING = 16 * 1024


class ClipboardParser:
    """Find in the output of a terminal the texts to be copied, even if they come in pieces"""

    def __init__(self):
        self.pending = b""
        self.sequence = None

    def feed(self, data):
        """Return the texts whose sequence ends in this data"""
        texts = []
        data = self.pending + data
        self.pending = b""
        while data:
            if self.sequence is None:
                start = data.find(START)
                if start < 0:
                    # The beginning of a sequence may be the last thing that came
                    escape = data.rfind(b"\x1b", -len(START) + 1)
                    if escape >= 0 and START.startswith(data[escape:]):
                        self.pending = data[escape:]
                    break
                self.sequence = bytearray()
                data = data[start:].removeprefix(START)
            end = END.search(data)
            position = end.start() if end else len(data)
            self.sequence += data[:position]
            if end is None:
                if len(self.sequence) > MAX_LENGTH:
                    self.sequence = None
                break
            data = data[position:]
            if data == b"\x1b":
                self.pending = data
                break
            if data.startswith((b"\x07", b"\x1b\\")):
                text = self.decode(bytes(self.sequence))
                if text is not None:
                    texts.append(text)
                data = data[1:]
            # Otherwise, another sequence has interrupted this one
            self.sequence = None
        return texts

    @staticmethod
    def decode(sequence):
        """Text of a sequence. The requests to read the clipboard are never answered."""
        target, separator, content = sequence.partition(b";")
        # "p" is the selection of X11, which is not the clipboard
        if not separator or content in (b"", b"?") or (target and not set(target) & set(b"cs")):
            return None
        try:
            return base64.b64decode(content, validate=True).decode()
        except (binascii.Error, UnicodeDecodeError):
            return None


class ClipboardBridge:
    def __init__(self, terminal, on_copy):
        self.terminal = terminal
        self.on_copy = on_copy
        self.parser = ClipboardParser()
        self.shell_pty = terminal.get_pty()

        master, self.slave = os.openpty()
        # The shell has its own terminal, which is the one with the echo and the control keys
        tty.setraw(self.slave)
        os.set_blocking(self.slave, False)
        terminal.set_pty(Vte.Pty.new_foreign_sync(master, None))
        self.update_size()
        terminal.connect_after("size-allocate", self.update_size)
        terminal.connect_after("char-size-changed", self.update_size)

        # The thread has its own descriptor, since the terminal can be destroyed at any time
        self.shell = os.dup(self.shell_pty.get_fd())
        os.set_blocking(self.shell, False)
        # VTE asks for a status byte at the beginning of every read, which would be in the output
        fcntl.ioctl(self.shell, termios.TIOCPKT, struct.pack("i", 0))
        threading.Thread(target=self.run, name="clipboard", daemon=True).start()

    def update_size(self, *_args):
        size = (self.terminal.get_row_count(), self.terminal.get_column_count())
        if min(size) > 0:
            try:
                self.shell_pty.set_size(*size)
            except GLib.Error as error:
                log.debug("The terminal can not be resized: %s", error)

    def run(self):
        try:
            self.copy_streams()
        except OSError as error:
            log.debug("The terminal has been closed: %s", error)
        finally:
            os.close(self.slave)
            os.close(self.shell)

    def copy_streams(self):
        output = b""
        typed = b""
        shell_open = True
        while shell_open or output:
            readers = []
            if shell_open and len(output) < MAX_PENDING:
                readers.append(self.shell)
            if shell_open and len(typed) < MAX_PENDING:
                readers.append(self.slave)
            writers = ([self.slave] if output else []) + ([self.shell] if typed else [])
            readable, writable, _errors = select.select(readers, writers, [])
            if self.shell in readable:
                data = self.read(self.shell)
                shell_open = data != b""
                if data:
                    output += data
                    for text in self.parser.feed(data):
                        GLib.idle_add(self.on_copy, text)
            if self.slave in readable:
                data = self.read(self.slave)
                if data == b"":
                    return
                typed += data or b""
            if self.slave in writable:
                output = self.write(self.slave, output)
            if self.shell in writable and shell_open:
                typed = self.write(self.shell, typed)

    @staticmethod
    def read(descriptor):
        """Return what there is to read, None if there is nothing yet, or nothing at the end"""
        try:
            return os.read(descriptor, READ_SIZE)
        except BlockingIOError:
            return None
        except OSError:
            return b""

    @staticmethod
    def write(descriptor, data):
        """Write what can be written and return the rest"""
        try:
            written = os.write(descriptor, data)
        except BlockingIOError:
            return data
        return data[written:]
