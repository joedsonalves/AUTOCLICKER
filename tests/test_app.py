"""The window's rules, with the hooks replaced by fakes: no global hook is installed here."""
import time

import pytest

ctk = pytest.importorskip("customtkinter")

from app.capture import Capture, Move  # noqa: E402
from app.clicker import TOGETHER  # noqa: E402
from app.gui import app as appmod  # noqa: E402
from app.gui.clicker_tab import KEPT  # noqa: E402
from app.library import Library  # noqa: E402
from app.winput import KeySpec  # noqa: E402
from tests.test_clicker import FakeOut as ClickOut  # noqa: E402
from tests.test_player import FakeOut as PlayOut  # noqa: E402


class FakeHook:
    def __init__(self, *args, **kwargs):
        self.tap = None
        self.capturing = False
        self.started = False

    def start(self):
        self.started = True

    def stop(self):
        self.started = False

    def capture_next_key(self):
        self.capturing = True

    def cancel_capture(self):
        self.capturing = False


class FakeOverlay:
    """Records what the badge would say; the real one would draw on my screen."""

    def __init__(self, master):
        self.shown = None

    def show(self, text, color):
        self.shown = text

    def hide(self):
        self.shown = None

    def destroy(self):
        self.shown = None


@pytest.fixture
def make_app(monkeypatch, tmp_path, tk_root):
    """A window with fake hooks, a fake badge, and its folder and config in tmp_path."""
    monkeypatch.setattr(appmod, "KeyboardHook", FakeHook)
    monkeypatch.setattr(appmod, "MouseHook", FakeHook)
    monkeypatch.setattr(appmod, "Overlay", FakeOverlay)
    monkeypatch.setattr(appmod.messagebox, "askyesno", lambda *a, **k: True)
    monkeypatch.setattr(appmod.store, "path", lambda: tmp_path / "config.json")
    monkeypatch.setattr(appmod, "Library", lambda: Library(tmp_path / "CAPTURA"))
    made = []

    def make():
        window = appmod.App(master=tk_root)
        window.root.withdraw()
        window.clicker._out = ClickOut()
        window.player._out = PlayOut()
        made.append(window)
        return window

    yield make
    for window in made:
        window.on_close()  # does nothing if the test already closed it
    ctk.set_appearance_mode("dark")  # the face is the whole process's; the next test starts dark


@pytest.fixture
def app(make_app):
    return make_app()


SAMPLE = Capture(events=[Move(0, 5, 5)], duration=0.05, screen=(0, 0, 0, 0))


def test_f7_and_f8_move_the_interval_in_proportion(app):
    app._handle("faster")
    assert app.clicker_tab.interval_ms == 80
    app._handle("slower")
    app._handle("slower")
    assert app.clicker_tab.interval_ms == 125


def test_one_thing_drives_the_input_at_a_time(app):
    app.start_clicker()
    assert app.clicking
    app.start_recording()
    assert (app.clicking, app.recording) == (False, True)
    assert app.hotkeys.tap is not None and app.mouse_hook.started
    app.capture = SAMPLE
    app.start_playback()  # F10 while recording: stop it, then play
    assert app.recording is False
    assert app.mouse_hook.started is False and app.hotkeys.tap is None


def test_an_empty_recording_keeps_the_capture_i_had(app):
    app.capture = SAMPLE
    app.start_recording()
    app.stop_recording()
    assert app.capture is SAMPLE
    assert "anterior continua" in app.capture_tab.record_line.cget("text")


def test_a_start_with_nothing_to_do_is_refused(app):
    app.clicker_tab.mouse_switch.deselect()
    app.start_clicker()
    assert not app.clicking
    assert "Nada para fazer" in app.clicker_tab.start_hint.cget("text")


def test_a_slot_waits_for_its_key_and_gets_it(app):
    app.capture_key(1)
    assert app.hotkeys.capturing and app.capturing_slot == 1
    app._handle(("captured", KeySpec(0x45, 0x12, False, "E")))
    assert app.clicker_tab.slot_keys[1].name == "E"
    assert app.capturing_slot is None


def test_clicking_the_waiting_slot_again_gives_up(app):
    app.capture_key(0)
    app.capture_key(0)
    assert app.capturing_slot is None and not app.hotkeys.capturing


def test_save_load_and_delete_go_through_the_folder(app):
    app.capture, app.capture_origin = SAMPLE, "gravada agora · não salva"
    app.save_capture("fazenda: 1")
    assert app.library.names() == ["fazenda 1"]
    assert app.capture_tab.selected_name() == "fazenda 1"
    app.capture = None
    app.load_capture("fazenda 1")
    loaded = app.capture
    assert (loaded.events, loaded.duration) == (SAMPLE.events, SAMPLE.duration)
    app.delete_capture("fazenda 1")
    assert app.library.names() == []
    assert app.capture is loaded  # still loaded, just not on disk
    assert "não salva" in app.capture_tab.summary.cget("text")


def test_the_badge_says_what_runs_and_disappears_when_nothing_does(app):
    app._refresh_badge()
    assert app.overlay.shown is None
    app.start_clicker()
    app._refresh_badge()
    assert app.overlay.shown == "● CLICANDO · 10,0 cliques/s"
    app.start_recording()
    app._refresh_badge()
    assert app.overlay.shown.startswith("● GRAVANDO · 0:0")
    app.stop_recording()
    app._refresh_badge()
    assert app.overlay.shown is None


def test_the_badge_can_be_switched_off(app):
    app.start_clicker()
    app.badge_switch.deselect()
    app._badge_changed()
    app._refresh_badge()
    assert app.overlay.shown is None


