# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name
import os
import time

from unittest import mock

import pytest

from guake import recordings
from guake.gsettings import GSettingHandler


@pytest.fixture
def folder(tmp_path, monkeypatch):
    path = tmp_path / "recordings"
    monkeypatch.setattr(recordings, "folder", lambda: path)
    monkeypatch.setattr(recordings.SessionRecorder, "active", set())
    return path


def create(folder, name, days=0, size=10):
    path = folder / name
    path.write_bytes(b"x" * size)
    modified = time.time() - days * 24 * 60 * 60
    os.utime(path, (modified, modified))
    return path


def names(folder):
    return {path.name for path in folder.iterdir()}


def test_new_files_are_different_and_private(folder):
    created = []
    for _ in range(3):
        created.append(recordings.new_file())
        with open(created[-1], "w", encoding="utf-8"):
            pass
    assert len(set(created)) == 3
    assert all(recordings.NAME.fullmatch(name) for name in names(folder))
    assert folder.stat().st_mode & 0o777 == 0o700


def test_clean_without_folder(folder):
    recordings.clean()
    assert not folder.exists()


def test_only_the_old_recordings_are_deleted(folder, tmp_path):
    recordings.create_folder()
    create(folder, "2026-01-01 10.00.00.log", days=8)
    create(folder, "2026-01-01 10.00.00 2.log", days=8)
    create(folder, "2026-01-06 10.00.00.log", days=6)
    in_use = create(folder, "2026-01-01 11.00.00.log", days=8)
    recordings.SessionRecorder.active.add(mock.Mock(filename=str(in_use)))
    # What the user keeps there
    create(folder, "deploy that failed.log", days=300)
    create(folder, "2026-01-01 10.00.00 copy.log", days=300)
    outside = create(tmp_path, "outside.log", days=300)
    (folder / "2026-01-02 10.00.00.log").symlink_to(outside)
    recordings.clean()
    assert names(folder) == {
        "2026-01-06 10.00.00.log",
        "2026-01-01 11.00.00.log",
        "deploy that failed.log",
        "2026-01-01 10.00.00 copy.log",
        "2026-01-02 10.00.00.log",
    }
    assert outside.exists()


def test_the_oldest_ones_are_deleted_when_they_take_too_much(folder, monkeypatch):
    monkeypatch.setattr(recordings, "MAX_TOTAL_SIZE", 250)
    recordings.create_folder()
    for day in range(1, 5):
        create(folder, f"2026-01-0{day} 10.00.00.log", days=5 - day, size=100)
    recordings.clean()
    assert names(folder) == {"2026-01-03 10.00.00.log", "2026-01-04 10.00.00.log"}


@pytest.mark.parametrize("on", [True, False])
def test_setting_changes_the_open_terminals(on):
    def terminal(recorder):
        result = mock.Mock(recorder=recorder)
        result.is_recording.return_value = recorder is not None
        return result

    idle = terminal(None)
    automatic = terminal(mock.Mock())
    chosen = terminal(mock.Mock(next_file=None))
    handler = GSettingHandler.__new__(GSettingHandler)
    handler.guake = mock.Mock()
    handler.guake.notebook_manager.iter_terminals.return_value = [idle, automatic, chosen]
    settings = mock.Mock()
    settings.get_boolean.return_value = on
    handler.record_terminals_toggled(settings, "record-terminals", None)
    assert idle.start_automatic_recording.called is on
    assert automatic.stop_recording.called is not on
    assert not chosen.stop_recording.called and not idle.stop_recording.called
