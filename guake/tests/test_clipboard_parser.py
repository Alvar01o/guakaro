# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name
import base64

import pytest

from guake import clipboard_parser
from guake.clipboard_parser import ClipboardParser


def sequence(text, target=b"c", end=b"\x07"):
    return b"\x1b]52;" + target + b";" + base64.b64encode(text.encode()) + end


@pytest.mark.parametrize("size", [1, 2, 3, 7, 1000])
def test_parser_finds_the_texts_in_pieces(size):
    data = (
        b"text \x1b[1m"
        + sequence("one")
        + b"\x1b]0;title\x07"
        + sequence("two ñ\n", b"", b"\x1b\\")
        + b"\x1b]52;c;AAA\x1b[0m"
        + sequence("three", b"s0")
        + b"\x1b]5"
    )
    parser = ClipboardParser()
    texts = []
    for start in range(0, len(data), size):
        end = start + size
        texts += parser.feed(data[start:end])
    assert texts == ["one", "two ñ\n", "three"]


@pytest.mark.parametrize(
    "data",
    [
        b"\x1b]52;c;?\x07",
        b"\x1b]52;c;\x07",
        b"\x1b]52;c\x07",
        b"\x1b]52;c;not base64!\x07",
        b"\x1b]52;c;" + base64.b64encode(b"\xff\xfe") + b"\x07",
        sequence("selection of X11", b"p"),
    ],
)
def test_parser_ignores_other_requests(data):
    parser = ClipboardParser()
    assert not parser.feed(data)
    assert parser.feed(sequence("next")) == ["next"]


def test_parser_has_a_limit(monkeypatch):
    monkeypatch.setattr(clipboard_parser, "MAX_LENGTH", 100)
    parser = ClipboardParser()
    assert not parser.feed(b"\x1b]52;c;" + b"A" * 200)
    assert not parser.feed(b"A" * 200 + b"\x07")
    assert parser.sequence is None
