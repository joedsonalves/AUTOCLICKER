"""The capture format: what goes to disk comes back the same, and bad files fail clearly."""
import json

import pytest

from app.capture import Button, Capture, CaptureError, Key, Move, Wheel, dumps, loads

SAMPLE = Capture(
    events=[
        Move(0.0125, 640, 360),
        Button(0.25, 640, 360, "left", True),
        Button(0.31, 640, 360, "left", False),
        Wheel(0.5, 650, 370, -240, False),
        Key(0.75, 0x45, 0x12, False, True),
        Key(0.8, 0x45, 0x12, False, False),
        Key(0.9, 0x26, 0x48, True, True),
        Button(1.0, -1500, 20, "x2", True),
    ],
    duration=1.5,
    screen=(-1920, 0, 3840, 1080),
    created="2026-11-03T18:30:12",
)


def file_with(**overrides):
    data = json.loads(dumps(SAMPLE))
    data.update(overrides)
    return json.dumps(data)


def test_a_capture_comes_back_from_disk_exactly_the_same():
    assert loads(dumps(SAMPLE)) == SAMPLE


def test_the_file_has_one_event_per_line():
    text = dumps(SAMPLE)
    event_lines = [line for line in text.splitlines() if line.strip().startswith('["')]
    assert len(event_lines) == len(SAMPLE.events)


def test_an_empty_capture_is_still_a_valid_file():
    empty = Capture(created="2026-11-03T18:30:12")
    assert loads(dumps(empty)) == empty
    assert empty.empty


def test_counts_are_presses_not_releases():
    assert SAMPLE.counts() == {"moves": 1, "clicks": 2, "wheels": 1, "keys": 2}


def test_times_are_kept_to_a_tenth_of_a_millisecond():
    c = Capture(events=[Move(1.234567, 1, 1)], duration=2)
    assert loads(dumps(c)).events[0].t == 1.2346


def test_events_out_of_order_are_sorted_by_time():
    data = json.loads(dumps(SAMPLE))
    data["events"].reverse()
    assert [e.t for e in loads(json.dumps(data)).events] == sorted(e.t for e in SAMPLE.events)


def test_a_duration_shorter_than_the_events_is_stretched_to_the_last_one():
    assert loads(file_with(duration=0.1)).duration == 1.0


@pytest.mark.parametrize("text,message", [
    ("not json", "JSON"),
    ("[]", "não é uma captura"),
    (json.dumps({"app": "other", "kind": "capture", "version": 1, "events": []}), "não é uma captura"),
])
def test_files_that_are_not_captures_say_so(text, message):
    with pytest.raises(CaptureError, match=message):
        loads(text)


def test_a_newer_version_is_refused_by_number():
    with pytest.raises(CaptureError, match="versão"):
        loads(file_with(version=2))


@pytest.mark.parametrize("row,message", [
    (["z", 0, 1, 2], "tipo desconhecido"),
    (["m", 0, 1], "esperava 3"),
    (["m", -1, 1, 2], "negativo"),
    (["m", "0", 1, 2], "não é um número"),
    (["m", 0, 1.5, 2], "x fora do lugar"),
    (["m", 0, 10**7, 2], "x fora do lugar"),
    (["b", 0, 1, 2, "thumb", 1], "botão desconhecido"),
    (["b", 0, 1, 2, "left", 2], "0 ou 1"),
    (["k", 0, 0, 0, 0, 1], "a tecla fora do lugar"),
    (["k", 0, 300, 0, 0, 1], "a tecla fora do lugar"),
    (["k", 0, 0x45, 0x12, 0, 0.5], "0 ou 1"),
    ("m", "não é um evento"),
])
def test_a_broken_event_says_which_one_and_why(row, message):
    with pytest.raises(CaptureError, match=message):
        loads(file_with(events=[["m", 0, 1, 1], row]))


def test_flags_written_by_hand_as_true_and_false_are_accepted():
    capture = loads(file_with(events=[["k", 0, 0x45, 0x12, False, True]]))
    assert capture.events == [Key(0, 0x45, 0x12, False, True)]


def test_a_broken_event_is_numbered_from_one():
    with pytest.raises(CaptureError, match="evento 2"):
        loads(file_with(events=[["m", 0, 1, 1], ["z"]]))


def test_a_missing_or_odd_screen_does_not_break_the_file():
    assert loads(file_with(screen="1920x1080")).screen == (0, 0, 0, 0)
