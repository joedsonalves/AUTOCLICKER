"""The Autoclicker tab writes what I set into the engine's config. Hidden window, fake host."""
import pytest

ctk = pytest.importorskip("customtkinter")

from app.clicker import SEQUENCE, TOGETHER, Clicker, ClickerConfig  # noqa: E402
from app.gui import theme as t  # noqa: E402
from app.gui.clicker_tab import ClickerTab  # noqa: E402
from app.winput import KeySpec  # noqa: E402

E = KeySpec(0x45, 0x12, False, "E")
SPACE = KeySpec(0x20, 0x39, False, "Espaço")


class Host:
    def __init__(self):
        self.clicker = Clicker(ClickerConfig())
        self.calls = []

    def toggle_clicker(self):
        self.calls.append("toggle")

    def capture_key(self, slot):
        self.calls.append(("capture", slot))

    def define_target(self):
        self.calls.append("target")

    def clear_clicker_settings(self):
        self.calls.append("clear")


@pytest.fixture
def root(tk_root):
    return tk_root


@pytest.fixture
def tab(root):
    widget = ClickerTab(root, Host())
    yield widget
    widget.destroy()


def test_the_defaults_reach_the_engine(tab):
    cfg = tab.host.clicker.config
    assert (cfg.interval, cfg.mouse_enabled, cfg.button, cfg.clicks_per_cycle) == (0.1, True, "left", 1)
    assert (cfg.keys_enabled, cfg.keys, cfg.key_mode) == (False, (), SEQUENCE)
    assert (cfg.key_hold, cfg.key_gap) == (0.05, 0.05)


def test_the_interval_follows_the_box_the_slider_and_the_presets(tab):
    tab.exact.delete(0, "end")
    tab.exact.insert(0, "250")
    tab._typed_interval()
    assert tab.host.clicker.config.interval == 0.25
    tab._slid(0.25)  # a quarter of the log slider is 10 ms
    assert tab.interval_ms == 10
    tab.set_interval(0)
    assert tab.interval_ms == 1


def test_mouse_and_keys_settings_reach_the_engine(tab):
    tab.button_choice.set("Direito")
    tab.per_cycle.set(3)
    tab.keys_switch.select()
    tab.key_count.set(2, notify=True)
    tab.slot_set(0, E)
    tab.slot_set(1, SPACE)
    tab.key_mode.set("Junto com o clique")
    tab.hold_box.delete(0, "end")
    tab.hold_box.insert(0, "120")
    tab.apply()
    cfg = tab.host.clicker.config
    assert (cfg.button, cfg.clicks_per_cycle) == ("right", 3)
    assert cfg.keys == (E, SPACE)
    assert (cfg.key_mode, cfg.key_hold) == (TOGETHER, 0.12)
    assert tab.gap_box.cget("state") == "disabled"


def test_slots_beyond_the_count_are_not_pressed(tab):
    tab.keys_switch.select()
    tab.key_count.set(2, notify=True)
    tab.slot_set(0, E)
    tab.slot_set(1, SPACE)
    tab.key_count.set(1, notify=True)
    assert tab.host.clicker.config.keys == (E,)


def test_clearing_a_slot_takes_its_key_out(tab):
    tab.keys_switch.select()
    tab.slot_set(0, E)
    tab.clear_slot(0)
    assert tab.host.clicker.config.keys == ()


def test_clicking_a_slot_asks_the_host_for_a_key(tab):
    tab.key_count.set(3, notify=True)
    tab.slot_buttons[2].invoke()
    assert tab.host.calls == [("capture", 2)]


def test_a_waiting_slot_says_so_and_a_refusal_appears_only_when_there_is_one(tab):
    tab.slot_waiting(0)
    assert "aperte a tecla" in tab.slot_buttons[0].cget("text")
    assert not tab.slot_hint.winfo_ismapped()
    tab.slot_refused("F6")
    assert "F6" in tab.slot_hint.cget("text")


def test_nonsense_in_a_millisecond_box_falls_back_to_the_default(tab):
    tab.hold_box.delete(0, "end")
    tab.hold_box.insert(0, "abc")
    tab.apply()
    assert tab.host.clicker.config.key_hold == 0.05


def test_the_settings_go_round_trip(tab, root):
    tab.set_interval(37)
    tab.mouse_switch.deselect()
    tab.button_choice.set("Meio")
    tab.per_cycle.set(4)
    tab.keys_switch.select()
    tab.key_count.set(2, notify=True)
    tab.slot_set(1, SPACE)
    tab.key_mode.set("Junto com o clique")
    saved = tab.settings()
    other = ClickerTab(root, Host())
    other.restore(saved)
    assert other.settings() == saved
    cfg = other.host.clicker.config
    assert (cfg.interval, cfg.mouse_enabled, cfg.button, cfg.keys) == (0.037, False, "middle", (SPACE,))
    other.destroy()


def test_nonsense_in_saved_settings_falls_back_to_the_defaults(tab):
    tab.restore({"interval_ms": "fast", "button": "Polegar", "per_cycle": 999, "key_count": -1,
                 "slots": [[0x45, 0x12], "E", [300, 0, False, "x"], [0x45, 0x12, False, ""]],
                 "key_mode": 3, "hold_ms": True})
    s = tab.settings()
    assert (s["interval_ms"], s["button"], s["per_cycle"], s["key_count"]) == (100, "Esquerdo", 1, 1)
    assert s["slots"][:3] == [None, None, None]
    assert s["slots"][3] == [0x45, 0x12, False, "E"]  # a missing name is looked up again
    assert (s["key_mode"], s["hold_ms"]) == ("Em sequência", 50)


def test_reset_puts_every_setting_back_to_how_the_tab_opens(tab, root):
    fresh = ClickerTab(root, Host())
    defaults = fresh.settings()
    fresh.destroy()
    tab.set_interval(37)
    tab.mouse_switch.deselect()
    tab.button_choice.set("Meio")
    tab.per_cycle.set(4)
    tab.where.set("Janela em 2º plano")
    tab.keys_switch.select()
    tab.key_count.set(3, notify=True)
    tab.slot_set(2, SPACE)
    tab.key_mode.set("Junto com o clique")
    tab.slot_waiting(0)
    tab.slot_refused("F6")
    tab.show_hint("Nada para fazer.", t.WARN)
    tab.reset()
    assert tab.settings() == defaults
    cfg = tab.host.clicker.config
    assert (cfg.interval, cfg.mouse_enabled, cfg.button, cfg.keys_enabled, cfg.keys) == (0.1, True, "left", False, ())
    assert not tab.background
    assert "aperte a tecla" not in tab.slot_buttons[0].cget("text")
    assert tab.start_hint.cget("text") == "" and tab.slot_hint.cget("text") == ""


def test_the_clear_button_asks_the_host(tab):
    tab.clear_button.invoke()
    assert tab.host.calls == ["clear"]


def test_the_tab_says_its_configuration_is_kept_or_why_not(tab):
    assert "fica salva" in tab.kept_line.cget("text")
    tab.show_kept("Não deu para salvar a configuração: disco cheio.", t.ERROR)
    assert "disco cheio" in tab.kept_line.cget("text")
    tab.show_kept()
    assert "fica salva" in tab.kept_line.cget("text")


def test_the_start_button_says_what_it_will_do(tab):
    tab.set_running(True)
    assert "PARAR" in tab.start_button.cget("text")
    tab.set_running(False)
    assert "INICIAR" in tab.start_button.cget("text")
