"""The Autoclicker tab: how fast, the mouse, the keys, the start button and the numbers.

The tab is a view. Every change is written straight into the engine's
config, so a running clicker picks it up on its next cycle; everything that
starts, stops or listens is the host's job — the window, `app.gui.app.App`,
which this tab calls as:

- `host.clicker.config`, written on every change;
- `host.toggle_clicker()`;
- `host.capture_key(slot)` — the next key pressed fills that slot;
- `host.define_target()` — point at the game within 3 seconds;
- `host.clear_clicker_settings()` — Limpar: everything here back to its default.
"""
from __future__ import annotations

import customtkinter as ctk

from .. import settings as store
from .. import winput
from ..clicker import SEQUENCE, TOGETHER
from ..winput import KeySpec
from . import text as x
from . import theme as t
from .widgets import (Card, StatTile, Stepper, big_button, entry, hint, label, quiet_button,
                      segmented, switch)

BUTTONS = {"Esquerdo": "left", "Direito": "right", "Meio": "middle"}
WHERE = ("No cursor", "Janela em 2º plano")
MODES = {"Em sequência": SEQUENCE, "Junto com o clique": TOGETHER}
PRESETS = (1, 10, 50, 100, 1000)
KEY_SLOTS = 10
EMPTY = "—"
KEPT = "Sua configuração fica salva sozinha e volta quando você abrir o AutoClicker de novo."


