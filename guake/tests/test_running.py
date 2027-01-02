from guake import running


def follow(*steps):
    """steps: (second, pid or None). Returns the status of each step."""
    tracker = running.Tracker()
    return [tracker.update(pid, lambda: "terraform plan", second) for second, pid in steps]


def test_a_short_command_is_not_shown():
    assert follow((0, 10), (1, 10), (2, None), (3, None)) == [None] * 4


def test_a_long_command_is_shown_with_its_time():
    found = follow((0, 10), (5, 10))[1]
    assert (found.text, found.seconds, found.finished) == ("terraform plan", 5, False)


def test_it_says_when_it_finished_and_then_goes_away():
    result = follow((0, 10), (5, 10), (6, None), (14, None), (17, None))
    assert result[2].finished and result[2].seconds == 6
    assert result[3].finished and result[3].seconds == 6
    assert result[4] is None


def test_a_new_process_starts_a_new_command():
    result = follow((0, 10), (5, 10), (6, 11), (10, 11))
    assert result[2] is None
    assert result[3].seconds == 4 and not result[3].finished


def test_the_text_is_read_only_when_the_command_starts():
    calls = []
    tracker = running.Tracker()
    for second in range(4):
        tracker.update(10, lambda: calls.append(1) or "x", second)
    assert len(calls) == 1


def test_format_duration():
    assert running.format_duration(7) == "00:07"
    assert running.format_duration(192) == "03:12"
    assert running.format_duration(3723) == "1:02:03"


def test_scrolled_up_only_when_the_last_line_is_not_shown():
    assert not running.is_scrolled_up(90, 10, 100)
    assert not running.is_scrolled_up(89.5, 10, 100)
    assert running.is_scrolled_up(50, 10, 100)
