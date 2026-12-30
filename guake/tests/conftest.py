import os
import tempfile

from guake.macos import IS_MACOS

if IS_MACOS:
    from guake.macos import restoration

    # A crash in a test would make macOS ask something in all the next ones
    restoration.turn_off()
    # Keep the tests away from the real settings, tabs, socket and launch agent
    os.environ["GDK_BACKEND"] = "quartz"
    os.environ["HOME"] = tempfile.mkdtemp(prefix="guakaro-tests-")
    os.environ.pop("XDG_CONFIG_HOME", None)
    os.environ.pop("GUAKARO_RUNTIME_DIR", None)