class ClickerTab(ctk.CTkFrame):
    """The settings scroll; the start button and the numbers stay put under them.

    The first version put the button at the end of the scroll, where v1.5 had
    it too: on an 880-pixel window the one thing I press every time was below
    the fold.
    """

    def __init__(self, master, host):
        super().__init__(master, fg_color="transparent")
        self.host = host
        self.slot_keys: list[KeySpec | None] = [None] * KEY_SLOTS
        self.interval_ms = 100
        self._waiting_slot: int | None = None

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=(0, 12), pady=(10, 8))
        bar.columnconfigure(0, weight=1)
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0,
                                             scrollbar_button_color=t.TRACK,
                                             scrollbar_button_hover_color=t.TRACK_HOVER)
        self.scroll.pack(side="top", fill="both", expand=True)
        self.scroll.columnconfigure(0, weight=1)

        self._speed_card().grid(row=0, column=0, sticky="ew", pady=(0, t.GAP))
        self._mouse_card().grid(row=1, column=0, sticky="ew", pady=(0, t.GAP))
        self._keys_card().grid(row=2, column=0, sticky="ew", pady=(0, t.GAP))
        self._kept_row().grid(row=3, column=0, sticky="ew", pady=(0, 4))
        self.start_button = big_button(bar, "", host.toggle_clicker, t.GO, t.GO_HOVER)
        self.start_button.grid(row=0, column=0, sticky="ew")
        self.start_hint = hint(bar, "")
        self.start_hint.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.start_hint.grid_remove()
        self._stats_row(bar).grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self.set_running(False)
        self.set_interval(100)
        self._show_slots()
        self._where_changed()

    # --- the cards ----------------------------------------------------------

    def _speed_card(self) -> Card:
        card = Card(self.scroll, "Velocidade", "F7 acelera e F8 desacelera, mesmo com o jogo em foco.")
        b = card.body
        self.interval_label = ctk.CTkLabel(b, text="", font=t.font(30, "bold", t.NUMBERS),
                                           text_color=t.TEXT, anchor="w")
        self.interval_label.grid(row=0, column=0, sticky="w")
        self.rate_label = ctk.CTkLabel(b, text="", font=t.font(14), text_color=t.MUTED, anchor="e")
        self.rate_label.grid(row=0, column=1, sticky="e")
        self.slider = ctk.CTkSlider(b, from_=0, to=1, number_of_steps=1000, command=self._slid,
                                    height=18, progress_color=t.ACCENT, fg_color=t.TRACK,
                                    button_color=t.SLIDER_HANDLE,
                                    button_hover_color=t.SLIDER_HANDLE_HOVER)
        self.slider.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 2))
        ticks = ctk.CTkFrame(b, fg_color="transparent", height=18)
        ticks.grid(row=2, column=0, columnspan=2, sticky="ew")
        for ms, anchor in ((1, "w"), (10, "center"), (100, "center"), (1000, "center"), (10_000, "e")):
            ctk.CTkLabel(ticks, text=x.interval_text(ms), font=t.font(11), text_color=t.FAINT,
                         height=16).place(relx=x.slider_from_ms(ms), rely=0, anchor=f"n{anchor}"
                                          if anchor != "center" else "n")
        row = ctk.CTkFrame(b, fg_color="transparent")
        row.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        for ms in PRESETS:
            quiet_button(row, x.interval_text(ms), lambda ms=ms: self.set_interval(ms),
                         width=58).pack(side="left", padx=(0, 6))
        self.exact = entry(row, width=86)
        self.exact.pack(side="right")
        label(row, "ms", t.MUTED).pack(side="right", padx=(0, 6))
        self.exact.bind("<Return>", lambda e: self._typed_interval())
        self.exact.bind("<FocusOut>", lambda e: self._typed_interval())
        return card

    def _mouse_card(self) -> Card:
        card = Card(self.scroll, "Mouse", accent=t.PLAY)
        b = card.body
        self.mouse_switch = switch(b, "Clicar com o mouse", self.apply, on=True)
        self.mouse_switch.grid(row=0, column=0, columnspan=2, sticky="w")
        label(b, "Botão").grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.button_choice = segmented(b, list(BUTTONS), lambda v: self.apply())
        self.button_choice.grid(row=1, column=1, sticky="e", pady=(12, 0))
        label(b, "Cliques por ciclo").grid(row=2, column=0, sticky="w", pady=(12, 0))
        self.per_cycle = Stepper(b, 1, 1, 20, command=lambda v: self.apply())
        self.per_cycle.grid(row=2, column=1, sticky="e", pady=(12, 0))
        label(b, "Onde clicar").grid(row=3, column=0, sticky="w", pady=(12, 0))
        self.where = segmented(b, list(WHERE), lambda v: self._where_changed())
        self.where.grid(row=3, column=1, sticky="e", pady=(12, 0))

        box = ctk.CTkFrame(b, fg_color=t.SURFACE_2, corner_radius=t.RADIUS_SMALL)
        box.columnconfigure(0, weight=1)
        self.target_label = label(box, "Nenhum alvo definido.", t.MUTED)
        self.target_label.grid(row=0, column=0, sticky="w", padx=12, pady=(10, 0))
        self.target_button = quiet_button(box, "Definir alvo (3 s)", self.host.define_target)
        self.target_button.grid(row=0, column=1, sticky="e", padx=12, pady=(10, 0))
        hint(box, "Com o mouse sobre o ponto do jogo, aperte F6 — ou use Definir alvo e aponte "
                  "em até 3 segundos. Os cliques vão para aquela janela sem mexer no seu mouse. "
                  "Alguns jogos, como o Roblox, ignoram cliques em segundo plano.").grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=12, pady=(6, 10))
        self.target_box = box
        box.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        return card

    def _keys_card(self) -> Card:
        card = Card(self.scroll, "Teclado", "Teclas a cada ciclo, junto com o clique ou sozinhas.",
                    accent=t.WARN)
        b = card.body
        self.keys_switch = switch(b, "Apertar teclas", self.apply)
        self.keys_switch.grid(row=0, column=0, columnspan=2, sticky="w")
        label(b, "Quantas teclas").grid(row=1, column=0, sticky="w", pady=(12, 0))
        self.key_count = Stepper(b, 1, 1, KEY_SLOTS, command=lambda v: self._show_slots())
        self.key_count.grid(row=1, column=1, sticky="e", pady=(12, 0))

        slots = ctk.CTkFrame(b, fg_color="transparent")
        slots.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        slots.columnconfigure((0, 1), weight=1, uniform="slot")
        self.slot_buttons = []
        for i in range(KEY_SLOTS):
            button = ctk.CTkButton(slots, text="", height=38, corner_radius=t.RADIUS_SMALL,
                                   fg_color=t.SURFACE_2, hover_color=t.SURFACE_3, border_width=1,
                                   border_color=t.BORDER, text_color=t.TEXT, font=t.font(13, "bold"),
                                   command=lambda i=i: self.host.capture_key(i))
            button.bind("<Button-3>", lambda e, i=i: self.clear_slot(i))
            self.slot_buttons.append(button)
        self.slots_frame = slots
        hint(b, "Clique num espaço e aperte a tecla que quer ali. Esc desiste; botão direito "
                "limpa.").grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.slot_hint = hint(b, "", t.WARN)
        self.slot_hint.grid(row=4, column=0, columnspan=2, sticky="ew")
        self.slot_hint.grid_remove()

        label(b, "Como apertar").grid(row=5, column=0, sticky="w", pady=(10, 0))
        self.key_mode = segmented(b, list(MODES), lambda v: self.apply())
        self.key_mode.grid(row=5, column=1, sticky="e", pady=(10, 0))
        label(b, "Segurar cada tecla (ms)").grid(row=6, column=0, sticky="w", pady=(12, 0))
        self.hold_box = entry(b)
        self.hold_box.insert(0, "50")
        self.hold_box.grid(row=6, column=1, sticky="e", pady=(12, 0))
        label(b, "Intervalo entre teclas (ms)").grid(row=7, column=0, sticky="w", pady=(12, 0))
        self.gap_box = entry(b)
        self.gap_box.insert(0, "50")
        self.gap_box.grid(row=7, column=1, sticky="e", pady=(12, 0))
        for box in (self.hold_box, self.gap_box):
            box.bind("<KeyRelease>", lambda e: self.apply())
        hint(b, "Em sequência: clica e depois aperta cada tecla, uma após a outra. Junto com o "
                "clique: segura as teclas enquanto clica (ex.: Shift + clique); sem o mouse, "
                "vira um atalho com todas juntas.").grid(row=8, column=0, columnspan=2,
                                                          sticky="ew", pady=(10, 0))
        return card

    def _kept_row(self) -> ctk.CTkFrame:
        """Under the cards: that the configuration is kept between sessions — or why it
        is not — and the button that clears it."""
        row = ctk.CTkFrame(self.scroll, fg_color="transparent")
        row.columnconfigure(0, weight=1)
        self.kept_line = hint(row, KEPT)
        self.kept_line.configure(wraplength=330)
        self.kept_line.grid(row=0, column=0, sticky="w", padx=(4, 12))
        self.clear_button = quiet_button(row, "Limpar configuração", self.host.clear_clicker_settings)
        self.clear_button.configure(text_color=t.ERROR)  # it throws something away
        self.clear_button.grid(row=0, column=1, sticky="e")
        return row

    def _stats_row(self, master) -> ctk.CTkFrame:
        row = ctk.CTkFrame(master, fg_color="transparent")
        self.stat_clicks = StatTile(row, "Cliques")
        self.stat_keys = StatTile(row, "Teclas")
        self.stat_cps = StatTile(row, "CPS real", "0,0")
        self.stat_time = StatTile(row, "Tempo", "00:00:00")
        for i, tile in enumerate((self.stat_clicks, self.stat_keys, self.stat_cps, self.stat_time)):
            row.columnconfigure(i, weight=1, uniform="stat")
            tile.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
        return row

    # --- what the controls do -------------------------------------------------

    @staticmethod
    def _ms(box: ctk.CTkEntry, default: int) -> int:
        try:
            return min(max(int(float(box.get().strip().replace(",", "."))), 0), 5000)
        except ValueError:
            return default

    @property
    def background(self) -> bool:
        return self.where.get() == WHERE[1]

    def apply(self) -> None:
        """Write every setting into the engine's config."""
        cfg = self.host.clicker.config
        cfg.interval = self.interval_ms / 1000
        cfg.mouse_enabled = bool(self.mouse_switch.get())
        cfg.button = BUTTONS[self.button_choice.get()]
        cfg.clicks_per_cycle = self.per_cycle.get()
        cfg.keys_enabled = bool(self.keys_switch.get())
        cfg.keys = tuple(k for k in self.slot_keys[:self.key_count.get()] if k is not None)
        cfg.key_mode = MODES[self.key_mode.get()]
        cfg.key_hold = self._ms(self.hold_box, 50) / 1000
        cfg.key_gap = self._ms(self.gap_box, 50) / 1000
        self.gap_box.configure(state="normal" if cfg.key_mode == SEQUENCE else "disabled",
                               text_color=t.TEXT if cfg.key_mode == SEQUENCE else t.FAINT)
        self.rate_label.configure(text=x.rate_text(self.interval_ms, cfg.clicks_per_cycle,
                                                   cfg.mouse_enabled))

    def set_interval(self, ms: int, from_slider: bool = False) -> None:
        self.interval_ms = x.clamp_ms(ms)
        if not from_slider:
            self.slider.set(x.slider_from_ms(self.interval_ms))
        self.interval_label.configure(text=x.interval_text(self.interval_ms))
        self.exact.delete(0, "end")
        self.exact.insert(0, str(self.interval_ms))
        self.apply()

    def _slid(self, position: float) -> None:
        ms = x.ms_from_slider(position)
        if ms != self.interval_ms:
            self.set_interval(ms, from_slider=True)

    def _typed_interval(self) -> None:
        try:
            self.set_interval(int(float(self.exact.get().strip().replace(",", "."))))
        except ValueError:
            self.set_interval(self.interval_ms)

    def _where_changed(self) -> None:
        if self.background:
            self.target_box.grid()
        else:
            self.target_box.grid_remove()

    def _show_slots(self) -> None:
        count = self.key_count.get()
        for i, button in enumerate(self.slot_buttons):
            if i < count:
                button.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0 if i % 2 == 0 else 6, 0),
                            pady=(0, 6))
                self._paint_slot(i)
            else:
                button.grid_remove()
        self.apply()

    def _paint_slot(self, i: int) -> None:
        key = self.slot_keys[i]
        if i == self._waiting_slot:
            self.slot_buttons[i].configure(text=f"{i + 1}   ·   aperte a tecla…", fg_color=t.WAITING,
                                           border_color=t.WARN, text_color=t.WARN)
        else:
            self.slot_buttons[i].configure(
                text=f"{i + 1}   ·   {key.name if key else EMPTY}",
                fg_color=t.SURFACE_2, border_color=t.ACCENT if key else t.BORDER,
                text_color=t.TEXT if key else t.FAINT)

    # --- what the window tells the tab ---------------------------------------

    @staticmethod
    def _say(widget: ctk.CTkLabel, text: str, color: str | None = None) -> None:
        """An empty line takes no room: it is only on the grid while it has something to say."""
        if color:
            widget.configure(text_color=color)
        widget.configure(text=text)
        if text:
            widget.grid()
        else:
            widget.grid_remove()

    def slot_waiting(self, i: int | None) -> None:
        """Slot `i` waits for a key (None: no slot waits any more)."""
        previous, self._waiting_slot = self._waiting_slot, i
        for slot in {previous, i} - {None}:
            self._paint_slot(slot)
        if i is not None:
            self._say(self.slot_hint, "")

    def slot_set(self, i: int, key: KeySpec) -> None:
        self.slot_keys[i] = key
        self.slot_waiting(None)
        self._paint_slot(i)
        self.apply()

    def slot_refused(self, name: str) -> None:
        self._say(self.slot_hint, f"{name} é atalho do AutoClicker — escolha outra tecla.")

    def clear_slot(self, i: int) -> None:
        self.slot_keys[i] = None
        self._paint_slot(i)
        self.apply()

    def show_target(self, text: str, color: str = t.TEXT) -> None:
        self.target_label.configure(text=text, text_color=color)

    def show_hint(self, text: str, color: str = t.MUTED) -> None:
        self._say(self.start_hint, text, color)

    def show_kept(self, text: str = "", color=None) -> None:
        """The line under the cards; with nothing given, back to saying it is all kept."""
        self.kept_line.configure(text=text or KEPT, text_color=color or t.MUTED)

    def set_running(self, on: bool) -> None:
        if on:
            self.start_button.configure(text="■   PARAR   ·   F6", fg_color=t.STOP, hover_color=t.STOP_HOVER)
        else:
            self.start_button.configure(text="▶   INICIAR   ·   F6", fg_color=t.GO, hover_color=t.GO_HOVER)

    def refresh_stats(self, clicks: int, keys: int, cps: float, elapsed: float) -> None:
        self.stat_clicks.set(x.thousands(clicks))
        self.stat_keys.set(x.thousands(keys))
        self.stat_cps.set(x.decimal(cps))
        self.stat_time.set(x.clock(elapsed))

    # --- remembered between sessions -----------------------------------------

    def settings(self) -> dict:
        return {
            "interval_ms": self.interval_ms,
            "mouse": bool(self.mouse_switch.get()),
            "button": self.button_choice.get(),
            "per_cycle": self.per_cycle.get(),
            "where": self.where.get(),
            "keys": bool(self.keys_switch.get()),
            "key_count": self.key_count.get(),
            "slots": [[k.vk, k.scan, k.extended, k.name] if k else None for k in self.slot_keys],
            "key_mode": self.key_mode.get(),
            "hold_ms": self._ms(self.hold_box, 50),
            "gap_ms": self._ms(self.gap_box, 50),
        }

    def restore(self, saved: dict) -> None:
        """Put back what `settings()` returned; anything odd falls back to its default.

        The background target is not remembered: a window handle means nothing
        in the next session.
        """
        self.set_interval(store.pick_int(saved, "interval_ms", x.MIN_MS, x.MAX_MS, 100))
        for widget, key, default in ((self.mouse_switch, "mouse", True),
                                     (self.keys_switch, "keys", False)):
            widget.select() if store.pick_bool(saved, key, default) else widget.deselect()
        self.button_choice.set(store.pick_choice(saved, "button", BUTTONS, "Esquerdo"))
        self.per_cycle.set(store.pick_int(saved, "per_cycle", 1, 20, 1))
        self.where.set(store.pick_choice(saved, "where", WHERE, WHERE[0]))
        self.key_count.set(store.pick_int(saved, "key_count", 1, KEY_SLOTS, 1))
        slots = saved.get("slots")
        if isinstance(slots, list):
            for i, item in enumerate(slots[:KEY_SLOTS]):
                self.slot_keys[i] = _key_from(item)
        self.key_mode.set(store.pick_choice(saved, "key_mode", MODES, "Em sequência"))
        for box, key in ((self.hold_box, "hold_ms"), (self.gap_box, "gap_ms")):
            box.configure(state="normal")
            box.delete(0, "end")
            box.insert(0, str(store.pick_int(saved, key, 0, 5000, 50)))
        self._where_changed()
        self._show_slots()  # repaints the slots and writes everything into the engine

    def reset(self) -> None:
        """Every setting back to how the tab first opens: the Limpar button.

        `restore({})` alone would keep the slots, which it only overwrites when
        the saved settings carry them.
        """
        self.slot_keys = [None] * KEY_SLOTS
        self._waiting_slot = None
        self.restore({})
        self._say(self.slot_hint, "")
        self.show_hint("")


def _key_from(item) -> KeySpec | None:
    """A saved slot back into a key, or None if it is not one."""
    if not (isinstance(item, list) and len(item) == 4):
        return None
    vk, scan, extended, name = item
    if (isinstance(vk, bool) or not isinstance(vk, int) or not 1 <= vk <= 254
            or isinstance(scan, bool) or not isinstance(scan, int) or not 0 <= scan <= 0x1FF
            or not isinstance(extended, bool)):
        return None
    if not isinstance(name, str) or not name:
        name = winput.key_name(vk, scan, extended)
    return KeySpec(vk, scan, extended, name)
