# SPDX-License-Identifier: GPL-2.0-or-later
"""Settings storage, which Linux provides through dconf.

GLib's default macOS backend would write to the preferences of the Python interpreter, so a
plain key file is used instead.
"""

import os
import shutil
import subprocess
import tempfile

from pathlib import Path

from gi.repository import GLib
from gi.repository import Gio

from guake.macos import config_dir

ROOT_PATH = "/org/guake/"
OVERRIDES = Path(__file__).with_name("guakaro.gschema.override")


def settings_file() -> Path:
    return config_dir() / "settings.ini"


def settings_backend():
    settings_file().parent.mkdir(parents=True, exist_ok=True)
    return Gio.keyfile_settings_backend_new(str(settings_file()), ROOT_PATH, None)


def save_preferences(filename):
    source = settings_file()
    Path(filename).write_bytes(source.read_bytes() if source.exists() else b"")


def restore_preferences(filename):
    """Merge the saved preferences into the current ones, as "dconf load" does."""
    saved = GLib.KeyFile()
    saved.load_from_file(str(filename), GLib.KeyFileFlags.NONE)
    current = GLib.KeyFile()
    target = settings_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        current.load_from_file(str(target), GLib.KeyFileFlags.KEEP_COMMENTS)
    for group in saved.get_groups()[0]:
        for key in saved.get_keys(group)[0]:
            current.set_value(group, key, saved.get_value(group, key))
    current.save_to_file(str(target))


def compile_schemas(schema_dir):
    """Compile the Guake schemas using the macOS defaults."""
    with tempfile.TemporaryDirectory() as staging:
        for schema in Path(schema_dir).glob("*.gschema.xml"):
            shutil.copy(schema, staging)
        shutil.copy(OVERRIDES, staging)
        subprocess.check_call(
            ["glib-compile-schemas", "--strict", f"--targetdir={os.fspath(schema_dir)}", staging]
        )


def compile_outdated_schemas(schema_dir):
    """Compile the schemas unless they are up to date, as they are when installed by Homebrew."""
    compiled = Path(schema_dir) / "gschemas.compiled"
    sources = [OVERRIDES, *Path(schema_dir).glob("*.gschema.xml")]
    if not compiled.exists() or any(
        source.stat().st_mtime > compiled.stat().st_mtime for source in sources
    ):
        compile_schemas(schema_dir)


if __name__ == "__main__":
    compile_schemas(Path(__file__).parents[1] / "data")
