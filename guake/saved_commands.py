# SPDX-License-Identifier: GPL-2.0-or-later
"""Commands saved by the user, in the file of the custom commands of Guake.

That file can have menus inside other menus. They are kept as they are, and so is everything else
that a person has written in the file.
"""

import json
import logging
import os
import tempfile

from pathlib import Path

log = logging.getLogger(__name__)


class SavedCommandsError(Exception):
    """The file can not be read or written"""


class SavedCommand:
    def __init__(self, item, siblings, menus=()):
        self.item = item
        self.siblings = siblings
        self.menus = menus

    @property
    def name(self):
        return str(self.item.get("description", ""))

    @property
    def command(self):
        command = self.item.get("cmd", "")
        if isinstance(command, list):
            command = " ".join(str(part) for part in command)
        return str(command).strip()

    def matches(self, words):
        """If it has all the words, in its name, its command or its menus"""
        text = " ".join((self.name, self.command, *self.menus)).lower()
        return all(word in text for word in words)

    def rank(self, words):
        """The commands whose name begins with what has been written go first"""
        name = self.name.lower()
        text = " ".join(words)
        return 0 if name.startswith(text) else 1 if text in name else 2


class SavedCommands:
    def __init__(self, filename):
        # The file can be a link to another one, for example in a repository
        self.path = Path(filename).expanduser().resolve()
        self.items = []

    def load(self):
        self.items = []
        try:
            text = self.path.read_text(encoding="utf-8")
            items = json.loads(text) if text.strip() else []
        except FileNotFoundError:
            return
        except (OSError, ValueError) as error:
            raise SavedCommandsError(str(error)) from error
        if not isinstance(items, list):
            raise SavedCommandsError(_("It has to be a list of commands"))
        self.items = items

    def commands(self):
        return list(self.commands_in(self.items, ()))

    def commands_in(self, items, menus):
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "menu":
                children = item.get("items")
                if isinstance(children, list):
                    name = str(item.get("description", ""))
                    yield from self.commands_in(children, (*menus, name))
            else:
                command = SavedCommand(item, items, menus)
                if command.command:
                    yield command

    def find(self, text):
        words = text.lower().split()
        found = [command for command in self.commands() if command.matches(words)]
        return sorted(found, key=lambda command: command.rank(words))

    def add(self, name, command):
        self.items.append({"description": name, "cmd": [command]})
        self.save()

    def change(self, saved, name, command):
        saved.item["description"] = name
        if command != saved.command:
            saved.item["cmd"] = [command]
        self.save()

    def remove(self, saved):
        # Two commands can be equal
        position = next(i for i, item in enumerate(saved.siblings) if item is saved.item)
        del saved.siblings[position]
        self.save()

    def save(self):
        """Replace the file at once, so that it is never left half written"""
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            descriptor, temporary = tempfile.mkstemp(dir=self.path.parent, prefix=".commands-")
            with os.fdopen(descriptor, "w", encoding="utf-8") as file:
                json.dump(self.items, file, ensure_ascii=False, indent=2)
                file.write("\n")
            if self.path.exists():
                os.chmod(temporary, self.path.stat().st_mode & 0o777)
            os.replace(temporary, self.path)
        except OSError as error:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
            raise SavedCommandsError(str(error)) from error
