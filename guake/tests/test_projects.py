# pylint: disable=redefined-outer-name
import pytest

from guake import projects


@pytest.fixture
def write(tmp_path):
    def write_project(content):
        (tmp_path / projects.FILE_NAME).write_text(content, encoding="utf-8")
        return tmp_path

    return write_project


def test_load(write, tmp_path):
    (tmp_path / "web").mkdir()
    project = projects.load(
        write(
            """
tabs:
  - name: server
    color: green
    directory: web
    command: npm run dev
  - layout: rows
    panes:
      - git status
      -
      - command: npm test
        directory: web
  - htop
"""
        )
    )
    root = str(tmp_path.resolve())
    server, git, htop = project.tabs
    assert (server.name, server.color) == ("server", "green")
    assert server.panes == [projects.Pane(f"{root}/web", "npm run dev")]
    assert git.name == "git status"
    assert git.panes == [
        projects.Pane(root, "git status"),
        projects.Pane(root),
        projects.Pane(f"{root}/web", "npm test"),
    ]
    assert htop.name == "htop"
    assert [command for *_, command in project.commands()] == [
        "npm run dev",
        "git status",
        "npm test",
        "htop",
    ]


@pytest.mark.parametrize(
    "content,message",
    [
        ("", "must have options"),
        ("tabs: []", "at least one tab"),
        ("tabs: [{comand: ls}]", "unknown options: comand"),
        ("tabs: [{directory: missing}]", "does not exist"),
        ("tabs: [{layout: grid}]", "must be one of"),
        ("tabs: [{panes: []}]", "list of up to"),
        ("tabs: [{command: ls, panes: [ls]}]", "either"),
        ("tabs: [{command: [ls]}]", "must be a text"),
        # The user would not see everything that is going to run
        ('tabs: ["ls\\nrm file"]', "control characters"),
        ('tabs: ["ls \\u202e hidden"]', "control characters"),
        ("tabs: [", "expected"),
        ("tabs: !!python/object/apply:os.system [ls]", "could not determine"),
    ],
)
def test_invalid_project(write, content, message):
    with pytest.raises(projects.ProjectError, match=message):
        projects.load(write(content))


def test_missing_project(tmp_path):
    assert not projects.find(tmp_path)
    with pytest.raises(projects.ProjectError):
        projects.load(tmp_path)


def test_layout_has_panes_of_the_same_size(write):
    project = projects.load(write("tabs: [{panes: [a, b, c]}]"))
    panes = projects.layout_panes(project.tabs[0], run_commands=True)
    assert [pane["type"] for pane in panes] == ["dual_v", "term", "dual_v", "term", "term"]
    assert [pane["position"] for pane in panes if "position" in pane] == [1 / 3, 1 / 2]
    assert [pane["command"] for pane in panes if "command" in pane] == ["a", "b", "c"]
    panes = projects.layout_panes(project.tabs[0], run_commands=False)
    assert not any(pane.get("command") for pane in panes)


def test_trust_is_lost_when_the_file_changes(write, tmp_path):
    store = projects.TrustStore(tmp_path / "config")
    project = projects.load(write("tabs: [ls]"))
    assert not store.is_trusted(project)
    store.trust(project)
    assert store.is_trusted(projects.load(tmp_path))
    assert not store.is_trusted(projects.load(write("tabs: [ls -l]")))


def test_broken_trust_file(write, tmp_path):
    store = projects.TrustStore(tmp_path)
    store.path.write_text("[")
    assert not store.is_trusted(projects.load(write("tabs: [ls]")))
