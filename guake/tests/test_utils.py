# -*- coding: utf-8 -*-
# pylint: disable=redefined-outer-name
import os

import pytest

from guake.globals import CUSTOM_ENGINE
from guake.utils import FileManager
from guake.utils import get_process_name
from guake.utils import web_search_url


def test_file_manager(fs):
    fs.create_file("/foo/bar", contents="test")
    fm = FileManager()
    assert fm.read("/foo/bar") == "test"


def test_file_manager_hit(fs):
    f = fs.create_file("/foo/bar", contents="test")

    fm = FileManager(delta=9999)
    assert fm.read("/foo/bar") == "test"
    f.set_contents("changed")
    assert fm.read("/foo/bar") == "test"


def test_file_manager_miss(fs):
    f = fs.create_file("/foo/bar", contents="test")

    fm = FileManager(delta=0.0)
    assert fm.read("/foo/bar") == "test"
    f.set_contents("changed")
    assert fm.read("/foo/bar") == "changed"


def test_file_manager_clear(fs):
    f = fs.create_file("/foo/bar", contents="test")

    fm = FileManager(delta=9999)
    assert fm.read("/foo/bar") == "test"
    f.set_contents("changed")
    assert fm.read("/foo/bar") == "test"
    fm.clear()
    assert fm.read("/foo/bar") == "changed"


def test_process_name():
    assert get_process_name(os.getpid())


@pytest.mark.parametrize(
    "engine,custom,url",
    [
        (0, "", "https://www.google.com/search?safe=off&q=a%2Fb+%26+c"),
        (1, "", "https://duckduckgo.com/?q=a%2Fb+%26+c"),
        # Neeva, which does not exist, and a custom one which has not been written
        (4, "", "https://www.google.com/search?safe=off&q=a%2Fb+%26+c"),
        (CUSTOM_ENGINE, " ", "https://www.google.com/search?safe=off&q=a%2Fb+%26+c"),
        (CUSTOM_ENGINE, "github.com/search?q=", "https://github.com/search?q=a%2Fb+%26+c"),
        (CUSTOM_ENGINE, "https://github.com/search?q=", "https://github.com/search?q=a%2Fb+%26+c"),
    ],
)
def test_web_search_url(engine, custom, url):
    assert web_search_url("a/b & c", engine, custom) == url
