# -*- coding: utf-8 -*-
# pylint: disable=redefined-outer-name

import pytest

from guake import guake_version
from guake.about import AboutDialog
from guake.macos import IS_MACOS


@pytest.fixture
def dialog(mocker, monkeypatch):
    mocker.patch("guake.simplegladeapp.Gtk.Widget.show_all")
    monkeypatch.setenv("LANGUAGE", "en_US.UTF-8")
    yield AboutDialog()


def test_version_test(dialog):
    assert dialog.get_widget("aboutdialog").get_version() == guake_version()


def test_title(dialog):
    assert dialog.get_widget("aboutdialog").get_title() == "About Guakaro"


def test_comments_name_the_system(dialog):
    assert ("macOS" if IS_MACOS else "Linux") in dialog.get_widget("aboutdialog").get_comments()
