"""The recorder, fed with raw hook events, a fake clock and a fake idea of where my window is."""
import pytest

from app import winput
from app.capture import Button, Key, Move, Wheel
from app.hooks import KeyboardHook, MouseHook, VK_F9, WM_KEYDOWN, WM_KEYUP
from app.recorder import (MOVE_SPACING, Recorder, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_MOUSEHWHEEL,
                          WM_MOUSEMOVE, WM_MOUSEWHEEL, WM_RBUTTONDOWN, WM_RBUTTONUP,
                          WM_XBUTTONDOWN, WM_XBUTTONUP)

MY_WINDOW = (0, 0, 500, 800)  # x0, y0, x1, y1 of "my" window in these tests


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def at(self, t):
        self.now = t


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def front():
    return {"mine": False}


@pytest.fixture
def rec(clock, front):
    def mine_at(x, y):
        return MY_WINDOW[0] <= x < MY_WINDOW[2] and MY_WINDOW[1] <= y < MY_WINDOW[3]

    r = Recorder(mine_at=mine_at, mine_in_front=lambda: front["mine"], clock=clock,
                 screen=lambda: (0, 0, 1920, 1080))
    r.start()
    return r


def wheel_data(delta):
    return (delta & 0xFFFF) << 16


def test_keys_are_recorded_with_their_time_from_the_start(rec, clock):
    clock.at(0.25)
    rec.on_key(0x45, 0x12, False, True)
    clock.at(0.3)
    rec.on_key(0x45, 0x12, False, False)
    clock.at(1.0)
    cap = rec.stop()
    assert cap.events == [Key(0.25, 0x45, 0x12, False, True), Key(0.3, 0x45, 0x12, False, False)]
    assert cap.duration == pytest.approx(1.0)
    assert cap.screen == (0, 0, 1920, 1080)
    assert cap.created


def test_moves_are_kept_one_every_5_ms_and_the_last_one_always(rec, clock):
    for ms in range(0, 23):
        clock.at(ms / 1000)
        rec.on_mouse(WM_MOUSEMOVE, 1000 + ms, 500, 0)
    cap = rec.stop()
    assert [e.x for e in cap.events] == [1000, 1005, 1010, 1015, 1020, 1022]
    assert all(b.t - a.t >= MOVE_SPACING - 1e-9 for a, b in zip(cap.events, cap.events[1:-1]))


def test_without_moves_the_clicks_still_carry_their_position(clock, front):
    r = Recorder(record_moves=False, mine_at=lambda x, y: False, mine_in_front=lambda: False,
                 clock=clock, screen=lambda: (0, 0, 1, 1))
    r.start()
    r.on_mouse(WM_MOUSEMOVE, 900, 600, 0)
    clock.at(0.1)
    r.on_mouse(WM_LBUTTONDOWN, 900, 600, 0)
    r.on_mouse(WM_LBUTTONUP, 900, 600, 0)
    assert r.stop().events == [Button(0.1, 900, 600, "left", True), Button(0.1, 900, 600, "left", False)]


def test_every_button_and_both_wheels_are_recorded(rec):
    for msg in (WM_RBUTTONDOWN, WM_RBUTTONUP):
        rec.on_mouse(msg, 1000, 500, 0)
    rec.on_mouse(WM_XBUTTONDOWN, 1000, 500, 1 << 16)
    rec.on_mouse(WM_XBUTTONUP, 1000, 500, 1 << 16)
    rec.on_mouse(WM_XBUTTONDOWN, 1000, 500, 2 << 16)
    rec.on_mouse(WM_XBUTTONUP, 1000, 500, 2 << 16)
    rec.on_mouse(WM_MOUSEWHEEL, 1000, 500, wheel_data(-120))
    rec.on_mouse(WM_MOUSEHWHEEL, 1000, 500, wheel_data(240))
    events = rec.stop().events
    assert [(e.button, e.down) for e in events if isinstance(e, Button)] == [
        ("right", True), ("right", False), ("x1", True), ("x1", False), ("x2", True), ("x2", False)]
    assert [(e.delta, e.horizontal) for e in events if isinstance(e, Wheel)] == [(-120, False), (240, True)]


def test_a_click_on_my_own_window_is_left_out_with_its_release(rec):
    rec.on_mouse(WM_LBUTTONDOWN, 100, 100, 0)   # my Stop button
    rec.on_mouse(WM_LBUTTONUP, 1000, 100, 0)    # released after dragging out
    assert rec.stop().events == []


