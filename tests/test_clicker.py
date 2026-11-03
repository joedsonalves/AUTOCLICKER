"""The clicker engine, driven against a fake output: nothing here clicks or types for real."""
import threading
import time

import pytest

from app.clicker import SEQUENCE, TOGETHER, Clicker, ClickerConfig, KeySpec, Target, target_at

E = KeySpec(0x45, 0x12, False, "E")
SPACE = KeySpec(0x20, 0x39, False, "Espaço")
SHIFT = KeySpec(0xA0, 0x2A, False, "Shift esq.")


class FakeOut:
    """Records what a run would have sent, and when."""

    def __init__(self, windows=(123,)):
        self.calls = []
        self.times = []
        self.windows = set(windows)
        self.lock = threading.Lock()

    def _log(self, call):
        with self.lock:
            self.calls.append(call)
            self.times.append(time.perf_counter())

    def click(self, button="left", count=1):
        self._log(("click", button, count))
        return count

    def post_click(self, hwnd, x, y, button="left"):
        self._log(("post", hwnd, x, y, button))
        return True

    def send_key(self, vk, down, scan=None, extended=None):
        self._log(("key", vk, "down" if down else "up"))
        return True

    def post_key(self, hwnd, vk, down, scan=None, extended=None):
        self._log(("postkey", hwnd, vk, "down" if down else "up"))
        return True

    def is_window(self, hwnd):
        return hwnd in self.windows

    def count(self, kind):
        with self.lock:
            return sum(1 for c in self.calls if c[0] == kind)

    def first_cycle(self, length):
        with self.lock:
            return self.calls[:length]

    def balanced(self):
        """Every key that went down came back up."""
        with self.lock:
            downs = [c[:-1] for c in self.calls if c[-1] == "down"]
            ups = [c[:-1] for c in self.calls if c[-1] == "up"]
        return sorted(downs) == sorted(ups)


def run_for(clicker, seconds):
    clicker.start()
    time.sleep(seconds)
    clicker.stop()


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
    # v1.5 left two loops alive here: the first one was still asleep. The two runs'
    # own threads are checked, not every "clicker" thread in the process.
    c = Clicker(ClickerConfig(interval=0.3), out=out)
    c.start()
    time.sleep(0.05)
    first = c._last.thread
    c.stop()
    time.sleep(0.05)
    c.start()
    second = c._last.thread
    time.sleep(0.4)  # the first run's sleep is over by now
    assert not first.is_alive()
    assert second.is_alive()
    c.stop(wait=1)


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


@pytest.mark.parametrize("interval", [0.002, 0.005, 0.02])
def test_the_rate_is_the_one_i_set(out, interval):
    # v1.5 slept the interval after each click: 63% of the target at 1 ms, 75% at 2 ms.
    # 90% still catches that, and leaves room for the machine being busy for a moment
    # (a test with 470-520 at 2 ms failed once in about twenty runs).
    c = Clicker(ClickerConfig(interval=interval), out=out)
    run_for(c, 1.0)
    target = 1.0 / interval
    assert 0.9 * target <= out.count("click") <= 1.05 * target + 1


def test_a_long_cycle_does_not_turn_into_a_burst_of_catch_up_clicks(out):
    # A sequence of keys longer than the interval: the clicker starts counting
    # again from now instead of firing the cycles it missed back to back.
    c = Clicker(ClickerConfig(interval=0.005, keys_enabled=True, keys=(E,), key_hold=0.05,
                              key_gap=0.0), out=out)
    run_for(c, 0.5)
    clicks = [t for call, t in zip(out.calls, out.times) if call[0] == "click"]
    gaps = [b - a for a, b in zip(clicks, clicks[1:])]
    assert min(gaps) >= 0.045


def test_stopping_by_hand_leaves_no_reason(out):
    c = Clicker(ClickerConfig(interval=0.01), out=out)
    run_for(c, 0.03)
    assert c.stop_reason == ""
    assert c.elapsed >= 0.03


# --- keys ------------------------------------------------------------------

def one_cycle(out, **cfg):
    """Run long enough for exactly one cycle, then stop and let the run let go."""
    c = Clicker(ClickerConfig(interval=5, key_hold=0.01, key_gap=0.01, **cfg), out=out)
    c.start()
    time.sleep(0.15)
    c.stop(wait=1)
    return c


def test_in_sequence_the_click_comes_first_then_each_key_in_order(out):
    one_cycle(out, keys_enabled=True, keys=(E, SPACE), key_mode=SEQUENCE)
    assert out.calls == [
        ("click", "left", 1),
        ("key", 0x45, "down"), ("key", 0x45, "up"),
        ("key", 0x20, "down"), ("key", 0x20, "up"),
    ]


def test_in_sequence_with_the_mouse_off_only_keys_go_out(out):
    one_cycle(out, mouse_enabled=False, keys_enabled=True, keys=(E, SPACE))
    assert out.count("click") == 0
    assert [c[1:] for c in out.calls] == [(0x45, "down"), (0x45, "up"), (0x20, "down"), (0x20, "up")]


