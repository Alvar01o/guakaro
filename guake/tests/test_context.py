# pylint: disable=redefined-outer-name
import os
import socket
import subprocess
import sys

import pytest
import yaml

from guake import context

KUBECONFIG = """apiVersion: v1
clusters:
- cluster:
    server: https://example.invalid
  name: demo
contexts:
- context: {cluster: demo, user: demo}
  name: demo-prod
current-context: "demo-prod"  # comment
users:
- name: demo
  user:
    token: SECRET-TOKEN-DO-NOT-READ
"""


@pytest.fixture
def home(tmp_path):
    (tmp_path / ".kube").mkdir()
    (tmp_path / ".kube" / "config").write_text(KUBECONFIG)
    return tmp_path


@pytest.fixture
def no_outside_world(monkeypatch):
    """Anything which starts a program or opens a connection fails"""

    def forbidden(*_args, **_kwargs):
        raise AssertionError("it must only read files")

    for name in ("Popen", "run", "call", "check_call", "check_output"):
        monkeypatch.setattr(subprocess, name, forbidden)
    monkeypatch.setattr(os, "system", forbidden)
    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    # The file is not loaded as YAML, which would parse its tokens
    monkeypatch.setattr(yaml, "safe_load", forbidden)
    monkeypatch.setattr(yaml, "load", forbidden)


def make_repository(path, head="ref: refs/heads/main\n"):
    (path / ".git").mkdir(parents=True)
    (path / ".git" / "HEAD").write_text(head)


def test_reads_the_context_without_running_anything(home, tmp_path, no_outside_world):
    repo = tmp_path / "repo"
    make_repository(repo, "ref: refs/heads/feature/login\n")
    found = context.describe(
        {"AWS_PROFILE": "bims-prod"}, home, repo, ["ssh", "-p", "2222", "deploy@web-1"]
    )
    assert found.aws == "bims-prod"
    assert found.kube == "demo-prod"
    assert found.git == "feature/login"
    assert found.ssh == "web-1"
    assert found.production
    assert "SECRET" not in repr(found)


def test_nothing_is_known_without_files_or_variables(tmp_path):
    found = context.describe({}, tmp_path, tmp_path)
    assert found == context.Context()
    assert found.items() == []
    assert not found.production


def test_the_first_kubeconfig_that_sets_a_context_wins(tmp_path):
    (tmp_path / "a").write_text("apiVersion: v1\n")
    (tmp_path / "b").write_text("current-context: second\n")
    (tmp_path / "c").write_text("current-context: third\n")
    environ = {"KUBECONFIG": os.pathsep.join(str(tmp_path / name) for name in "abc")}
    assert context.kube_context(environ, tmp_path) == "second"


def test_ignores_keys_which_are_not_at_the_top_of_the_file(tmp_path):
    (tmp_path / "config").write_text("contexts:\n  - name: x\n    current-context: nested\n")
    assert context.kube_context({"KUBECONFIG": str(tmp_path / "config")}, tmp_path) == ""


def test_ignores_a_file_that_is_too_big(tmp_path, monkeypatch):
    monkeypatch.setattr(context, "MAX_FILE_SIZE", 20)
    (tmp_path / "config").write_text("current-context: " + "a" * 100)
    assert context.kube_context({"KUBECONFIG": str(tmp_path / "config")}, tmp_path) == ""


def test_the_file_is_read_again_when_it_changes(tmp_path):
    path = tmp_path / "config"
    path.write_text("current-context: local\n")
    environ = {"KUBECONFIG": str(path)}
    assert context.kube_context(environ, tmp_path) == "local"
    path.write_text("current-context: cluster-prod\n")
    os.utime(path, ns=(1, 2**40))
    assert context.kube_context(environ, tmp_path) == "cluster-prod"


def test_names_can_not_carry_control_characters_or_be_huge():
    assert context.clean("prod\x1b[31m\nred\x07") == "prod[31mred"
    assert len(context.clean("x" * 500)) == context.MAX_NAME_LENGTH
    assert context.clean("  spaced  ") == "spaced"


@pytest.mark.parametrize(
    "names, production",
    [
        (["bims-prod-eks"], True),
        (["PRODUCTION"], True),
        (["staging", "dev"], False),
        (["preprod-copy"], True),  # it contains "prod": better to warn than to miss one
        ([""], False),
    ],
)
def test_production_by_name(names, production):
    assert context.is_production(names) is production


def test_production_patterns_can_be_chosen():
    assert context.is_production(["live-eks"], ["live"])
    assert not context.is_production(["prod-eks"], ["live"])
    assert context.is_production(["eks-a1"], ["eks-?1"])
    assert not context.is_production(["prod"], [""])


