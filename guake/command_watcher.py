# SPDX-License-Identifier: GPL-2.0-or-later
"""Notify that a long command has finished when nobody is looking at its terminal.

It does not need any setup in the shell: a command is running while the terminal belongs to another
group of processes. That is also why the result of the command is not known.
"""

import logging
import os
import time

from guake import notifier
from guake.utils import get_process_name

log = logging.getLogger(__name__)

SECONDS_BETWEEN_CHECKS = 2
# Shorter commands do not give time to go and do something else
LONG_COMMAND = 10


def describe_duration(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours} h {minutes} min"
    if minutes:
        return f"{minutes} min {seconds} s"
    return f"{seconds} s"


class RunningCommand:
    def __init__(self, name, started):
        self.name = name
        self.started = started
        self.watched = True


class CommandWatcher:
    def __init__(self, guake):
        self.guake = guake
        self.running = {}

    def is_watched(self, terminal):
        return not self.guake.hidden and self.guake.window.is_active() and terminal.get_mapped()

    @staticmethod
    def foreground_process(terminal):
        """Leader of the command which is running, or None if the shell is waiting for one"""
        try:
            process = os.tcgetpgrp(terminal.shell_pty.get_fd())
        except (AttributeError, OSError):
            return None
        return process if process > 0 and process != terminal.pid else None

    def check(self):
        """Look for the commands that have finished since the last time"""
        if not self.guake.settings.general.get_boolean("notify-finished-commands"):
            self.running = {}
            return True
        now = time.monotonic()
        running = {}
        for terminal in self.guake.notebook_manager.iter_terminals():
            command = self.running.get(terminal)
            process = self.foreground_process(terminal)
            watched = self.is_watched(terminal)
            if process is not None:
                command = command or RunningCommand(get_process_name(process), now)
                command.watched = watched
                running[terminal] = command
            elif command is not None and now - command.started >= LONG_COMMAND:
                # If it was being watched a moment ago, its end has probably been seen
                if not watched and not command.watched:
                    self.notify(terminal, command, now - command.started)
        self.running = running
        return True

    def notify(self, terminal, command, seconds):
        name = command.name or _("The command")
        log.debug("Command finished: %s", name)
        details = _("It took %s") % describe_duration(seconds)
        for notebook in self.guake.notebook_manager.iter_notebooks():
            index = notebook.find_page_index_by_terminal(terminal)
            if index >= 0:
                details = f"{details} · {notebook.get_tab_text_index(index)}"
        notifier.showMessage(_("%s has finished") % name, details)
