# SPDX-License-Identifier: GPL-2.0-or-later
"""Access to the C libraries installed along with GTK."""

import ctypes
import os

PREFIXES = (os.environ.get("HOMEBREW_PREFIX"), "/opt/homebrew", "/usr/local", "/opt/local")


def load_library(name):
    """Load a library from the package manager, which is outside of the default search path."""
    for prefix in filter(None, PREFIXES):
        path = os.path.join(prefix, "lib", name)
        if os.path.exists(path):
            return ctypes.CDLL(path)
    return ctypes.CDLL(name)