@pytest.mark.parametrize(
    "arguments, host",
    [
        (["ssh", "server"], "server"),
        (["/usr/bin/ssh", "-p", "2222", "-i", "key", "deploy@web-1"], "web-1"),
        (["ssh", "-p2222", "-v", "web-2"], "web-2"),
        (["ssh", "-J", "jump", "-o", "Compression=yes", "web-3", "ls"], "web-3"),
        (["ssh", "--", "web-4"], "web-4"),
        (["ssh", "-l", "user", "web-5"], "web-5"),
        (["ssh", "user@[::1]"], "[::1]"),
        (["ssh"], ""),
        (["scp", "file", "host:"], ""),
        ([], ""),
    ],
)
def test_host_of_an_ssh_command(arguments, host):
    assert context.ssh_host(arguments) == host


def test_branch_of_a_repository_from_any_folder_inside(tmp_path):
    make_repository(tmp_path)
    inner = tmp_path / "a" / "b"
    inner.mkdir(parents=True)
    assert context.git_branch(inner) == "main"


def test_detached_head_shows_the_start_of_the_commit(tmp_path):
    make_repository(tmp_path, "0123456789abcdef0123456789abcdef01234567\n")
    assert context.git_branch(tmp_path) == "0123456"


def test_branch_of_a_worktree(tmp_path):
    main = tmp_path / "main"
    make_repository(main)
    worktree_git = main / ".git" / "worktrees" / "feature"
    worktree_git.mkdir(parents=True)
    (worktree_git / "HEAD").write_text("ref: refs/heads/feature\n")
    worktree = tmp_path / "feature"
    worktree.mkdir()
    (worktree / ".git").write_text(f"gitdir: {worktree_git}\n")
    assert context.git_branch(worktree) == "feature"


def test_no_branch_outside_of_a_repository(tmp_path):
    assert context.git_branch(tmp_path) == ""


def test_a_broken_git_file_is_ignored(tmp_path):
    (tmp_path / ".git").write_text("not what git writes\n")
    assert context.git_branch(tmp_path) == ""


def test_variables_of_a_process_and_of_one_that_does_not_exist():
    if sys.platform.startswith("linux"):  # it reads /proc
        assert context.read_environ(os.getpid()).get("PATH")
    assert context.read_environ(2**22 + 1) == {}
    assert context.read_environ(None) == {}
    assert context.read_arguments(2**22 + 1) == []


def test_a_terminal_without_a_shell_has_no_context():
    assert context.for_terminal(None, None, "/", context.DEFAULT_PRODUCTION) is None


def test_text_of_the_bar(monkeypatch):
    import builtins

    from guake.context_watcher import describe

    monkeypatch.setattr(builtins, "_", lambda text: text, raising=False)
    found = context.Context(aws="dev", kube="local", git="main", ssh="web-1")
    assert describe(found) == "SSH web-1  ·  AWS dev  ·  K8S local  ·  GIT main"
    found = context.Context(kube="eks-prod", production=True)
    assert describe(found) == "PRODUCTION  ·  K8S eks-prod"


def test_the_label_adds_the_short_hash_of_the_last_commit(tmp_path):
    make_repository(tmp_path, "ref: refs/heads/main\n")
    ref = tmp_path / ".git" / "refs" / "heads"
    ref.mkdir(parents=True)
    (ref / "main").write_text("1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d\n")
    assert context.git_label(tmp_path) == "main - 1a2b3c4"


def test_the_hash_can_come_from_packed_refs(tmp_path):
    make_repository(tmp_path, "ref: refs/heads/dev\n")
    (tmp_path / ".git" / "packed-refs").write_text(
        "# pack-refs\n" + "abcdef0123456789abcdef0123456789abcdef01 refs/heads/dev\n"
    )
    assert context.git_label(tmp_path) == "dev - abcdef0"


def test_the_hash_of_a_worktree_is_read_from_the_main_repository(tmp_path):
    main = tmp_path / "main"
    worktree_git = main / ".git" / "worktrees" / "feature"
    worktree_git.mkdir(parents=True)
    (worktree_git / "HEAD").write_text("ref: refs/heads/feature\n")
    (worktree_git / "commondir").write_text("../..\n")
    (main / ".git" / "refs" / "heads").mkdir(parents=True)
    (main / ".git" / "refs" / "heads" / "feature").write_text("f" * 40 + "\n")
    worktree = tmp_path / "feature"
    worktree.mkdir()
    (worktree / ".git").write_text(f"gitdir: {worktree_git}\n")
    assert context.git_label(worktree) == "feature - fffffff"


def test_a_detached_head_and_a_missing_ref_have_no_extra_hash(tmp_path):
    make_repository(tmp_path, "0123456789abcdef0123456789abcdef01234567\n")
    assert context.git_label(tmp_path) == "0123456"
    other = tmp_path / "other"
    other.mkdir()
    make_repository(other, "ref: refs/heads/new\n")
    assert context.git_label(other) == "new"
