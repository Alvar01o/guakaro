# SPDX-License-Identifier: GPL-2.0-or-later
"""Tabs, panes and commands of a project, described in a file inside of it.

The file can come from anywhere, like a repository which has just been downloaded, so its commands
only run after the user has seen and accepted them. Any change in the file asks again.
"""

import hashlib
import json
import logging
import os

from dataclasses import dataclass
from dataclasses import field
from pathlib import Path

import yaml

FILE_NAME = ".guakaro.yml"
TRUSTED_FILE = "trusted-projects.json"
LAYOUTS = {"columns": "dual_v", "rows": "dual_h"}
MAX_PANES = 12

log = logging.getLogger(__name__)


class ProjectError(Exception):
    """The file of the project is not valid. The message is meant for the user."""


@dataclass
class Pane:
    directory: str
    command: str = ""


@dataclass
class Tab:
    name: str
    color: str = ""
    layout: str = "columns"
    panes: list = field(default_factory=list)


@dataclass
class Project:
    directory: str
    tabs: list
    digest: str

    def commands(self):
        """The (tab, directory, command) of everything the project wants to run"""
        return [
            (tab.name, pane.directory, pane.command)
            for tab in self.tabs
            for pane in tab.panes
            if pane.command
        ]


def find(directory):
    """Whether a directory has a project"""
    return (Path(directory) / FILE_NAME).is_file()


def load(directory):
    directory = Path(directory).resolve()
    try:
        content = (directory / FILE_NAME).read_bytes()
        data = yaml.safe_load(content.decode("utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ProjectError(str(error)) from error
    data = _mapping(data, "the file", {"tabs"})
    tabs = data.get("tabs")
    if not isinstance(tabs, list) or not tabs:
        raise ProjectError('"tabs" must be a list with at least one tab')
    return Project(
        directory=str(directory),
        tabs=[_tab(tab, f"tab {index}", directory) for index, tab in enumerate(tabs, 1)],
        digest=hashlib.sha256(content).hexdigest(),
    )


def _mapping(data, where, allowed):
    if not isinstance(data, dict):
        raise ProjectError(f"{where} must have options such as {', '.join(sorted(allowed))}")
    unknown = [str(key) for key in data if key not in allowed]
    if unknown:
        raise ProjectError(f"{where} has unknown options: {', '.join(unknown)}")
    return data


def _text(data, key, where):
    text = data.get(key)
    if text is None:
        return ""
    if isinstance(text, (dict, list, bool)):
        raise ProjectError(f'"{key}" of {where} must be a text')
    text = str(text).strip()
    # What the user accepts has to be exactly what runs
    if not all(character.isprintable() for character in text):
        raise ProjectError(f'"{key}" of {where} must be a single line without control characters')
    return text


def _directory(data, where, parent):
    directory = (Path(parent) / os.path.expanduser(_text(data, "directory", where))).resolve()
    if not directory.is_dir():
        raise ProjectError(f"the directory of {where} does not exist: {directory}")
    return str(directory)


def _tab(data, where, parent):
    if isinstance(data, str):
        data = {"command": data}
    data = _mapping(data, where, {"name", "color", "directory", "command", "panes", "layout"})
    directory = _directory(data, where, parent)
    layout = _text(data, "layout", where) or "columns"
    if layout not in LAYOUTS:
        raise ProjectError(f'"layout" of {where} must be one of {", ".join(LAYOUTS)}')
    panes = data.get("panes")
    if panes is None:
        panes = [Pane(directory, _text(data, "command", where))]
    elif "command" in data:
        raise ProjectError(f'{where} must have either "command" or "panes"')
    elif not isinstance(panes, list) or not 0 < len(panes) <= MAX_PANES:
        raise ProjectError(f'"panes" of {where} must be a list of up to {MAX_PANES} panes')
    else:
        panes = [
            _pane(pane, f"pane {index} of {where}", directory)
            for index, pane in enumerate(panes, 1)
        ]
    name = _text(data, "name", where) or panes[0].command or Path(directory).name
    return Tab(name, _text(data, "color", where), layout, panes)


def _pane(data, where, parent):
    if data is None or isinstance(data, str):
        data = {"command": data}
    data = _mapping(data, where, {"directory", "command"})
    return Pane(_directory(data, where, parent), _text(data, "command", where))


def layout_panes(tab, run_commands):
    """The panes of a tab in the format used to restore a session"""
    result = []
    for index, pane in enumerate(tab.panes):
        missing = len(tab.panes) - index
        if missing > 1:
            result.append({"type": LAYOUTS[tab.layout], "directory": None, "position": 1 / missing})
        result.append(
            {
                "type": "term",
                "directory": pane.directory,
                "custom_colors": None,
                "command": pane.command if run_commands else "",
            }
        )
    return result


class TrustStore:
    """Files whose commands have been accepted by the user"""

    def __init__(self, config_directory):
        self.path = Path(config_directory) / TRUSTED_FILE

    def _read(self):
        try:
            trusted = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return trusted if isinstance(trusted, dict) else {}

    def is_trusted(self, project):
        return self._read().get(project.directory) == project.digest

    def trust(self, project):
        trusted = self._read()
        trusted[project.directory] = project.digest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(trusted, indent=2), encoding="utf-8")
        temporary.replace(self.path)
