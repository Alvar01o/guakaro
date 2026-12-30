# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name
import time

import gi
import pytest

gi.require_version("Gtk", "3.0")
gi.require_version("Vte", "2.91")
from gi.repository import GLib
from gi.repository import Gtk
from gi.repository import Vte

from guake import clipboard_parser
from guake.output_bridge import OutputBridge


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
    OutputBridge(terminal, clipboard_parser.listener(texts.append))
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


def test_listeners_can_come_when_the_terminal_is_in_use(terminal):
    terminal.feed_child(b"echo be''fore; sleep 0.3; echo af''ter\n")
    assert wait_for(lambda: "before" in text_of(terminal))
    output = []
    bridge = OutputBridge(terminal, output.append)
    assert wait_for(lambda: "after" in text_of(terminal))
    more = []
    bridge.listeners.append(more.append)
    terminal.feed_child(b"echo mo''re; exit\n")
    assert wait_for(lambda: more and more[-1] == b"")
    assert b"after\r\n" in b"".join(output) and b"after" not in b"".join(more)
    assert b"more\r\n" in b"".join(more)
