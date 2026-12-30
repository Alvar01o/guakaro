# SPDX-License-Identifier: GPL-2.0-or-later
"""Start Guakaro from a shell without keeping the shell busy."""

import os
import subprocess
import sys
import time

from guake.macos import dbus

START_TIMEOUT = 30
# The rest of the variables belong to the shell or the application Guakaro is started from. The
# shells opened by Guakaro set up their own.
ENVIRONMENT = (
    "HOME",
    "LANG",
    "LC_ALL",
    "LC_CTYPE",
    "LOGNAME",
    "PATH",
    "SHELL",
    "SSH_AUTH_SOCK",
    "TMPDIR",
    "USER",
    "XDG_CONFIG_HOME",
    "GUAKARO_RUNTIME_DIR",
)


def should_detach(verbose):
    """Detach only when somebody is waiting for the prompt and did not ask for the log."""
    return sys.stdout.isatty() and not verbose and "GUAKARO_FOREGROUND" not in os.environ


def start_detached(run_startup_script=True):
    """Start Guakaro in the background and wait until it accepts requests."""
    arguments = [] if run_startup_script else ["--no-startup-script"]
    process = subprocess.Popen(  # pylint: disable=consider-using-with
        [sys.executable, "-I", "-m", "guake.main", *arguments],
        cwd=os.path.expanduser("~"),
        env={name: os.environ[name] for name in ENVIRONMENT if name in os.environ},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    deadline = time.monotonic() + START_TIMEOUT
    while time.monotonic() < deadline and process.poll() is None:
        try:
            return dbus.SessionBus().get_object(None, None)
        except dbus.DBusException:
            time.sleep(0.1)
    return None
