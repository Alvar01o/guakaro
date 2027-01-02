# SPDX-License-Identifier: GPL-2.0-or-later
"""What a terminal is connected to: AWS profile, Kubernetes context, git branch and SSH host.

This is meant to be safe to use next to production systems, so it only reads local files and never
talks to anything:

- It does not run programs such as aws, kubectl or git, which could use the network or refresh a
  session. It reads the files that they use.
- It only gives back names. It never reads the credentials of the files that it opens, and it does
  not log what it finds.
- Whatever it finds is cleaned, because it comes from files and programs that the user does not
  control, and it is shown in the interface.
"""

import fnmatch
import os

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

MAX_FILE_SIZE = 1024 * 1024
MAX_NAME_LENGTH = 48
MAX_PARENTS = 32
MAX_CACHED_FILES = 64
DEFAULT_PRODUCTION = ("prod", "production", "prd")

# Options of ssh which take a value, so that it is not taken for the host
SSH_OPTIONS_WITH_VALUE = set("BbcDEeFIiJLlmOopQRSWw")


def clean(text) -> str:
    """A name that can be shown without surprises: a single line, printable and short"""
    text = "".join(character for character in str(text) if character.isprintable()).strip()
    if len(text) > MAX_NAME_LENGTH:
        text = text[: MAX_NAME_LENGTH - 1] + "…"
    return text


@dataclass(frozen=True)
class Context:
    aws: str = ""
    kube: str = ""
    git: str = ""
    ssh: str = ""
    production: bool = False

    def items(self):
        """(kind, name) of what is known, in the order to show it"""
        return [
            (kind, name)
            for kind, name in (
                ("ssh", self.ssh),
                ("aws", self.aws),
                ("kube", self.kube),
                ("git", self.git),
            )
            if name
        ]


def is_production(names, patterns=DEFAULT_PRODUCTION) -> bool:
    """Whether any name matches a pattern. A pattern without * matches inside of the name."""
    for pattern in patterns:
        pattern = pattern.strip().lower()
        if not pattern:
            continue
        if not any(mark in pattern for mark in "*?["):
            pattern = f"*{pattern}*"
        if any(fnmatch.fnmatchcase(name.lower(), pattern) for name in names if name):
            return True
    return False


_cache = {}


def _read_lines(path):
    """The lines of a small text file. Nothing if it is too big, or can not be read.

    They are kept until the file changes, because they are asked for every few seconds.
    """
    try:
        status = path.stat()
        if status.st_size > MAX_FILE_SIZE:
            return []
        key = (status.st_mtime_ns, status.st_size)
        cached = _cache.get(path)
        if cached and cached[0] == key:
            return cached[1]
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    if len(_cache) >= MAX_CACHED_FILES:
        _cache.clear()
    _cache[path] = (key, lines)
    return lines


def aws_profile(environ) -> str:
    return clean(environ.get("AWS_PROFILE") or environ.get("AWS_DEFAULT_PROFILE") or "")


def kube_context(environ, home) -> str:
    """Current context of the first kubeconfig that sets one, as kubectl chooses it.

    The file is read line by line looking for one key, instead of loading it as YAML, so the
    tokens and certificates inside of it are never parsed.
    """
    paths = [path for path in (environ.get("KUBECONFIG") or "").split(os.pathsep) if path]
    for path in paths or [str(Path(home) / ".kube" / "config")]:
        for line in _read_lines(Path(path).expanduser()):
            if line.startswith("current-context:"):
                name = line.split(":", 1)[1].split(" #", 1)[0].strip().strip("'\"")
                if name:
                    return clean(name)
    return ""


def _git_dir(directory):
    """The .git directory of the repository which has the directory, or None"""
    path = Path(directory).resolve()
    for parent in [path, *path.parents][:MAX_PARENTS]:
        dot_git = parent / ".git"
        if dot_git.is_file():
            # A worktree or a submodule: the file says where the repository is
            first = next(iter(_read_lines(dot_git)), "")
            if not first.startswith("gitdir:"):
                return None
            dot_git = (parent / first.split(":", 1)[1].strip()).resolve()
        if dot_git.is_dir():
            return dot_git
    return None


