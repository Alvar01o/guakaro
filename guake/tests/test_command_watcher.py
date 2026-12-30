# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name
from types import SimpleNamespace

import pytest

from guake import command_watcher
from guake.command_watcher import CommandWatcher
from guake.command_watcher import describe_duration


class Settings:
    enabled = True

    def get_boolean(self, _key):
        return self.enabled


class Terminal:
    process = None


class Watcher(CommandWatcher):
    """A watcher with a clock and a terminal which are changed by hand"""

    def __init__(self, monkeypatch):
        self.terminal = Terminal()
        manager = SimpleNamespace(
            iter_terminals=lambda: [self.terminal] if self.terminal else [],
            iter_notebooks=lambda: [],
        )
        settings = SimpleNamespace(general=Settings())
        super().__init__(SimpleNamespace(notebook_manager=manager, settings=settings))
        self.watched = False
        self.now = 1000
        self.messages = []
        monkeypatch.setattr(command_watcher.time, "monotonic", lambda: self.now)
        monkeypatch.setattr(command_watcher, "get_process_name", lambda _process: "make")
        monkeypatch.setattr(
            command_watcher.notifier, "showMessage", lambda *args: self.messages.append(args)
        )

    def is_watched(self, terminal):
        return self.watched

    @staticmethod
    def foreground_process(terminal):
        return terminal.process

    def run(self, seconds, process=5):
        self.terminal.process = process
        self.check()
        self.now += seconds
        self.check()
        self.terminal.process = None
        self.check()


@pytest.fixture
def watcher(monkeypatch):
    monkeypatch.setitem(command_watcher.__dict__, "_", str)
    return Watcher(monkeypatch)


def test_long_command(watcher):
    watcher.run(133)
    assert watcher.messages == [("make has finished", "It took 2 min 13 s")]
    watcher.check()
    assert len(watcher.messages) == 1


def test_short_command(watcher):
    watcher.run(5)
    assert not watcher.messages


def test_command_being_watched(watcher):
    watcher.watched = True
    watcher.run(60)
    assert not watcher.messages


def test_window_hidden_just_after_the_command(watcher):
    watcher.watched = True
    watcher.terminal.process = 5
    watcher.check()
    watcher.now += 60
    watcher.check()
    watcher.terminal.process = None
    watcher.watched = False
    watcher.check()
    assert not watcher.messages


def test_disabled(watcher):
    watcher.guake.settings.general.enabled = False
    watcher.run(60)
    assert not watcher.messages


def test_closed_terminal(watcher):
    watcher.terminal.process = 5
    watcher.check()
    watcher.now += 60
    watcher.terminal = None
    watcher.check()
    assert not watcher.messages
    assert not watcher.running


def test_describe_duration():
    assert describe_duration(12.4) == "12 s"
    assert describe_duration(119.6) == "2 min 0 s"
    assert describe_duration(3 * 3600 + 5 * 60) == "3 h 5 min"
