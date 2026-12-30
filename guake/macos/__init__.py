# SPDX-License-Identifier: GPL-2.0-or-later
"""macOS replacements for the Linux desktop services Guake depends on.

Everything specific to macOS lives in this package so the rest of the code stays close to upstream.
It is safe to import on any platform: only the submodules touch system frameworks.
"""

import os
import sys

from pathlib import Path

IS_MACOS = sys.platform == "darwin"

APP_NAME = "guakaro"
DEFAULT_FONT = "Menlo 13"


def config_dir() -> Path:
    """Directory holding the settings, the saved tabs and the custom commands."""
    return Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config", APP_NAME).expanduser()


def support_dir() -> Path:
    """Private directory holding runtime files such as the control socket."""
    override = os.environ.get("GUAKARO_RUNTIME_DIR")
    path = Path(override or "~/Library/Application Support/Guakaro").expanduser()
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path
