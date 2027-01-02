# SPDX-License-Identifier: GPL-2.0-or-later
"""Name of the application in the interface, whose texts and translations come from Guake."""

import re

NAME = "Guakaro"
WEBSITE = "https://alvar01o.github.io/guakaro/"


def rename(text):
    """Change the name of the application, but not the commands and files called "guake"."""
    return re.sub(r"\bGuake\b", NAME, text) if text else text


def translate(gettext):
    """Make a gettext function that also changes the name of the application."""

    def translated(message):
        # An empty message would return the header of the translation file
        return rename(gettext(message)) if message else message

    return translated
