"""The player, against a fake output. The timing tests run on a fake clock, so they are exact."""
import threading
import time

import pytest

from app.capture import Button, Capture, Key, Move, Wheel
from app.player import MIN_PASS, Player
from app.timing import OVERSHOOT


class FakeClock:
    """A clock that only moves when the player sleeps, instantly.

    Each sleep comes back OVERSHOOT late, the way time.sleep does on this
    machine, so the waits land where they would for real.
    """

    def __init__(self):
        self.now = 0.0
        self.lock = threading.Lock()

    def __call__(self):
        with self.lock:
            return self.now

    def sleep(self, seconds):
        with self.lock:
            self.now += seconds + OVERSHOOT


class FakeOut:
    def __init__(self, clock=time.perf_counter):
        self.clock = clock
        self.calls = []

    def _log(self, *call):
        self.calls.append((round(self.clock(), 6),) + call)

    def virtual_screen(self):
        return (0, 0, 1920, 1080)

    def move_to(self, x, y, screen=None):
        self._log("move", x, y)

    def mouse_button(self, button, down):
        self._log("button", button, down)

    def wheel(self, delta, horizontal=False):
        self._log("wheel", delta, horizontal)

    def send_key(self, vk, down, scan=None, extended=None):
        self._log("key", vk, down)

    def without_time(self):
        return [c[1:] for c in self.calls]


CAP = Capture(events=[
    Move(0.1, 10, 20),
    Button(0.2, 10, 20, "left", True),
    Button(0.25, 12, 22, "left", False),
    Wheel(0.3, 12, 22, -120, False),
    Key(0.5, 0x45, 0x12, False, True),
    Key(0.6, 0x45, 0x12, False, False),
], duration=1.0)


def play_fake(capture=CAP, **kw):
    clock = FakeClock()
    out = FakeOut(clock)
    player = Player(out=out, clock=clock, sleep=clock.sleep)
    player.play(capture, **kw)
    player._last.thread.join(5)
    return player, out


def test_every_event_goes_out_in_order_and_on_time():
    player, out = play_fake()
    assert out.calls == [
        (0.1, "move", 10, 20),
        (0.2, "move", 10, 20), (0.2, "button", "left", True),
        (0.25, "move", 12, 22), (0.25, "button", "left", False),
        (0.3, "move", 12, 22), (0.3, "wheel", -120, False),
        (0.5, "key", 0x45, True),
        (0.6, "key", 0x45, False),
    ]
    assert player.stop_reason == "done"
    assert not player.playing


def test_double_speed_halves_every_time():
    _, out = play_fake(speed=2.0)
    assert [c[0] for c in out.calls] == [0.05, 0.1, 0.1, 0.125, 0.125, 0.15, 0.15, 0.25, 0.3]


def test_a_repetition_starts_after_the_whole_capture_including_the_pause_at_its_end():
    player, out = play_fake(repeats=3)
    moves = [c[0] for c in out.calls if c[1] == "move" and c[2:] == (10, 20)]
    assert moves[0::2] == [0.1, 1.1, 2.1]
    assert player.progress == (3, 6, 6)


def test_a_capture_without_moves_still_clicks_where_it_was_recorded():
    _, out = play_fake(Capture(events=[Button(0, 700, 300, "right", True),
                                       Button(0.01, 700, 300, "right", False)], duration=0.1))
    assert out.without_time() == [("move", 700, 300), ("button", "right", True),
                                  ("move", 700, 300), ("button", "right", False)]


def test_whatever_a_capture_leaves_held_at_its_end_is_released():
    cap = Capture(events=[Key(0, 0xA0, 0x2A, False, True), Button(0, 5, 5, "left", True)], duration=0.1)
    _, out = play_fake(cap)
    assert out.without_time()[-2:] == [("key", 0xA0, False), ("button", "left", False)]


def test_stopping_mid_hold_releases_the_key_right_away():
    out = FakeOut()
    player = Player(out=out)
    player.play(Capture(events=[Key(0, 0x57, 0x11, False, True), Key(5, 0x57, 0x11, False, False)],
                        duration=5))
    time.sleep(0.05)
    t0 = time.perf_counter()
    player.stop(wait=1)
    assert out.without_time() == [("key", 0x57, True), ("key", 0x57, False)]
    assert time.perf_counter() - t0 < 0.25  # a 5 s hold, let go within one slice plus a busy moment
    assert player.stop_reason == ""


def test_a_loop_keeps_playing_until_stopped():
    out = FakeOut()
    player = Player(out=out)
    player.play(Capture(events=[Move(0, 1, 1)], duration=0.02), loop=True)
    time.sleep(0.3)
    player.stop(wait=1)
    assert len(out.calls) >= 4
    assert player.progress[0] >= 4


def test_a_capture_with_no_duration_cannot_flood_the_input_in_a_loop():
    clock = FakeClock()
    out = FakeOut(clock)
    player = Player(out=out, clock=clock, sleep=clock.sleep)
    player.play(Capture(events=[Move(0, 1, 1)], duration=0), loop=True)
    while clock() < 1.0:
        time.sleep(0.001)
    player.stop(wait=1)
    # The fake clock runs ahead while the player sleeps, so check the rate, not a total.
    # +2: the pass that had just begun when it stopped, and the float sum of the clock
    # (929 passes against 46.3999999/0.05 + 1 failed once with a margin of 1).
    passes, elapsed = len(out.calls), clock()
    assert passes <= elapsed / MIN_PASS + 2


def test_an_empty_capture_just_finishes():
    player, out = play_fake(Capture(duration=0.0))
    assert out.calls == []
    assert player.stop_reason == "done"


def test_playing_again_replaces_the_last_playback():
    # The two runs' own threads, not every "player" thread in the process: another
    # test's playback still winding down made a count of all of them fail once.
    out = FakeOut()
    player = Player(out=out)
    player.play(Capture(events=[Key(0, 0x57, 0x11, False, True)], duration=5))
    time.sleep(0.05)
    first = player._last.thread
    player.play(Capture(events=[Move(0, 3, 3)], duration=0.05))
    second = player._last.thread
    second.join(2)
    first.join(2)
    assert out.without_time() == [("key", 0x57, True), ("key", 0x57, False), ("move", 3, 3)]
    assert not first.is_alive() and not second.is_alive()


def test_progress_before_anything_is_played():
    assert Player(out=FakeOut()).progress == (0, 0, 0)
