# SPDX-License-Identifier: GPL-2.0-or-later
"""Follow the command that a terminal is running, to show it while the output is scrolled.

There is nothing to set up in the shell: a command is running while the terminal is in the
foreground of another group of processes, as in guake.command_watcher. So the exit code is not
known, only when it stopped.
"""

from dataclasses import dataclass
from typing import Callable
from typing import Optional

# A command that ends sooner than this is not worth showing
MIN_SECONDS = 3
# How long a finished command stays in the strip
DONE_SECONDS = 10


def format_duration(seconds) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes:02d}:{seconds:02d}"


def is_scrolled_up(value, page_size, upper) -> bool:
    """True when the terminal does not show its last line"""
    return value + page_size < upper - 1


@dataclass
class Status:
    text: str
    seconds: float
    finished: bool


@dataclass
class _Command:
    pid: int
    text: str
    started: float
    ended: Optional[float] = None


class Tracker:
    """One per terminal. `update` is called every second with the foreground process, if any."""

    def __init__(self):
        self.command = None

    def update(self, pid, describe: Callable[[], str], now) -> Optional[Status]:
        command = self.command
        if pid:
            if command is None or command.pid != pid:
                command = self.command = _Command(pid, describe(), now)
            command.ended = None
        elif command is not None and command.ended is None:
            command.ended = now
        if command is None:
            return None
        if command.ended is not None and now - command.ended > DONE_SECONDS:
            self.command = None
            return None
        seconds = (command.ended if command.ended is not None else now) - command.started
        if seconds < MIN_SECONDS:
            if command.ended is not None:
                self.command = None
            return None
        return Status(command.text, seconds, command.ended is not None)