def test_a_turn_that_raises_does_not_stop_the_next_one(app, monkeypatch, capsys):
    booked = []
    monkeypatch.setattr(app.root, "after", lambda ms, fn: booked.append(fn))

    def boom():
        raise RuntimeError("badge gone")

    monkeypatch.setattr(app, "_refresh_badge", boom)
    app._poll()
    assert booked == [app._poll]  # the next turn is booked all the same
    assert "badge gone" in capsys.readouterr().err


def test_the_next_session_starts_where_this_one_ended(make_app):
    first = make_app()
    first.clicker_tab.set_interval(37)
    first.clicker_tab.slot_set(0, KeySpec(0x45, 0x12, False, "E"))
    first.capture_tab.speed.set("2x")
    first.badge_switch.deselect()
    first.capture, first.capture_origin = SAMPLE, "gravada agora · não salva"
    first.save_capture("fazenda")
    first._show_tab("Captura")
    first.on_close()

    second = make_app()
    assert second.clicker_tab.interval_ms == 37
    assert second.clicker_tab.slot_keys[0].name == "E"
    assert second.capture_tab.speed_factor == 2.0
    assert not second.badge_switch.get()
    assert second.tab_choice.get() == "Captura"
    assert second.capture is not None and second.capture.events == SAMPLE.events  # ready for F10
    assert second.capture_tab.selected_name() == "fazenda"


def test_the_sun_switches_the_face_and_the_next_session_opens_with_it(make_app):
    first = make_app()
    assert (first.face, first.face_toggle.face) == ("dark", "dark")
    first.face_toggle._buttons_dict["☀"].invoke()  # a click on the sun
    assert first.face == "light"
    assert ctk.get_appearance_mode() == "Light"
    first.on_close()

    second = make_app()
    assert (second.face, second.face_toggle.face) == ("light", "light")
    assert ctk.get_appearance_mode() == "Light"
    second.face_toggle._buttons_dict["☾"].invoke()
    assert ctk.get_appearance_mode() == "Dark"


def test_a_saved_face_that_is_not_one_opens_dark(make_app):
    appmod.store.save({"window": {"face": "sepia"}}, appmod.store.path())
    window = make_app()
    assert window.face == "dark"
    assert ctk.get_appearance_mode() == "Dark"


def test_settings_are_saved_while_running_not_only_on_close(app):
    app.clicker_tab.set_interval(250)
    app._save_settings()
    saved = appmod.store.load(appmod.store.path())
    assert saved["clicker"]["interval_ms"] == 250


def test_a_change_reaches_the_disk_within_half_a_second(app, monkeypatch):
    monkeypatch.setattr(app.root, "after", lambda ms, fn: None)  # this turn only
    app.clicker_tab.set_interval(250)
    app._last_save_look = time.perf_counter() - appmod.SAVE_EVERY - 0.01
    app._poll()
    assert appmod.store.load(appmod.store.path())["clicker"]["interval_ms"] == 250
    assert appmod.SAVE_EVERY <= 0.5


def test_a_config_that_cannot_be_written_says_why_and_recovers(app, monkeypatch):
    real_save = appmod.store.save

    def refuse(data, file=None):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(appmod.store, "save", refuse)
    app.clicker_tab.set_interval(250)
    assert app._save_settings() is False
    line = app.clicker_tab.kept_line.cget("text")
    assert "Não deu para salvar" in line and "não deixou escrever" in line
    monkeypatch.setattr(appmod.store, "save", real_save)
    assert app._save_settings() is True  # the same change, tried again
    assert app.clicker_tab.kept_line.cget("text") == KEPT
    assert appmod.store.load(appmod.store.path())["clicker"]["interval_ms"] == 250


def test_limpar_stops_the_clicker_clears_the_tab_and_saves_at_once(app):
    tab = app.clicker_tab
    tab.set_interval(37)
    tab.keys_switch.select()
    tab.slot_set(0, KeySpec(0x45, 0x12, False, "E"))
    app._save_settings()  # what the half-second look does while I set things up
    assert appmod.store.load(appmod.store.path())["clicker"]["interval_ms"] == 37
    app.start_clicker()
    app.target = object()  # a background window defined earlier
    app.clear_clicker_settings()  # the fixture answers yes
    assert not app.clicking and app.target is None
    assert tab.interval_ms == 100 and tab.slot_keys == [None] * len(tab.slot_keys)
    saved = appmod.store.load(appmod.store.path())["clicker"]
    assert (saved["interval_ms"], saved["keys"]) == (100, False)
    assert saved["slots"] == [None] * len(tab.slot_keys)
    assert "limpa" in tab.kept_line.cget("text")


def test_limpar_answered_no_changes_nothing(app, monkeypatch):
    monkeypatch.setattr(appmod.messagebox, "askyesno", lambda *a, **k: False)
    app.clicker_tab.set_interval(37)
    app.clear_clicker_settings()
    assert app.clicker_tab.interval_ms == 37


def test_a_broken_config_does_not_stop_the_window(make_app):
    appmod.store.path().write_text("{broken")
    window = make_app()
    assert window.clicker_tab.interval_ms == 100


def test_saving_nothing_says_so(app):
    app.save_capture("x")
    assert "Nada para salvar" in app.capture_tab.saved_line.cget("text")


def test_closing_mid_hold_lets_go_of_the_key(app):
    tab = app.clicker_tab
    tab.mouse_switch.deselect()
    tab.keys_switch.select()
    tab.slot_set(0, KeySpec(0x45, 0x12, False, "E"))
    tab.key_mode.set("Junto com o clique")
    tab.hold_box.delete(0, "end")
    tab.hold_box.insert(0, "5000")
    tab.apply()
    assert app.clicker.config.key_mode == TOGETHER
    app.start_clicker()
    time.sleep(0.1)
    out = app.clicker._out
    app.on_close()
    assert out.calls[-1] == ("key", 0x45, "up")
    assert out.balanced()
