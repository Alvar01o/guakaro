import os
import subprocess
import tempfile

import pytest

from guake.prompt import literal
from guake.prompt import with_prompt


def _expands_prompts():
    """Bash 4.4 or later has ${PS1@P}; the Mac has the 3.2"""
    try:
        version = subprocess.run(
            ["bash", "-c", "echo ${BASH_VERSINFO[0]} ${BASH_VERSINFO[1]}"],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.split()
        return (int(version[0]), int(version[1])) >= (4, 4)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return False


def test_empty_prompt_changes_nothing():
    assert with_prompt(["A=1"], "") == ["A=1"]


def test_keeps_a_previous_prompt_command():
    env = with_prompt(["PROMPT_COMMAND=history -a"], "#>: ")
    assert env[0].startswith("PROMPT_COMMAND=history -a; PS1=")


def test_the_text_is_not_expanded_by_bash():
    assert literal("$x\\`") == "\\$x\\\\\\`"


def _run_bash(prompt, home, script):
    env = dict(e.split("=", 1) for e in with_prompt(["HOME=" + home, "PATH=/usr/bin:/bin"], prompt))
    out = subprocess.run(
        ["bash", "-i", "-c", script], env=env, capture_output=True, text=True, timeout=10
    ).stdout
    return out.replace("\x01", "").replace("\x02", "")


def _home_with_its_own_prompt(home):
    with open(os.path.join(home, ".bashrc"), "w") as f:
        f.write("PS1='\\u@\\h:\\w\\$ '\n")


def test_bash_sets_the_prompt_after_bashrc_did():
    """The raw PS1 works in any bash, also in the 3.2 of the Mac"""
    with tempfile.TemporaryDirectory() as home:
        _home_with_its_own_prompt(home)
        out = _run_bash("#>: ", home, 'eval "$PROMPT_COMMAND"; printf "%s" "$PS1"')
        assert out.endswith(r"\[\e[3m\e[92m\]#>: \[\e[0m\]")
        assert out.count(r"\u@\h: \w") == 1


@pytest.mark.skipif(not _expands_prompts(), reason="needs bash 4.4 for ${PS1@P}")
def test_bash_expands_it_in_italics_and_with_the_title():
    with tempfile.TemporaryDirectory() as home:
        _home_with_its_own_prompt(home)
        out = _run_bash("#>: ", home, 'eval "$PROMPT_COMMAND"; printf "%s" "${PS1@P}"')
        assert out.endswith("\x1b[3m\x1b[92m#>: \x1b[0m")
        assert "\x1b]0;" in out and "@" in out


def test_the_color_is_only_digits():
    from guake.prompt import sgr

    assert sgr("36") == "36" and sgr("1;34") == "1;34"
    assert sgr("") == "92" and sgr("32m$(x)") == "92"
