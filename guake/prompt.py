"""Prompt of the bash terminals of Guakaro."""

import shlex

# Sets the title of the tab (user@host: directory), so it does not depend on ~/.bashrc.
TITLE = r"\[\e]0;\u@\h: \w\a\]"
ITALIC = r"\[\e[3m\e[%sm\]"  # italics, then the color (SGR code: 92 = bright green)
RESET = r"\[\e[0m\]"


def literal(text):
    """Escapes the characters that bash would expand inside PS1."""
    for char in ("\\", "$", "`"):
        text = text.replace(char, "\\" + char)
    return text


def sgr(color):
    """Only digits and semicolons are allowed, anything else falls back to bright green."""
    return color if color and all(c in "0123456789;" for c in color) else "92"


def with_prompt(envv, prompt, color="92"):
    """Adds a PROMPT_COMMAND that sets the prompt of bash, only for this terminal.

    It runs after ~/.bashrc, so it wins over its PS1 without editing it. The prompt is
    shown in italics and the title of the tab keeps showing user, host and directory.
    """
    if not prompt:
        return envv
    command = "PS1=" + shlex.quote(TITLE + ITALIC % sgr(color) + literal(prompt) + RESET)
    previous = [e.split("=", 1)[1] for e in envv if e.startswith("PROMPT_COMMAND=")]
    if previous and previous[0]:
        command = previous[0] + "; " + command
    return [e for e in envv if not e.startswith("PROMPT_COMMAND=")] + [f"PROMPT_COMMAND={command}"]