def test_a_release_over_my_window_is_kept_when_its_press_was_recorded(rec):
    rec.on_mouse(WM_LBUTTONDOWN, 1000, 100, 0)  # pressed in the game
    rec.on_mouse(WM_LBUTTONUP, 100, 100, 0)     # released over my window
    assert [e.down for e in rec.stop().events] == [True, False]


def test_a_release_whose_press_came_before_the_recording_is_dropped(rec):
    rec.on_mouse(WM_LBUTTONUP, 1000, 100, 0)
    rec.on_key(0x45, 0x12, False, False)
    assert rec.stop().events == []


def test_moves_and_wheel_over_my_window_are_left_out(rec):
    rec.on_mouse(WM_MOUSEMOVE, 100, 100, 0)
    rec.on_mouse(WM_MOUSEWHEEL, 100, 100, wheel_data(120))
    assert rec.stop().events == []


def test_keys_typed_into_my_window_are_left_out_repeats_and_all(rec, front):
    front["mine"] = True
    rec.on_key(0x45, 0x12, False, True)
    rec.on_key(0x45, 0x12, False, True)
    front["mine"] = False
    rec.on_key(0x45, 0x12, False, True)  # still the same held key
    rec.on_key(0x45, 0x12, False, False)
    assert rec.stop().events == []


def test_a_key_pressed_in_the_game_is_released_even_if_my_window_comes_to_front(rec, front):
    rec.on_key(0x57, 0x11, False, True)
    front["mine"] = True
    rec.on_key(0x57, 0x11, False, False)
    assert [e.down for e in rec.stop().events] == [True, False]


def test_held_key_repeats_are_recorded_but_counted_once(rec):
    for _ in range(3):
        rec.on_key(0x57, 0x11, False, True)
    rec.on_key(0x57, 0x11, False, False)
    assert len(rec.stop().events) == 4
    assert rec.counts["keys"] == 1


def test_nothing_is_recorded_after_stop(rec):
    rec.stop()
    rec.on_key(0x45, 0x12, False, True)
    rec.on_mouse(WM_LBUTTONDOWN, 1000, 100, 0)
    assert rec.stop().events == []


def test_counts_follow_the_recording_live(rec):
    rec.on_mouse(WM_LBUTTONDOWN, 1000, 100, 0)
    rec.on_mouse(WM_LBUTTONUP, 1000, 100, 0)
    rec.on_key(0x45, 0x12, False, True)
    assert rec.counts == {"moves": 0, "clicks": 1, "wheels": 0, "keys": 1}


def test_starting_again_forgets_the_last_recording(rec, clock):
    rec.on_key(0x45, 0x12, False, True)
    rec.stop()
    rec.start()
    assert rec.stop().events == []


# --- the hooks feed it -----------------------------------------------------

def test_the_keyboard_hook_taps_keys_but_never_hotkeys_nor_mine():
    tapped = []
    hook = KeyboardHook(lambda _: None, {VK_F9: "record"})
    hook.tap = lambda *a: tapped.append(a)
    hook.handle(WM_KEYDOWN, 0x45, 0x12, 0, 0)
    hook.handle(WM_KEYUP, 0x45, 0x12, 0, 0)
    hook.handle(WM_KEYDOWN, VK_F9, 0x43, 0, 0)
    hook.handle(WM_KEYDOWN, 0x46, 0x21, 0, winput.INJECTED_TAG)
    hook.handle(WM_KEYDOWN, 0x26, 0x48, 0x01, 0)
    assert tapped == [(0x45, 0x12, False, True), (0x45, 0x12, False, False), (0x26, 0x48, True, True)]


class _Point:
    def __init__(self, x, y):
        self.x, self.y = x, y


class _MouseData:
    def __init__(self, x, y, data=0, extra=None):
        self.pt = _Point(x, y)
        self.mouseData = data
        self.dwExtraInfo = extra


def test_the_mouse_hook_passes_everything_but_my_own_injected_events():
    seen = []
    hook = MouseHook(lambda *a: seen.append(a) or False)
    assert hook._filter(WM_LBUTTONDOWN, _MouseData(10, 20)) is False
    assert hook._filter(WM_LBUTTONDOWN, _MouseData(10, 20, extra=winput.INJECTED_TAG)) is False
    assert seen == [(WM_LBUTTONDOWN, 10, 20, 0)]


def test_a_failing_sink_does_not_kill_the_mouse_hook():
    def boom(*a):
        raise RuntimeError

    assert MouseHook(boom)._filter(WM_MOUSEMOVE, _MouseData(1, 2)) is False
