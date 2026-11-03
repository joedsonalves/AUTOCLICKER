"""The parts of winput that can be checked without sending anything."""
import ctypes

import pytest

from app import winput as w


def test_input_has_the_size_sendinput_expects():
    assert ctypes.sizeof(w.INPUT) == (40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)


@pytest.mark.parametrize("width", [1366, 1920, 2560, 5760])
def test_every_pixel_is_hit_exactly_by_its_normalized_coordinate(width):
    screen = (0, 0, width, 1080)
    for x in range(width):
        nx, _ = w.normalize(x, 0, screen)
        assert (nx * width) >> 16 == x


def test_normalized_coordinates_follow_a_monitor_left_of_the_primary():
    screen = (-1920, 0, 3840, 1080)
    for x in (-1920, -1, 0, 1919):
        nx, _ = w.normalize(x, 0, screen)
        assert -1920 + ((nx * 3840) >> 16) == x


def test_a_key_goes_out_by_scan_code_and_tagged_as_mine():
    ki = w.key_input(0x41, True).u.ki
    assert ki.dwFlags & w.KEYEVENTF_SCANCODE
    assert not ki.dwFlags & w.KEYEVENTF_KEYUP
    assert ki.wScan == 0x1E
    assert ki.dwExtraInfo == w.INJECTED_TAG


def test_releasing_a_key_sets_keyup():
    assert w.key_input(0x41, False).u.ki.dwFlags & w.KEYEVENTF_KEYUP


@pytest.mark.parametrize("vk", [0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22, 0x90])
def test_the_cluster_keys_carry_the_extended_bit(vk):
    # MapVirtualKey alone would send these as numpad keys.
    assert w.key_input(vk, True).u.ki.dwFlags & w.KEYEVENTF_EXTENDEDKEY


def test_a_letter_is_not_extended():
    assert not w.key_input(0x41, True).u.ki.dwFlags & w.KEYEVENTF_EXTENDEDKEY


@pytest.mark.parametrize("vk", [0x13, 0x2C, 0xAF])
def test_pause_print_screen_and_media_keys_go_out_by_virtual_key(vk):
    ki = w.key_input(vk, True).u.ki
    assert ki.wVk == vk
    assert not ki.dwFlags & w.KEYEVENTF_SCANCODE


def test_a_recorded_key_keeps_the_scan_code_and_bit_the_hook_saw():
    ki = w.key_input(0x26, True, scan=0x48, extended=True).u.ki
    assert ki.wScan == 0x48
    assert ki.dwFlags & w.KEYEVENTF_EXTENDEDKEY


def test_altgrs_fake_ctrl_is_masked_to_a_real_scan_code():
    assert w.key_input(0xA2, True, scan=0x21D, extended=False).u.ki.wScan == 0x1D


@pytest.mark.parametrize("button,down_flag,data", [
    ("left", w.MOUSEEVENTF_LEFTDOWN, 0),
    ("right", w.MOUSEEVENTF_RIGHTDOWN, 0),
    ("middle", w.MOUSEEVENTF_MIDDLEDOWN, 0),
    ("x1", w.MOUSEEVENTF_XDOWN, w.XBUTTON1),
    ("x2", w.MOUSEEVENTF_XDOWN, w.XBUTTON2),
])
def test_each_button_presses_with_its_own_flag(button, down_flag, data):
    mi = w.button_input(button, True).u.mi
    assert mi.dwFlags == down_flag
    assert mi.mouseData == data
    assert mi.dwExtraInfo == w.INJECTED_TAG


def test_a_negative_wheel_delta_travels_as_its_twos_complement():
    mi = w._mouse(w.MOUSEEVENTF_WHEEL, data=-120).u.mi
    assert mi.mouseData == 0xFFFFFF88


def test_mouse_message_coordinates_pack_as_signed_16_bit():
    assert w.make_lparam(10, 20) == (20 << 16) | 10
    assert w.make_lparam(-5, 10) == (10 << 16) | 0xFFFB


def test_key_message_lparam_marks_the_release():
    down = w.key_lparam(0x1E, False, True)
    up = w.key_lparam(0x1E, False, False)
    assert down == 1 | (0x1E << 16)
    assert up == down | (1 << 30) | (1 << 31)
    assert w.key_lparam(0x48, True, True) & (1 << 24)


@pytest.mark.parametrize("vk,extended,name", [
    (0x41, False, "A"), (0x31, False, "1"), (0x20, False, "Espaço"),
    (0x0D, False, "Enter"), (0x0D, True, "Num Enter"), (0x70, False, "F1"),
    (0x87, False, "F24"), (0x25, True, "←"), (0x60, False, "Num 0"),
    (0xA0, False, "Shift esq."), (0x1B, False, "Esc"),
])
def test_keys_have_short_ptbr_names(vk, extended, name):
    assert w.key_name(vk, extended=extended) == name


def test_a_key_without_a_name_still_gets_a_label():
    assert w.key_name(0xFF) == "Tecla 0xff"


def test_no_window_is_not_mine():
    assert not w.is_mine(0)
    assert not w.is_window(0)
