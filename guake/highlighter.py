# SPDX-License-Identifier: GPL-2.0-or-later
"""Highlight words such as ERROR in a terminal.

They are drawn over the text, like a marker pen, so what the programs write is never changed.
"""

import re
import unicodedata

COLORS = ("red", "yellow", "green")
# Position of each color in the palette of the terminal
PALETTE = {"red": 1, "yellow": 3, "green": 2}
OPACITY = 0.38


def parse_words(text):
    return [word.strip() for word in text.split(",") if word.strip()]


def compile_words(words):
    """Expression for the words of each color, or None if there are not any.

    A word in lower case matches any case, and the others only the one they have.
    """
    groups = []
    for color, texts in words.items():
        # The longest one goes first, so that "error code" is not taken as "error"
        options = [
            re.escape(text) if text != text.lower() else f"(?i:{re.escape(text)})"
            for text in sorted(texts, key=len, reverse=True)
        ]
        if options:
            groups.append(f"(?P<{color}>{'|'.join(options)})")
    if not groups:
        return None
    return re.compile(rf"(?<!\w)(?:{'|'.join(groups)})(?!\w)")


def text_width(text):
    """Columns that a text takes in the terminal"""
    if text.isascii():
        return len(text)
    return sum(
        (
            0
            if unicodedata.combining(char) or unicodedata.category(char) in ("Mn", "Me", "Cf")
            else 2 if unicodedata.east_asian_width(char) in "WF" else 1
        )
        for char in text
    )


def find_words(expression, text):
    """Color, column and width of each word of a line"""
    return [
        (match.lastgroup, text_width(text[: match.start()]), text_width(match.group()))
        for match in expression.finditer(text)
    ]


class Highlighter:
    def __init__(self, terminal, settings):
        self.terminal = terminal
        self.settings = settings
        self.expression = None
        self.handler = settings.connect("changed", self.on_setting_changed)
        terminal.connect("destroy", lambda _terminal: settings.disconnect(self.handler))
        terminal.connect_after("draw", self.draw)
        terminal.connect("contents-changed", self.on_contents_changed)
        self.load()

    def on_setting_changed(self, _settings, key):
        if key.startswith("highlight-"):
            self.load()
            self.terminal.queue_draw()

    def load(self):
        self.expression = None
        if self.settings.get_boolean("highlight-words"):
            self.expression = compile_words(
                {
                    color: parse_words(self.settings.get_string(f"highlight-{color}"))
                    for color in COLORS
                }
            )

    def on_contents_changed(self, terminal):
        # VTE only draws the characters that change, but a new one can complete or break a word
        if self.expression:
            terminal.queue_draw()

    def draw(self, terminal, context):
        palette = terminal.palette_in_use
        if not self.expression or not palette:
            return False
        style = terminal.get_style_context()
        padding = style.get_padding(style.get_state())
        width, height = terminal.get_char_width(), terminal.get_char_height()
        scroll = terminal.get_vadjustment().get_value()
        first = int(scroll)
        for row in range(first, first + terminal.get_row_count() + 1):
            for color, column, columns in find_words(self.expression, terminal.get_row_text(row)):
                rgba = palette[PALETTE[color]]
                context.set_source_rgba(rgba.red, rgba.green, rgba.blue, OPACITY)
                context.rectangle(
                    padding.left + column * width,
                    padding.top + (row - scroll) * height,
                    columns * width,
                    height,
                )
                context.fill()
        return False
