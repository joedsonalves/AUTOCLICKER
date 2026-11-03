"""The keyboard hook's decisions, fed with the raw messages Windows sends it."""
import pytest

from app import hooks, winput
from app.hooks import (KeyboardHook, LLKHF_EXTENDED, VK_F6, VK_F7, VK_F10, WM_KEYDOWN, WM_KEYUP,
                       WM_SYSKEYDOWN, WM_SYSKEYUP)
from app.winput import KeySpec

VK_A, VK_E, VK_SPACE, VK_ESC, VK_UP = 0x41, 0x45, 0x20, 0x1B, 0x26
VK_LCTRL, VK_RALT = 0xA2, 0xA5


@pytest.fixture
def posted():
    return []


@pytest.fixture
def hook(posted):
    return KeyboardHook(posted.append, {VK_F6: "toggle", VK_F7: "faster", VK_F10: "play"},
                        repeating=(VK_F7,))


def down(hook, vk, scan=0, flags=0, extra=0, msg=WM_KEYDOWN):
    return hook.handle(msg, vk, scan, flags, extra)


def up(hook, vk, scan=0, flags=0, extra=0, msg=WM_KEYUP):
    return hook.handle(msg, vk, scan, flags, extra)


# --- hotkeys ---------------------------------------------------------------

def test_a_hotkey_posts_its_action_and_is_swallowed(hook, posted):
    assert down(hook, VK_F6) is True
    assert posted == ["toggle"]


def test_the_release_of_a_hotkey_is_swallowed_too(hook, posted):
    down(hook, VK_F6)
    assert up(hook, VK_F6) is True
    assert posted == ["toggle"]


def test_holding_a_toggle_fires_it_once(hook, posted):
    for _ in range(30):  # one second of the keyboard's repeat
        down(hook, VK_F6)
    assert posted == ["toggle"]


def test_a_toggle_fires_again_after_it_is_released(hook, posted):
    down(hook, VK_F6)
    up(hook, VK_F6)
    down(hook, VK_F6)
    assert posted == ["toggle", "toggle"]


def test_holding_a_repeating_hotkey_keeps_firing(hook, posted):
    for _ in range(5):
        down(hook, VK_F7)
    assert posted == ["faster"] * 5


def test_f10_arrives_as_a_system_key_and_still_counts(hook, posted):
    assert down(hook, VK_F10, msg=WM_SYSKEYDOWN) is True
    assert up(hook, VK_F10, msg=WM_SYSKEYUP) is True
    down(hook, VK_F10, msg=WM_SYSKEYDOWN)
    assert posted == ["play", "play"]


def test_a_hotkey_i_injected_myself_is_ignored_and_passes(hook, posted):
    assert down(hook, VK_F6, extra=winput.INJECTED_TAG) is False
    assert posted == []


def test_any_other_key_passes_untouched(hook, posted):
    assert down(hook, VK_A) is False
    assert up(hook, VK_A) is False
    assert posted == []


# --- capturing a key for a slot -------------------------------------------

def test_the_next_key_is_captured_with_its_scan_code_and_name(hook, posted):
    hook.capture_next_key()
    assert down(hook, VK_E, scan=0x12) is True
    assert posted == [("captured", KeySpec(VK_E, 0x12, False, "E"))]
    assert not hook.capturing


def test_a_captured_extended_key_keeps_its_bit(hook, posted):
    hook.capture_next_key()
    down(hook, VK_UP, scan=0x48, flags=LLKHF_EXTENDED)
    assert posted == [("captured", KeySpec(VK_UP, 0x48, True, "↑"))]


def test_the_captured_key_never_reaches_the_window_while_held_or_released(hook, posted):
    hook.capture_next_key()
    down(hook, VK_SPACE, scan=0x39)
    assert down(hook, VK_SPACE, scan=0x39) is True  # its repeats
    assert up(hook, VK_SPACE, scan=0x39) is True    # and its release
    assert down(hook, VK_SPACE, scan=0x39) is False  # the next press is a normal key again
    assert len(posted) == 1


def test_esc_cancels_the_capture(hook, posted):
    hook.capture_next_key()
    assert down(hook, VK_ESC) is True
    assert up(hook, VK_ESC) is True
    assert posted == [("capture-cancelled",)]
    assert not hook.capturing


def test_a_hotkey_is_refused_as_a_slot_and_does_not_fire(hook, posted):
    hook.capture_next_key()
    assert down(hook, VK_F6) is True
    up(hook, VK_F6)
    assert posted == [("capture-refused", "F6")]
    assert hook.capturing  # still waiting for a real key
    down(hook, VK_E, scan=0x12)
    assert posted[-1][0] == "captured"


def test_altgr_is_captured_as_the_right_alt_not_its_fake_ctrl(hook, posted):
    hook.capture_next_key()
    assert down(hook, VK_LCTRL, scan=0x21D) is True
    assert hook.capturing
    down(hook, VK_RALT, scan=0x38, flags=LLKHF_EXTENDED, msg=WM_SYSKEYDOWN)
    assert posted == [("captured", KeySpec(VK_RALT, 0x38, True, "Alt Gr"))]
    assert up(hook, VK_LCTRL, scan=0x21D) is True
    assert up(hook, VK_RALT, scan=0x38, flags=LLKHF_EXTENDED, msg=WM_SYSKEYUP) is True


def test_a_key_i_injected_myself_is_not_captured(hook, posted):
    hook.capture_next_key()
    assert down(hook, VK_E, extra=winput.INJECTED_TAG) is False
    assert hook.capturing
    assert posted == []


def test_hotkeys_work_again_after_a_capture(hook, posted):
    hook.capture_next_key()
    down(hook, VK_E, scan=0x12)
    up(hook, VK_E, scan=0x12)
    down(hook, VK_F6)
    assert posted[-1] == "toggle"


def test_cancelling_from_the_window_stops_capturing(hook, posted):
    hook.capture_next_key()
    hook.cancel_capture()
    assert down(hook, VK_E) is False
    assert posted == []


# --- the filter around it --------------------------------------------------

class _Suppressed(Exception):
    pass


class _FakeListener:
    def suppress_event(self):
        raise _Suppressed


class _Data:
    def __init__(self, vk, scan=0, flags=0, extra=None):
        self.vkCode = vk
        self.scanCode = scan
        self.flags = flags
        self.dwExtraInfo = extra


def test_the_filter_suppresses_through_the_listener_and_never_lets_pynput_call_back(hook):
    hook._listener = _FakeListener()
    with pytest.raises(_Suppressed):
        hook._filter(WM_KEYDOWN, _Data(VK_F6))
    assert hook._filter(WM_KEYDOWN, _Data(VK_A)) is False


def test_the_filter_survives_an_event_it_cannot_read(hook):
    hook._listener = _FakeListener()
    assert hook._filter(WM_KEYDOWN, object()) is False


def test_a_crashing_post_does_not_kill_the_hook():
    def boom(_):
        raise RuntimeError("window gone")

    hook = KeyboardHook(boom, {VK_F6: "toggle"})
    hook._listener = _FakeListener()
    assert hook._filter(WM_KEYDOWN, _Data(VK_F6)) is False


def test_the_virtual_keys_are_the_f_keys():
    assert (hooks.VK_F6, hooks.VK_F7, hooks.VK_F8, hooks.VK_F9, hooks.VK_F10) == tuple(range(0x75, 0x7A))
