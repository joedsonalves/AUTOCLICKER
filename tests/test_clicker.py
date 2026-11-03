"""The clicker engine, driven against a fake output: nothing here clicks for real."""
import threading
import time

import pytest

from app.clicker import Clicker, ClickerConfig, Target


class FakeOut:
    """Records what a run would have sent."""

    def __init__(self, windows=(123,)):
        self.calls = []
        self.windows = set(windows)
        self.lock = threading.Lock()

    def click(self, button="left", count=1):
        with self.lock:
            self.calls.append(("click", button, count))
        return count

    def post_click(self, hwnd, x, y, button="left"):
        with self.lock:
            self.calls.append(("post", hwnd, x, y, button))
        return True

    def is_window(self, hwnd):
        return hwnd in self.windows

    def count(self, kind):
        with self.lock:
            return sum(1 for c in self.calls if c[0] == kind)


def run_for(clicker, seconds):
    clicker.start()
    time.sleep(seconds)
    clicker.stop()


def clicker_threads():
    return sum(1 for t in threading.enumerate() if t.name == "clicker" and t.is_alive())


@pytest.fixture
def out():
    return FakeOut()


def test_it_clicks_at_the_cursor_with_the_chosen_button(out):
    c = Clicker(ClickerConfig(interval=0.01, button="right"), out=out)
    run_for(c, 0.1)
    assert out.count("click") >= 3
    assert all(call == ("click", "right", 1) for call in out.calls)
    assert c.clicks == out.count("click")


def test_turbo_sends_every_click_of_a_cycle_in_one_call(out):
    c = Clicker(ClickerConfig(interval=0.01, clicks_per_cycle=3), out=out)
    run_for(c, 0.08)
    assert out.calls and all(call == ("click", "left", 3) for call in out.calls)
    assert c.clicks == 3 * len(out.calls)


def test_nothing_is_clicked_after_stop(out):
    c = Clicker(ClickerConfig(interval=0.005), out=out)
    run_for(c, 0.05)
    time.sleep(0.03)
    n = len(out.calls)
    time.sleep(0.1)
    assert len(out.calls) == n
    assert not c.running


def test_a_quick_stop_and_start_leaves_one_loop_clicking(out):
    # v1.5 left two loops alive here: the first one was still asleep.
    c = Clicker(ClickerConfig(interval=0.3), out=out)
    c.start()
    time.sleep(0.05)
    c.stop()
    time.sleep(0.05)
    c.start()
    time.sleep(0.4)  # the first run's sleep is over by now
    assert clicker_threads() == 1
    c.stop()


def test_a_new_run_counts_from_zero(out):
    cfg = ClickerConfig(interval=0.01)
    c = Clicker(cfg, out=out)
    run_for(c, 0.05)
    assert c.clicks > 1
    cfg.interval = 1.0  # the new run clicks once, then sleeps
    c.start()
    time.sleep(0.05)
    assert c.clicks == 1
    c.stop()


def test_a_background_target_gets_posted_clicks_at_its_coordinates(out):
    c = Clicker(ClickerConfig(interval=0.01, clicks_per_cycle=2, target=Target(123, 40, 50)), out=out)
    run_for(c, 0.05)
    assert out.count("click") == 0
    assert out.calls[0] == ("post", 123, 40, 50, "left")
    assert c.clicks == out.count("post")


def test_a_target_that_is_gone_ends_the_run_with_a_reason(out):
    c = Clicker(ClickerConfig(interval=0.01, target=Target(999, 1, 1)), out=out)
    c.start()
    time.sleep(0.05)
    assert not c.running
    assert c.stop_reason == "target-gone"
    assert out.calls == []  # and no real click at my cursor instead
    assert c.clicks == 0


def test_the_interval_can_change_while_running(out):
    cfg = ClickerConfig(interval=0.2)
    c = Clicker(cfg, out=out)
    c.start()
    time.sleep(0.05)
    cfg.interval = 0.005
    time.sleep(0.3)
    c.stop()
    assert len(out.calls) >= 10


def test_stopping_by_hand_leaves_no_reason(out):
    c = Clicker(ClickerConfig(interval=0.01), out=out)
    run_for(c, 0.03)
    assert c.stop_reason == ""
    assert c.elapsed >= 0.03
