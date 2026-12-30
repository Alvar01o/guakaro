# SPDX-License-Identifier: GPL-2.0-or-later
"""Translations. Python is not linked to libintl on macOS, but GTK is."""

import os
import re

from ctypes import c_char_p

from guake.macos.libraries import load_library

_libintl = load_library("libintl.8.dylib")
for _name in ("gettext", "textdomain", "bindtextdomain", "bind_textdomain_codeset"):
    getattr(_libintl, f"libintl_{_name}").restype = c_char_p
_libintl.libintl_gettext.argtypes = [c_char_p]
_libintl.libintl_textdomain.argtypes = [c_char_p]
_libintl.libintl_bindtextdomain.argtypes = [c_char_p, c_char_p]
_libintl.libintl_bind_textdomain_codeset.argtypes = [c_char_p, c_char_p]


def rename(text):
    """Change the name of the application, but not the commands and files called "guake"."""
    return re.sub(r"\bGuake\b", "Guakaro", text) if text else text


def gettext(message):
    # An empty message would return the header of the translation file
    return rename(_libintl.libintl_gettext(message.encode()).decode()) if message else message


def bindtextdomain(domain, directory):
    _libintl.libintl_bindtextdomain(domain.encode(), os.fsencode(directory))
    _libintl.libintl_bind_textdomain_codeset(domain.encode(), b"UTF-8")


def textdomain(domain):
    _libintl.libintl_textdomain(domain.encode())
