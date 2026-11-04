"""The Captura tab shows what it is given and calls its host. Hidden window, fake host."""
import pytest

ctk = pytest.importorskip("customtkinter")

from app.gui import theme as t  # noqa: E402
from app.gui.capture_tab import CHOOSE, NONE_SAVED, CaptureTab  # noqa: E402


class Host:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        return lambda *a: self.calls.append((name,) + a)


@pytest.fixture
def root(tk_root):
    return tk_root


@pytest.fixture
def tab(root):
    widget = CaptureTab(root, Host())
    yield widget
    widget.destroy()


def test_the_options_start_where_i_expect(tab):
    assert (tab.record_moves, tab.loop, tab.speed_factor, tab.repeats.get()) == (True, False, 1.0, 1)


def test_speeds_are_read_from_their_labels(tab):
    tab.speed.set("0,25x")
    assert tab.speed_factor == 0.25
    tab.speed.set("4x")
    assert tab.speed_factor == 4.0


def test_with_no_captures_the_list_says_so_and_cannot_be_opened(tab):
    tab.set_saved_names([])
    assert tab.saved_menu.get() == NONE_SAVED
    assert tab.saved_menu.cget("state") == "disabled"
    assert tab.selected_name() == ""


def test_the_list_shows_the_folder_and_the_one_just_saved(tab):
    tab.set_saved_names(["a", "b"], selected="b")
    assert list(tab.saved_menu.cget("values")) == ["a", "b"]
    assert tab.selected_name() == "b"
    tab.set_saved_names(["a"])  # b was deleted from outside
    assert tab.saved_menu.get() == CHOOSE
    assert tab.selected_name() == ""


def test_picking_a_capture_loads_it(tab):
    tab.set_saved_names(["pesca"])
    tab._picked("pesca")
    tab._picked(CHOOSE)
    assert tab.host.calls == [("load_capture", "pesca")]


def test_salvar_and_excluir_hand_the_names_to_the_host(tab):
    tab.set_name("fazenda")
    tab.set_saved_names(["pesca"], selected="pesca")
    tab._saved_card  # built in __init__
    buttons = {w.cget("text"): w for w in _all(tab) if isinstance(w, ctk.CTkButton)}
    buttons["Salvar"].invoke()
    buttons["Excluir"].invoke()
    assert tab.host.calls == [("save_capture", "fazenda"), ("delete_capture", "pesca")]


def test_looping_greys_out_the_repetitions(tab):
    tab.loop_switch.select()
    tab._loop_changed()
    assert tab.repeats.plus.cget("state") == "disabled"
    tab.loop_switch.deselect()
    tab._loop_changed()
    assert tab.repeats.plus.cget("state") == "normal"


def test_the_options_go_round_trip_and_nonsense_is_ignored(tab):
    tab.moves_switch.deselect()
    tab.repeats.set(7)
    tab.speed.set("2x")
    saved = tab.settings()
    tab.restore({})
    assert tab.settings() == {"moves": True, "repeats": 1, "loop": False, "speed": "1x"}
    tab.restore(saved)
    assert tab.settings() == saved
    tab.restore({"repeats": "lots", "speed": "9x", "loop": 1})
    assert tab.settings() == {"moves": True, "repeats": 1, "loop": False, "speed": "1x"}


def test_the_buttons_say_what_they_will_do(tab):
    tab.set_recording(True)
    tab.set_playing(True)
    assert "PARAR GRAVAÇÃO" in tab.record_button.cget("text")
    assert "PARAR" in tab.play_button.cget("text")
    assert tab.progress.grid_info()  # the bar is there while playing
    tab.set_playing(False)
    assert "REPRODUZIR" in tab.play_button.cget("text")
    assert not tab.progress.grid_info()  # and gone when nothing plays


def _all(widget):
    for child in widget.winfo_children():
        yield child
        yield from _all(child)
