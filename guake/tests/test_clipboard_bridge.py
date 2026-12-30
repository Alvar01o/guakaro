# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name
import base64
import time

import gi
import pytest

gi.require_version("Gtk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import GLib
from gi.repository import Gtk
from gi.repository import Vte

from guake import clipboard_bridge
from guake.clipboard_bridge import ClipboardBridge
from guake.clipboard_bridge import ClipboardParser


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
    monkeypatch.setattr(clipboard_bridge, "MAX_LENGTH", 100)
    parser = ClipboardParser()
    assert not parser.feed(b"\x1b]52;c;" + b"A" * 200)
    assert not parser.feed(b"A" * 200 + b"\x07")
    assert parser.sequence is None


@pytest.fixture
def terminal():
    window = Gtk.OffscreenWindow()
    terminal = Vte.Terminal()
    window.set_default_size(800, 400)
    window.add(terminal)
    window.show_all()
    terminal.exits = []
    terminal.connect("child-exited", lambda _terminal, status: terminal.exits.append(status))
    terminal.spawn_sync(Vte.PtyFlags.DEFAULT, "/", ["/bin/sh"], ["PS1=> "], 0, None, None, None)
    yield terminal
    window.destroy()


def wait_for(condition):
    deadline = time.monotonic() + 5
    while not condition() and time.monotonic() < deadline:
        while GLib.MainContext.default().iteration(False):
            pass
        time.sleep(0.005)
    return condition()


def text_of(terminal):
    if hasattr(terminal, "get_text_format"):
        return terminal.get_text_format(Vte.Format.TEXT) or ""
    return terminal.get_text(None)[0] or ""


def test_programs_can_copy(terminal):
    texts = []
    shell_pty = terminal.get_pty()
    ClipboardBridge(terminal, texts.append)
    assert terminal.get_pty() is not shell_pty

    terminal.feed_child(b"printf 'be''fore\\033]52;c;aG9sYQ==\\007after\\n'\n")
    assert wait_for(lambda: texts == ["hola"])
    assert wait_for(lambda: "beforeafter" in text_of(terminal))
    size = f"{terminal.get_row_count()} {terminal.get_column_count()}"
    terminal.feed_child(b"stty size\n")
    assert wait_for(lambda: size in text_of(terminal))
    terminal.feed_child(b"exit 3\n")
    assert wait_for(lambda: terminal.exits)
    assert terminal.exits == [3 << 8]
