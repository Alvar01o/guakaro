# SPDX-License-Identifier: GPL-2.0-or-later
"""Read what the programs of a terminal write, which VTE does not offer.

A second pseudoterminal is placed between the shell and VTE, and a thread copies the bytes from one
to the other. The listeners only look at them: what VTE receives is exactly what the programs write.
"""

import fcntl
import logging
import os
import select
import struct
import termios
import threading
import tty

from gi.repository import GLib
from gi.repository import Vte

log = logging.getLogger(__name__)

READ_SIZE = 65536
# Stop reading when VTE or the shell do not read what is for them
MAX_PENDING = 16 * 1024


class OutputBridge:
    """Calls its listeners, in its own thread, with the bytes written, and with none at the end"""

    def __init__(self, terminal, *listeners):
        self.terminal = terminal
        self.listeners = list(listeners)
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
        threading.Thread(target=self.run, name="output", daemon=True).start()

    def update_size(self, *_args):
        size = (self.terminal.get_row_count(), self.terminal.get_column_count())
        if min(size) > 0:
            try:
                self.shell_pty.set_size(*size)
            except GLib.Error as error:
                log.debug("The terminal can not be resized: %s", error)

    def tell(self, data):
        for listener in tuple(self.listeners):
            listener(data)

    def run(self):
        try:
            self.copy_streams()
        except OSError as error:
            log.debug("The terminal has been closed: %s", error)
        finally:
            os.close(self.slave)
            os.close(self.shell)
            self.tell(b"")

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
                    self.tell(data)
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
