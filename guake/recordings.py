# SPDX-License-Identifier: GPL-2.0-or-later
"""Files of the terminals that are recorded without asking for each one, and their cleaning"""

import logging
import os
import re
import subprocess
import time

from pathlib import Path

from guake.macos import IS_MACOS
from guake.macos import support_dir
from guake.recorder import SessionRecorder

log = logging.getLogger(__name__)

DAYS_KEPT = 7
MAX_TOTAL_SIZE = 1024**3
# A terminal with more than this continues in another file, so that the old part can be deleted
MAX_FILE_SIZE = 100 * 1024**2
SECONDS_BETWEEN_CLEANINGS = 60 * 60
# Nothing else is deleted, such as a file that the user has renamed to keep it
NAME = re.compile(r"\d{4}-\d\d-\d\d \d\d\.\d\d\.\d\d( \d+)?\.log")


def folder():
    if IS_MACOS:
        return support_dir() / "Recordings"
    data = os.environ.get("XDG_DATA_HOME") or "~/.local/share"
    return Path(data, "guakaro", "recordings").expanduser()


def create_folder():
    path = folder()
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def new_file():
    """Path of a file that does not exist, with the date and the time"""
    clean()
    name = time.strftime("%Y-%m-%d %H.%M.%S")
    path = create_folder() / f"{name}.log"
    number = 2
    while path.exists():
        path = path.with_name(f"{name} {number}.log")
        number += 1
    return str(path)


def clean():
    """Delete the old recordings, and the oldest ones if they take too much space"""
    active = {recorder.filename for recorder in SessionRecorder.active}
    limit = time.time() - DAYS_KEPT * 24 * 60 * 60
    files = []
    total = 0
    try:
        for entry in os.scandir(folder()):
            if NAME.fullmatch(entry.name) and entry.is_file(follow_symlinks=False):
                status = entry.stat(follow_symlinks=False)
                total += status.st_size
                if entry.path not in active:
                    files.append((status.st_mtime, status.st_size, entry.path))
    except FileNotFoundError:
        return
    except OSError as error:
        log.error("The recordings can not be read: %s", error)
        return
    for modified, size, path in sorted(files):
        if modified >= limit and total <= MAX_TOTAL_SIZE:
            break
        try:
            os.unlink(path)
            total -= size
        except OSError as error:
            log.error("The recording can not be deleted: %s", error)


def open_folder():
    command = ["open" if IS_MACOS else "xdg-open", str(create_folder())]
    subprocess.run(command, check=False)
