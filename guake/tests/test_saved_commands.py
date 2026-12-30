# -*- coding: utf-8; -*-
import json

import gi
import pytest

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from guake import command_finder
from guake.command_finder import CommandFinder
from guake.saved_commands import SavedCommands
from guake.saved_commands import SavedCommandsError
from guake.tests.test_guake import g  # noqa: F401 pylint: disable=unused-import

ITEMS = [
    {
        "type": "menu",
        "description": "Docker",
        "note": "kept",
        "items": [{"description": "clean", "cmd": ["docker", "system", "prune"]}],
    },
    {"description": "Status", "cmd": ["git status", ""], "note": "kept"},
    {"description": "Undo the last commit", "cmd": "git reset --soft HEAD^"},
    "not a command",
    {"description": "empty", "cmd": []},
]


@pytest.fixture
def path(tmp_path):
    path = tmp_path / "folder" / "commands.json"
    path.parent.mkdir()
    path.write_text(json.dumps(ITEMS))
    return path


def names(commands):
    return [command.name for command in commands]


def test_find(path):
    commands = SavedCommands(path)
    commands.load()
    assert names(commands.find("")) == ["clean", "Status", "Undo the last commit"]
    assert [command.command for command in commands.commands()] == [
        "docker system prune",
        "git status",
        "git reset --soft HEAD^",
    ]
    assert names(commands.find("GIT last")) == ["Undo the last commit"]
    assert names(commands.find("docker")) == ["clean"]
    # The name goes before the command
    commands.add("git", "tig")
    assert names(commands.find("git"))[0] == "git"
    assert not commands.find("nothing")


def test_changes_keep_the_rest_of_the_file(path):
    commands = SavedCommands(path)
    commands.load()
    clean, status, undo = commands.commands()
    commands.change(clean, "Clean everything", "docker system prune")
    commands.change(status, "Status ñ", "git status -s")
    commands.remove(undo)
    commands.add("New", "ls")
    items = json.loads(path.read_text(encoding="utf-8"))
    assert items[0]["note"] == "kept"
    assert items[0]["items"] == [
        {"description": "Clean everything", "cmd": ["docker", "system", "prune"]}
    ]
    assert items[1] == {"description": "Status ñ", "cmd": ["git status -s"], "note": "kept"}
    assert items[2:] == ["not a command", ITEMS[4], {"description": "New", "cmd": ["ls"]}]
    assert [file.name for file in path.parent.iterdir()] == ["commands.json"]


def test_file_which_does_not_exist(tmp_path):
    commands = SavedCommands(tmp_path / "new" / "commands.json")
    commands.load()
    assert not commands.commands()
    commands.add("One", "ls")
    commands.load()
    assert names(commands.commands()) == ["One"]


def test_links_are_kept(path, tmp_path):
    link = tmp_path / "link.json"
    link.symlink_to(path)
    commands = SavedCommands(link)
    commands.load()
    commands.add("One", "ls")
    assert link.is_symlink() and "One" in path.read_text()


@pytest.mark.parametrize("text", ["[{", '{"description": "ls"}'])
def test_wrong_files_are_not_replaced(path, text):
    path.write_text(text)
    with pytest.raises(SavedCommandsError):
        SavedCommands(path).load()
    finder = CommandFinder(None, path)
    assert not finder.new.get_sensitive() and str(path) in finder.empty.get_text()
    finder.destroy()
    assert path.read_text() == text


def test_finder(path, monkeypatch):
    finder = CommandFinder(None, path)
    assert len(finder.list.get_children()) == 3
    finder.search.set_text("status")
    finder.update()
    assert finder.selected().command == "git status"
    finder.choose(finder.WRITE)
    assert finder.chosen == "git status"

    class Answer:
        def __init__(self, *_args, **_kwargs):
            pass

        def ask(self):
            return ("Disk", "df -h")

    monkeypatch.setattr(command_finder, "CommandDialog", Answer)
    finder.on_new(None)
    assert finder.selected().name == "Disk" and len(finder.list.get_children()) == 4
    finder.move(1)
    assert finder.selected().name == "clean"
    finder.on_edit(None)
    assert finder.selected().command == "df -h"
    monkeypatch.setattr(command_finder.Gtk.MessageDialog, "run", lambda _: Gtk.ResponseType.OK)
    finder.on_delete(None)
    assert names(row.command for row in finder.list.get_children()) == [
        "Status",
        "Undo the last commit",
        "Disk",
    ]
    finder.destroy()


@pytest.mark.parametrize("answer", [("ls", True), ("ls", False), None])
def test_command_in_the_terminal(g, mocker, answer):  # noqa: F811
    finder = mocker.patch("guake.guake_app.CommandFinder")
    finder.return_value.ask.return_value = answer
    terminal = g.get_notebook().get_current_terminal()
    feed = mocker.patch.object(terminal, "feed_child")
    g.accel_search_commands()
    assert [call.args[0] for call in feed.call_args_list] == (
        [] if answer is None else ["ls\n" if answer[1] else "ls"]
    )
