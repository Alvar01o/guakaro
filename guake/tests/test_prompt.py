import os
import subprocess
import tempfile

from guake.prompt import literal
from guake.prompt import with_prompt


def test_empty_prompt_changes_nothing():
    assert with_prompt(["A=1"], "") == ["A=1"]


def test_keeps_a_previous_prompt_command():
    env = with_prompt(["PROMPT_COMMAND=history -a"], "#>: ")
    assert env[0].startswith("PROMPT_COMMAND=history -a; PS1=")


def test_the_text_is_not_expanded_by_bash():
    assert literal("$x\\`") == "\\$x\\\\\\`"


def _prompt_and_title(prompt, home):
    env = dict(e.split("=", 1) for e in with_prompt(["HOME=" + home, "PATH=/usr/bin:/bin"], prompt))
    script = 'eval "$PROMPT_COMMAND"; printf "%s" "${PS1@P}"'
    out = subprocess.run(
        ["bash", "-i", "-c", script], env=env, capture_output=True, text=True, timeout=10
    ).stdout
    return out.replace("\x01", "").replace("\x02", "")


def test_bash_uses_the_prompt_in_italics_and_sets_the_title():
    with tempfile.TemporaryDirectory() as home:
        with open(os.path.join(home, ".bashrc"), "w") as f:
            f.write("PS1='\\u@\\h:\\w\\$ '\n")
        out = _prompt_and_title("#>: ", home)
        assert out.endswith("\x1b[3m\x1b[92m#>: \x1b[0m")
        assert "\x1b]0;" in out and "@" in out


def test_the_color_is_only_digits():
    from guake.prompt import sgr

    assert sgr("36") == "36" and sgr("1;34") == "1;34"
    assert sgr("") == "92" and sgr("32m$(x)") == "92"