def _is_hash(text) -> bool:
    return len(text) >= 7 and all(c in "0123456789abcdef" for c in text)


def _commit_of(git_dir, ref) -> str:
    """Commit a ref points to, read from its file or from packed-refs (never runs git)"""
    common = git_dir
    for line in _read_lines(git_dir / "commondir"):
        common = (git_dir / line.strip()).resolve()
        break
    for folder in (git_dir, common):
        value = next(iter(_read_lines(folder / ref)), "").strip()
        if _is_hash(value):
            return value
    for line in _read_lines(common / "packed-refs"):
        commit, _, name = line.strip().partition(" ")
        if name == ref and _is_hash(commit):
            return commit
    return ""


def git_branch(directory) -> str:
    """Branch of the repository which has the directory, or the start of the commit if detached"""
    git_dir = _git_dir(directory)
    if git_dir is None:
        return ""
    head = next(iter(_read_lines(git_dir / "HEAD")), "")
    if head.startswith("ref:"):
        return clean(head.split("/", 2)[-1] if "/" in head else "")
    return clean(head[:7])


def git_label(directory) -> str:
    """Branch and short hash of the last commit, like "main - 1a2b3c4", or just the branch"""
    git_dir = _git_dir(directory)
    branch = git_branch(directory)
    if git_dir is None or not branch:
        return branch
    head = next(iter(_read_lines(git_dir / "HEAD")), "")
    if not head.startswith("ref:"):
        return branch  # detached: the branch name already is the hash
    commit = _commit_of(git_dir, head.split(":", 1)[1].strip())
    return f"{branch} - {commit[:7]}" if commit else branch


def ssh_host(arguments) -> str:
    """Host of an ssh command, given its arguments (the first one is the program)"""
    if not arguments or os.path.basename(arguments[0]) != "ssh":
        return ""
    rest = iter(arguments[1:])
    for argument in rest:
        if argument == "--":
            argument = next(rest, "")
        elif argument.startswith("-"):
            # "-p 2222" has the value apart, but "-p2222" and "-v" do not
            if len(argument) == 2 and argument[1] in SSH_OPTIONS_WITH_VALUE:
                next(rest, None)
            continue
        host = argument.rsplit("@", 1)[-1]
        return clean(host.split(":", 1)[0] if not host.startswith("[") else host)
    return ""


def read_environ(pid) -> dict:
    """Variables that a process started with. Linux only: the changes made later are not there."""
    try:
        data = Path(f"/proc/{int(pid)}/environ").read_bytes()[:MAX_FILE_SIZE]
    except (OSError, ValueError, TypeError):
        return {}
    result = {}
    for item in data.split(b"\0"):
        name, found, value = item.partition(b"=")
        if found:
            result[os.fsdecode(name)] = os.fsdecode(value)
    return result


def read_arguments(pid) -> list:
    """Command line of a process. Linux only."""
    try:
        data = Path(f"/proc/{int(pid)}/cmdline").read_bytes()[:MAX_FILE_SIZE]
    except (OSError, ValueError, TypeError):
        return []
    return [os.fsdecode(item) for item in data.split(b"\0") if item]


def describe(environ, home, directory, foreground_arguments=(), patterns=DEFAULT_PRODUCTION):
    """The context of a terminal, from the values that the caller has read"""
    aws = aws_profile(environ)
    kube = kube_context(environ, home)
    ssh = ssh_host(list(foreground_arguments))
    return Context(
        aws=aws,
        kube=kube,
        git=git_label(directory) if directory else "",
        ssh=ssh,
        production=is_production([aws, kube, ssh], patterns),
    )


def for_terminal(shell_pid: Optional[int], foreground_pid: Optional[int], directory, patterns):
    """The context of a terminal from its processes, or None if they can not be read"""
    if not shell_pid:
        return None
    arguments = read_arguments(foreground_pid) if foreground_pid else []
    return describe(
        read_environ(shell_pid), os.path.expanduser("~"), directory, arguments, patterns
    )
