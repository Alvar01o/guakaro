# -*- coding: utf-8; -*-
import pytest

from guake.highlighter import compile_words
from guake.highlighter import find_words
from guake.highlighter import parse_words

WORDS = {
    "red": parse_words("error, FAIL,, error code , c++"),
    "yellow": parse_words("warning"),
    "green": parse_words(" "),
}


@pytest.mark.parametrize(
    "text,found",
    [
        ("an Error: and a WARNING", [("red", 3, 5), ("yellow", 16, 7)]),
        ("error code 5", [("red", 0, 10)]),
        ("errors, myerror, error_log, fail", []),
        ("[FAIL] (error) c++", [("red", 1, 4), ("red", 8, 5), ("red", 15, 3)]),
        # The characters of two columns, and the accents that do not take any
        ("日本 error", [("red", 5, 5)]),
        ("e\u0301 error", [("red", 2, 5)]),
        ("😀 error", [("red", 3, 5)]),
        ("", []),
    ],
)
def test_find_words(text, found):
    assert find_words(compile_words(WORDS), text) == found


def test_without_words():
    assert compile_words({"red": [], "yellow": []}) is None
