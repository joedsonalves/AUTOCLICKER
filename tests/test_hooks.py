"""The keyboard hook's decisions, fed with the raw messages Windows sends it."""
import pytest

from app import hooks, winput
from app.hooks import KeyboardHook, VK_F6, VK_F7, VK_F10, WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP

VK_A = 0x41


@pytest.fixture
def posted():
    return []


@pytest.fixture
def hook(posted):
    return KeyboardHook(posted.append, {VK_F6: "toggle", VK_F7: "faster", VK_F10: "play"},
                        repeating=(VK_F7,))


def test_a_hotkey_posts_its_action_and_is_swallowed(hook, posted):
    assert hook.handle(WM_KEYDOWN, VK_F6, 0) is True
    assert posted == ["toggle"]


def test_the_release_of_a_hotkey_is_swallowed_too(hook, posted):
    hook.handle(WM_KEYDOWN, VK_F6, 0)
    assert hook.handle(WM_KEYUP, VK_F6, 0) is True
    assert posted == ["toggle"]


def test_holding_a_toggle_fires_it_once(hook, posted):
    for _ in range(30):  # one second of the keyboard's repeat
        hook.handle(WM_KEYDOWN, VK_F6, 0)
    assert posted == ["toggle"]


def test_a_toggle_fires_again_after_it_is_released(hook, posted):
    hook.handle(WM_KEYDOWN, VK_F6, 0)
    hook.handle(WM_KEYUP, VK_F6, 0)
    hook.handle(WM_KEYDOWN, VK_F6, 0)
    assert posted == ["toggle", "toggle"]


def test_holding_a_repeating_hotkey_keeps_firing(hook, posted):
    for _ in range(5):
        hook.handle(WM_KEYDOWN, VK_F7, 0)
    assert posted == ["faster"] * 5


def test_f10_arrives_as_a_system_key_and_still_counts(hook, posted):
    assert hook.handle(WM_SYSKEYDOWN, VK_F10, 0) is True
    assert hook.handle(WM_SYSKEYUP, VK_F10, 0) is True
    hook.handle(WM_SYSKEYDOWN, VK_F10, 0)
    assert posted == ["play", "play"]


def test_a_hotkey_i_injected_myself_is_ignored_and_passes(hook, posted):
    assert hook.handle(WM_KEYDOWN, VK_F6, winput.INJECTED_TAG) is False
    assert posted == []


def test_any_other_key_passes_untouched(hook, posted):
    assert hook.handle(WM_KEYDOWN, VK_A, 0) is False
    assert hook.handle(WM_KEYUP, VK_A, 0) is False
    assert posted == []


class _Suppressed(Exception):
    pass


class _FakeListener:
    def suppress_event(self):
        raise _Suppressed


class _Data:
    def __init__(self, vk, extra=None):
        self.vkCode = vk
        self.dwExtraInfo = extra


def test_the_filter_suppresses_through_the_listener_and_never_lets_pynput_call_back(hook):
    hook._listener = _FakeListener()
    with pytest.raises(_Suppressed):
        hook._filter(WM_KEYDOWN, _Data(VK_F6))
    assert hook._filter(WM_KEYDOWN, _Data(VK_A)) is False


def test_the_filter_survives_an_event_it_cannot_read(hook):
    hook._listener = _FakeListener()
    assert hook._filter(WM_KEYDOWN, object()) is False


def test_a_crashing_post_does_not_kill_the_hook(posted):
    def boom(_):
        raise RuntimeError("window gone")

    hook = KeyboardHook(boom, {VK_F6: "toggle"})
    hook._listener = _FakeListener()
    assert hook._filter(WM_KEYDOWN, _Data(VK_F6)) is False


def test_the_virtual_keys_are_the_f_keys():
    assert (hooks.VK_F6, hooks.VK_F7, hooks.VK_F8, hooks.VK_F9, hooks.VK_F10) == tuple(range(0x75, 0x7A))
