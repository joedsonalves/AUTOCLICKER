"""The window's pieces that hold logic, on a hidden window. Nothing is clicked."""
import pytest

ctk = pytest.importorskip("customtkinter")

from app.gui import theme as t  # noqa: E402
from app.gui.widgets import FaceToggle, Pill, StatTile, Stepper  # noqa: E402


@pytest.fixture
def root(tk_root):
    return tk_root


def test_a_stepper_keeps_its_value_between_its_limits(root):
    seen = []
    s = Stepper(root, 3, 1, 10, command=seen.append)
    s.set(0, notify=True)
    assert s.get() == 1
    s.set(99, notify=True)
    assert s.get() == 10
    assert seen == [1, 10]


def test_a_stepper_takes_a_typed_value_and_ignores_nonsense(root):
    seen = []
    s = Stepper(root, 3, 1, 10, command=seen.append)
    s.box.delete(0, "end")
    s.box.insert(0, "7")
    s._typed()
    s.box.delete(0, "end")
    s.box.insert(0, "abc")
    s._typed()
    assert s.get() == 7
    assert s.box.get() == "7"
    assert seen == [7]


def test_the_buttons_of_a_stepper_move_it_by_one(root):
    s = Stepper(root, 5, 1, 10)
    s.plus.invoke()
    s.plus.invoke()
    s.minus.invoke()
    assert s.get() == 6


def test_the_face_toggle_lights_the_face_in_use_and_reports_only_a_click(root):
    seen = []
    toggle = FaceToggle(root, seen.append, t.DARK)
    assert toggle.face == t.DARK
    toggle._buttons_dict["☀"].invoke()  # a click on the sun
    assert seen == [t.LIGHT] and toggle.face == t.LIGHT
    toggle.show(t.DARK)  # the window putting it right is not a click
    assert toggle.face == t.DARK and seen == [t.LIGHT]


def test_a_stat_tile_and_a_pill_show_what_they_are_given(root):
    tile = StatTile(root, "Cliques")
    tile.set("1.234")
    assert tile.value.cget("text") == "1.234"
    pill = Pill(root)
    pill.set("● GRAVANDO", t.RECORD)
    assert "GRAVANDO" in pill.cget("text")
