# -*- coding: utf-8; -*-
import pytest

from guake.dialogs import PasteDialog
from guake.tests.test_guake import g  # noqa: F401 pylint: disable=unused-import


@pytest.fixture
def paste(g, mocker):  # noqa: F811
    """Paste a text and return what the terminal gets, and how many times it has asked"""
    dialog = mocker.patch("guake.terminal.PasteDialog")
    terminal = g.get_notebook().get_current_terminal()
    mocker.patch("guake.terminal.CommandWatcher.foreground_process", return_value=None)

    def do_paste(text, answer=(True, True)):
        dialog.reset_mock()
        dialog.return_value.ask.return_value = answer
        written = []
        terminal.paste(text, written.append)
        return written, dialog.call_count

    do_paste.settings = g.settings.general
    do_paste.settings.set_boolean("confirm-paste", True)
    yield do_paste
    do_paste.settings.reset("confirm-paste")


def test_one_line_is_not_run(paste):
    assert paste("ls -la\n") == (["ls -la"], 0)
    assert paste("ls") == (["ls"], 0)
    assert paste("\n") == (["\n"], 0)


def test_several_lines(paste):
    assert paste("one\r\ntwo\n") == (["one\r\ntwo"], 1)
    assert paste("one\ntwo", (False, True)) == ([], 1)
    assert paste("one\ntwo", (True, False)) == (["one\ntwo"], 1)
    assert not paste.settings.get_boolean("confirm-paste")
    assert paste("one\ntwo\n") == (["one\ntwo\n"], 0)


def test_cancel_does_not_turn_it_off(paste):
    assert paste("one\ntwo", (False, False)) == ([], 1)
    assert paste.settings.get_boolean("confirm-paste")


@pytest.mark.parametrize("name,asked", [("vim", 0), ("python3", 0), ("ssh", 1), ("-zsh", 1)])
def test_only_for_shells(paste, mocker, name, asked):
    mocker.patch("guake.terminal.CommandWatcher.foreground_process", return_value=5)
    mocker.patch("guake.terminal.get_process_name", return_value=name)
    written, times = paste("one\ntwo\n")
    assert times == asked and written == ["one\ntwo" if asked else "one\ntwo\n"]


def test_dialog():
    dialog = PasteDialog(None, ["a\tb\x1b", "x" * 1000] * 300)
    dialog.never.set_active(True)
    dialog.run = lambda: -5
    dialog.show_all = lambda: None
    assert dialog.ask() == (True, False)
