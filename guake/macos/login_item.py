# SPDX-License-Identifier: GPL-2.0-or-later
"""Start at login, which Linux provides through the XDG autostart directory."""

import logging
import os
import plistlib
import re
import sys

from pathlib import Path

log = logging.getLogger(__name__)

LABEL = "io.github.alvar01o.guakaro"


def agent_file() -> Path:
    return Path(f"~/Library/LaunchAgents/{LABEL}.plist").expanduser()


def python_path():
    """Path of the interpreter, without the version when Guakaro is installed by Homebrew.

    The versioned directory is removed when Guakaro is upgraded, but the one in "opt" is not.
    """
    return re.sub(r"/Cellar/([^/]+)/[^/]+/", r"/opt/\1/", sys.executable)


def refresh(enabled):
    """Create or remove the launch agent. macOS loads it on the next login."""
    path = agent_file()
    if not enabled:
        path.unlink(missing_ok=True)
        return
    agent = {
        "Label": LABEL,
        "ProgramArguments": [python_path(), "-I", "-m", "guake.main"],
        "RunAtLoad": True,
        "ProcessType": "Interactive",
        "EnvironmentVariables": {"PATH": os.environ.get("PATH", os.defpath)},
    }
    content = plistlib.dumps(agent)
    if path.exists() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    log.info("Launch agent written to %s", path)
