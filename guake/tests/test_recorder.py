# -*- coding: utf-8; -*-
# pylint: disable=redefined-outer-name,unused-import
import os

import pytest

from guake import recorder
from guake.output_bridge import OutputBridge
from guake.recorder import ScreenFilter
from guake.recorder import SessionRecorder
from guake.tests.test_output_bridge import terminal  # noqa: F401
from guake.tests.test_output_bridge import text_of
from guake.tests.test_output_bridge import wait_for


@pytest.mark.parametrize("size", [1, 2, 3, 5, 1000])
def test_filter_in_pieces(size):
    data = (
        b"one\x1b[1m\r\n\x1b[?2004h$ vim\r\n\x1b[?1049h\x1b[2Jfull \x1b[?25l screen\x1b[?1049l"
        b"two\x1b[H\x1b[2J\x1b[3Jthree\x1bcfour\x1b[?1;47hmore\x1b[?47lend"
    )
    screen = ScreenFilter()
    kept = b""
    for start in range(0, len(data), size):
        end = start + size
        kept += screen.feed(data[start:end])
    assert kept == (
        b"one\x1b[1m\r\n\x1b[?2004h$ vim\r\ntwo\x1b[H\x1b[2Jthree\x1b[!p\x1b[H\x1b[2Jfourend"
    )


needs_vte = pytest.mark.skipif(not SessionRecorder.is_supported(), reason="VTE is too old")


@pytest.fixture
def record(terminal, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(recorder, "MS_BETWEEN_WRITES", 20)
    path = tmp_path / "session.log"

    def start():
        session = SessionRecorder(terminal, str(path))
        OutputBridge(terminal, session.listen)
        return session, path

    yield start
    SessionRecorder.finish_all()


@needs_vte
def test_record_what_can_be_read(terminal, record):  # noqa: F811
    terminal.feed_child(b"echo not''this\n")
    assert wait_for(lambda: "notthis\n>" in text_of(terminal))
    session, path = record()
    assert path.stat().st_mode & 0o777 == 0o600
    script = (
        "printf '10%%\\r20%%\\r100%%\\n'; printf '\\033[31mred\\033[0m ñ 日本 😀\\n'; "
        "printf '\\033[?1049hhid''den\\033[?1049l'; printf 'wro\\b\\b\\bok \\n'; "
        "printf '\\033[H\\033[2J\\033[3Jcleared\\n'"
    )
    terminal.feed_child(f"{script}\n".encode())
    # It is written while the session goes on
    assert wait_for(lambda: "\ncleared\n" in path.read_text())
    terminal.feed_child(b"seq 1 3000\n")
    assert wait_for(lambda: "\n3000\n" in path.read_text())
    # What is written just before the end is also saved
    terminal.feed_child(b"echo la''st; exit\n")
    assert wait_for(lambda: session.closed)
    text = path.read_text()
    assert text.startswith("> printf")
    assert "\n100%\nred ñ 日本 😀\nok" in text
    assert "\n".join(str(number) for number in range(1, 3001)) in text
    # Some shells also write "exit" when they end
    assert text.removesuffix("exit\n").endswith("> echo la''st; exit\nlast\n")
    assert "notthis" not in text and "hidden" not in text and "\x1b" not in text


@needs_vte
def test_record_when_the_size_changes(terminal, record):  # noqa: F811
    session, path = record()
    terminal.feed_child(b"seq 1 100; echo fir''st\n")
    assert wait_for(lambda: "\nfirst\n" in path.read_text())
    session.size = lambda: (30, 10)
    assert wait_for(lambda: session.screen_size == (30, 10))
    terminal.feed_child(b"seq 101 200; echo sec''ond\n")
    assert wait_for(lambda: "\nsecond\n" in path.read_text())
    session.stop()
    assert wait_for(lambda: session.closed)
    lines = path.read_text().splitlines()
    assert [line for line in lines if line.isdigit()] == [str(n) for n in range(1, 201)]


@needs_vte
def test_old_lines_are_not_kept(terminal, record, monkeypatch):  # noqa: F811
    monkeypatch.setattr(recorder, "MAX_KEPT", 100)
    session, path = record()
    for start in (1, 1001, 2001):
        end = start + 999
        terminal.feed_child(f"seq {start} {end}\n".encode())
        assert wait_for(lambda end=end: f"\n{end}\n" in path.read_text())
    assert session.trimmed_row > 1000
    SessionRecorder.finish_all()
    assert session.closed and not SessionRecorder.active
    lines = path.read_text().splitlines()
    assert [line for line in lines if line.isdigit()] == [str(n) for n in range(1, 3001)]


@needs_vte
def test_file_which_can_not_be_written(terminal, record, monkeypatch):  # noqa: F811
    with pytest.raises(OSError):
        SessionRecorder(terminal, "/")
    session, _path = record()
    errors = []
    session.on_error = errors.append

    def fail(_data):
        raise OSError(28, os.strerror(28))

    session.file = type(
        "Full", (), {"seek": lambda *_: 0, "write": lambda _, d: fail(d), "close": lambda _: None}
    )()
    terminal.feed_child(b"echo text\n")
    assert wait_for(lambda: errors)
    assert session.closed and session not in SessionRecorder.active and len(errors) == 1


@needs_vte
def test_idle_without_output(terminal, record, monkeypatch):  # noqa: F811
    monkeypatch.setattr(recorder, "SECONDS_TO_SHOW", 0.2)
    session, path = record()
    terminal.feed_child(b"echo fir''st\n")
    assert wait_for(lambda: "\nfirst\n" in path.read_text())
    assert wait_for(lambda: not session.scheduled)
    terminal.feed_child(b"echo sec''ond\n")
    assert wait_for(lambda: "\nsecond\n" in path.read_text())


@needs_vte
def test_automatic_recording_in_several_files(terminal, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(recorder, "MS_BETWEEN_WRITES", 20)
    names = [str(tmp_path / f"{number}.log") for number in range(100)]
    pending = iter(names)
    session = SessionRecorder(
        terminal, next(pending), next_file=lambda: next(pending), max_size=2000
    )
    OutputBridge(terminal, session.listen)
    for start in (1, 1001, 2001):
        end = start + 999
        terminal.feed_child(f"seq {start} {end}\n".encode())
        assert wait_for(lambda end=end: f"\n{end}\n" in open(session.filename).read())
    session.stop()
    assert wait_for(lambda: session.closed)
    files = sorted(tmp_path.iterdir(), key=lambda path: int(path.stem))
    assert len(files) > 2 and all(path.stat().st_mode & 0o777 == 0o600 for path in files)
    lines = "".join(path.read_text() for path in files).splitlines()
    assert [line for line in lines if line.isdigit()] == [str(n) for n in range(1, 3001)]


@needs_vte
def test_automatic_recording_without_anything(terminal, tmp_path):  # noqa: F811
    path = tmp_path / "empty.log"
    session = SessionRecorder(terminal, str(path), next_file=lambda: None, max_size=2000)
    OutputBridge(terminal, session.listen)
    assert path.exists()
    SessionRecorder.finish_all()
    assert session.closed and not path.exists()
