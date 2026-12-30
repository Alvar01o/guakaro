# SPDX-License-Identifier: GPL-2.0-or-later
"""Let the programs of a terminal copy to the clipboard, also from another computer (OSC 52).

VTE ignores that sequence, so it is looked for in the output before VTE reads it.
"""

import base64
import binascii
import re

from gi.repository import GLib

START = b"\x1b]52;"
END = re.compile(rb"[\x07\x1b]")
# Characters of a sequence, whose text is a third shorter
MAX_LENGTH = 4 * 1024 * 1024


class ClipboardParser:
    """Find in the output of a terminal the texts to be copied, even if they come in pieces"""

    def __init__(self):
        self.pending = b""
        self.sequence = None

    def feed(self, data):
        """Return the texts whose sequence ends in this data"""
        texts = []
        data = self.pending + data
        self.pending = b""
        while data:
            if self.sequence is None:
                start = data.find(START)
                if start < 0:
                    # The beginning of a sequence may be the last thing that came
                    escape = data.rfind(b"\x1b", -len(START) + 1)
                    if escape >= 0 and START.startswith(data[escape:]):
                        self.pending = data[escape:]
                    break
                self.sequence = bytearray()
                data = data[start:].removeprefix(START)
            end = END.search(data)
            position = end.start() if end else len(data)
            self.sequence += data[:position]
            if end is None:
                if len(self.sequence) > MAX_LENGTH:
                    self.sequence = None
                break
            data = data[position:]
            if data == b"\x1b":
                self.pending = data
                break
            if data.startswith((b"\x07", b"\x1b\\")):
                text = self.decode(bytes(self.sequence))
                if text is not None:
                    texts.append(text)
                data = data[1:]
            # Otherwise, another sequence has interrupted this one
            self.sequence = None
        return texts

    @staticmethod
    def decode(sequence):
        """Text of a sequence. The requests to read the clipboard are never answered."""
        target, separator, content = sequence.partition(b";")
        # "p" is the selection of X11, which is not the clipboard
        if not separator or content in (b"", b"?") or (target and not set(target) & set(b"cs")):
            return None
        try:
            return base64.b64decode(content, validate=True).decode()
        except (binascii.Error, UnicodeDecodeError):
            return None


def listener(on_copy):
    """Listener of an OutputBridge which gives the texts to be copied to the main thread"""
    parser = ClipboardParser()

    def listen(data):
        for text in parser.feed(data):
            GLib.idle_add(on_copy, text)

    return listen
