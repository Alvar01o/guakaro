# SPDX-License-Identifier: GPL-2.0-or-later
"""Environment of the shells, as applications not started from a terminal get a minimal one."""

import os
import subprocess

LOCALE_DIR = "/usr/share/locale"
FALLBACK_LANG = "en_US.UTF-8"


def _system_language():
    """Return the language and region of the system, such as "es_ES"."""
    try:
        output = subprocess.run(
            ["/usr/bin/defaults", "read", "-g", "AppleLocale"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    return output.strip().split("@")[0]


def setup_environment():
    """Make sure the shells use UTF-8, in the language of the system when it is supported."""
    if any(os.environ.get(name) for name in ("LC_ALL", "LC_CTYPE", "LANG")):
        return
    lang = f"{_system_language()}.UTF-8"
    os.environ["LANG"] = lang if os.path.isdir(f"{LOCALE_DIR}/{lang}") else FALLBACK_LANG
