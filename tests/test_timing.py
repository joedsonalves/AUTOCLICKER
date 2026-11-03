"""How every engine waits: towards an absolute deadline, in slices, stoppable."""
import threading

import pytest

from app.timing import OVERSHOOT, SLICE, wait_until


class LateClock:
    """Each sleep comes back `late` seconds after it was asked to."""

    def __init__(self, late=OVERSHOOT):
        self.now = 0.0
        self.late = late
        self.sleeps = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds + self.late


@pytest.mark.parametrize("deadline", [0.0015, 0.01, 0.1, 1.0])
def test_a_wait_lands_on_its_deadline_when_sleep_overshoots_as_measured(deadline):
    clock = LateClock()
    assert wait_until(deadline, threading.Event(), clock, clock.sleep)
    assert abs(clock.now - deadline) <= OVERSHOOT + 1e-9


def test_no_sleep_is_longer_than_a_slice_so_a_stop_is_seen_in_time():
    clock = LateClock()
    wait_until(1.0, threading.Event(), clock, clock.sleep)
    assert max(clock.sleeps) <= SLICE


def test_less_than_the_overshoot_left_returns_without_sleeping():
    clock = LateClock()
    assert wait_until(OVERSHOOT / 2, threading.Event(), clock, clock.sleep)
    assert clock.sleeps == []


def test_a_stopped_wait_says_so_and_does_not_sleep():
    clock = LateClock()
    stop = threading.Event()
    stop.set()
    assert not wait_until(1.0, stop, clock, clock.sleep)
    assert clock.sleeps == []


def test_a_deadline_in_the_past_returns_at_once():
    clock = LateClock()
    clock.now = 5.0
    assert wait_until(1.0, threading.Event(), clock, clock.sleep)
    assert clock.sleeps == []
