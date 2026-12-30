# SPDX-License-Identifier: GPL-2.0-or-later
"""Desktop notifications, which Linux provides through libnotify."""

import html
import logging
import re
import subprocess

from threading import Thread

log = logging.getLogger(__name__)

# The texts are passed as arguments so they are never interpreted as AppleScript
SCRIPT = """on run argv
    display notification (item 2 of argv) with title (item 1 of argv)
end run"""


def plain_text(markup):
    """Remove the Pango markup, which macOS notifications do not support."""
    return html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", "", markup or ""))


def _notify(title, body):
    try:
        subprocess.run(
            ["/usr/bin/osascript", "-e", SCRIPT, title, body],
            check=True,
            capture_output=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as ex:
        log.warning("Unable to show the notification: %s", ex)


def show_message(brief, body=None):
    Thread(target=_notify, args=(plain_text(brief), plain_text(body)), daemon=True).start()