def test_together_holds_every_key_around_the_click_and_lets_go_in_reverse(out):
    one_cycle(out, keys_enabled=True, keys=(SHIFT, E), key_mode=TOGETHER, clicks_per_cycle=2)
    assert out.calls == [
        ("key", 0xA0, "down"), ("key", 0x45, "down"),
        ("click", "left", 2),
        ("key", 0x45, "up"), ("key", 0xA0, "up"),
    ]


def test_together_with_the_mouse_off_is_a_chord(out):
    one_cycle(out, mouse_enabled=False, keys_enabled=True, keys=(SHIFT, E), key_mode=TOGETHER)
    assert out.calls == [
        ("key", 0xA0, "down"), ("key", 0x45, "down"),
        ("key", 0x45, "up"), ("key", 0xA0, "up"),
    ]


def test_keys_switched_off_are_not_pressed_even_when_set(out):
    one_cycle(out, keys_enabled=False, keys=(E,))
    assert out.calls == [("click", "left", 1)]


def test_a_key_stays_down_for_the_hold_time(out):
    c = Clicker(ClickerConfig(interval=5, mouse_enabled=False, keys_enabled=True, keys=(E,),
                              key_hold=0.08), out=out)
    c.start()
    time.sleep(0.2)
    c.stop(wait=1)
    down, up = out.times[0], out.times[1]
    assert up - down >= 0.079


def test_the_gap_comes_before_every_key_of_a_sequence(out):
    c = Clicker(ClickerConfig(interval=5, keys_enabled=True, keys=(E, SPACE),
                              key_hold=0.0, key_gap=0.06), out=out)
    c.start()
    time.sleep(0.3)
    c.stop(wait=1)
    click, e_down, e_up, space_down = out.times[0], out.times[1], out.times[2], out.times[3]
    assert e_down - click >= 0.059
    assert space_down - e_up >= 0.059


def test_stopping_in_the_middle_of_a_hold_releases_the_key(out):
    c = Clicker(ClickerConfig(interval=5, mouse_enabled=False, keys_enabled=True, keys=(E,),
                              key_hold=5), out=out)
    c.start()
    time.sleep(0.05)
    assert out.calls == [("key", 0x45, "down")]
    t0 = time.perf_counter()
    c.stop(wait=1)
    assert out.calls[-1] == ("key", 0x45, "up")
    assert time.perf_counter() - t0 < 0.25  # a 5 s hold, let go within one slice plus a busy moment
    assert out.balanced()


def test_stopping_a_chord_releases_every_key(out):
    c = Clicker(ClickerConfig(interval=5, keys_enabled=True, keys=(SHIFT, E, SPACE),
                              key_mode=TOGETHER, key_hold=5), out=out)
    c.start()
    time.sleep(0.05)
    c.stop(wait=1)
    assert out.balanced()
    assert [c[1] for c in out.calls if c[-1] == "up"] == [0x20, 0x45, 0xA0]


def test_restarting_lets_the_last_run_release_before_pressing_again(out):
    c = Clicker(ClickerConfig(interval=5, mouse_enabled=False, keys_enabled=True, keys=(E,),
                              key_hold=5), out=out)
    c.start()
    time.sleep(0.05)
    c.start()
    time.sleep(0.05)
    c.stop(wait=1)
    assert [x[2] for x in out.calls] == ["down", "up", "down", "up"]


def test_keys_go_to_the_background_target_as_posted_messages(out):
    one_cycle(out, keys_enabled=True, keys=(E,), target=Target(123, 5, 6))
    assert out.calls == [
        ("post", 123, 5, 6, "left"),
        ("postkey", 123, 0x45, "down"), ("postkey", 123, 0x45, "up"),
    ]


def test_key_presses_are_counted(out):
    c = one_cycle(out, keys_enabled=True, keys=(E, SPACE))
    assert c.keys == 2
    assert c.clicks == 1


class Desktop:
    """A fake desktop: a game window with a child control, and my own window."""
    GAME, CONTROL, MINE = 0x100, 0x101, 0x200

    def window_at(self, x, y):
        if x < 500:
            return self.MINE
        return self.CONTROL if y > 100 else self.GAME

    def is_mine(self, hwnd):
        return hwnd == self.MINE

    def screen_to_client(self, hwnd, x, y):
        return (x - 520, y - 140) if hwnd == self.CONTROL else (x - 500, y - 30)

    def root_of(self, hwnd):
        return self.GAME

    def window_title(self, hwnd):
        return "Roblox" if hwnd == self.GAME else ""


def test_the_target_is_the_control_under_the_point_in_its_own_coordinates():
    assert target_at(900, 400, out=Desktop()) == Target(Desktop.CONTROL, 380, 260, "Roblox")


def test_my_own_window_is_never_a_target():
    assert target_at(100, 400, out=Desktop()) is None


def test_a_config_with_nothing_to_do_says_so():
    assert not ClickerConfig(mouse_enabled=False).has_work
    assert not ClickerConfig(mouse_enabled=False, keys_enabled=True, keys=()).has_work
    assert not ClickerConfig(mouse_enabled=False, keys_enabled=False, keys=(E,)).has_work
    assert ClickerConfig(mouse_enabled=False, keys_enabled=True, keys=(E,)).has_work
    assert ClickerConfig().has_work
