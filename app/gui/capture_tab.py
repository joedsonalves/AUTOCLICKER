"""The Captura tab: record with F9, play with F10, keep what is worth keeping.

A view, like the Autoclicker tab. The host (the window) owns the recorder,
the player, the current capture and the CAPTURA folder; this tab shows them
and calls:

- `host.toggle_recording()`, `host.toggle_playback()`;
- `host.save_capture(name)`, `host.load_capture(name)`, `host.import_capture()`,
  `host.delete_capture(name)`, `host.open_capture_folder()`.
"""
from __future__ import annotations

import customtkinter as ctk

from .. import settings as store
from . import theme as t
from .widgets import Card, Stepper, big_button, entry, hint, label, quiet_button, segmented, switch

SPEEDS = {"0,25x": 0.25, "0,5x": 0.5, "1x": 1.0, "2x": 2.0, "4x": 4.0}
NONE_SAVED = "(nenhuma captura salva)"
CHOOSE = "Escolha uma captura…"
EMPTY_SUMMARY = ("Nenhuma captura ainda. Aperte F9, faça o que quer repetir — no jogo ou em "
                 "qualquer janela — e aperte F9 de novo.")


class CaptureTab(ctk.CTkScrollableFrame):
    def __init__(self, master, host):
        super().__init__(master, fg_color="transparent", corner_radius=0,
                         scrollbar_button_color=t.SURFACE_3,
                         scrollbar_button_hover_color=t.BORDER)
        self.host = host
        self.columnconfigure(0, weight=1)
        self._record_card().grid(row=0, column=0, sticky="ew", pady=(0, t.GAP))
        self._play_card().grid(row=1, column=0, sticky="ew", pady=(0, t.GAP))
        self._current_card().grid(row=2, column=0, sticky="ew", pady=(0, t.GAP))
        self._saved_card().grid(row=3, column=0, sticky="ew", pady=(0, t.GAP))
        self.set_recording(False)
        self.set_playing(False)
        self.set_saved_names([])

    # --- the cards ----------------------------------------------------------

    def _record_card(self) -> Card:
        card = Card(self, "Gravação", "Tudo o que você fizer com o mouse e o teclado, com o "
                                      "tempo de cada coisa. O que fizer nesta janela não entra.",
                    accent=t.RECORD)
        b = card.body
        self.record_button = big_button(b, "", self.host.toggle_recording, t.RECORD, t.RECORD_HOVER)
        self.record_button.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.moves_switch = switch(b, "Gravar o movimento do mouse (não só os cliques)", on=True)
        self.moves_switch.grid(row=1, column=0, columnspan=2, sticky="w", pady=(12, 0))
        self.record_line = hint(b, "Pronto para gravar.")
        self.record_line.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        return card

    def _play_card(self) -> Card:
        card = Card(self, "Reprodução", accent=t.PLAY)
        b = card.body
        self.play_button = big_button(b, "", self.host.toggle_playback, t.PLAY, t.PLAY_HOVER)
        self.play_button.grid(row=0, column=0, columnspan=2, sticky="ew")
        label(b, "Repetições").grid(row=1, column=0, sticky="w", pady=(12, 0))
        row = ctk.CTkFrame(b, fg_color="transparent")
        row.grid(row=1, column=1, sticky="e", pady=(12, 0))
        self.repeats = Stepper(row, 1, 1, 9999, width=64)
        self.repeats.pack(side="left")
        self.loop_switch = switch(row, "Sem parar", self._loop_changed)
        self.loop_switch.pack(side="left", padx=(14, 0))
        label(b, "Velocidade").grid(row=2, column=0, sticky="w", pady=(12, 0))
        self.speed = segmented(b, list(SPEEDS), value="1x")
        self.speed.grid(row=2, column=1, sticky="e", pady=(12, 0))
        self.progress = ctk.CTkProgressBar(b, height=8, corner_radius=4, fg_color=t.SURFACE_3,
                                           progress_color=t.PLAY)
        self.progress.set(0)
        self.progress.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        self.play_line = hint(b, "")
        self.play_line.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.play_line.grid_remove()  # an empty line takes no room
        return card

    def _current_card(self) -> Card:
        card = Card(self, "Captura atual", accent=t.WARN)
        self.summary = hint(card.body, EMPTY_SUMMARY, t.TEXT, size=13)
        self.summary.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.summary_warning = hint(card.body, "", t.WARN)
        self.summary_warning.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.summary_warning.grid_remove()
        return card

    def _saved_card(self) -> Card:
        card = Card(self, "Salvas", "Na pasta CAPTURA, ao lado do programa. Escolha uma na "
                                    "lista e ela fica pronta para o F10.", accent=t.GO)
        b = card.body
        b.columnconfigure(0, weight=1)
        b.columnconfigure(1, weight=0)
        self.name_box = entry(b, width=200, justify="left", placeholder_text="nome da captura")
        self.name_box.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(b, text="Salvar", width=96, height=34, corner_radius=t.RADIUS_SMALL,
                      fg_color=t.GO, hover_color=t.GO_HOVER, text_color="#FFFFFF",
                      font=t.font(13, "bold"),
                      command=lambda: self.host.save_capture(self.name_box.get())).grid(
            row=0, column=1, sticky="e", padx=(8, 0))
        self.saved_menu = ctk.CTkOptionMenu(
            b, values=[NONE_SAVED], height=34, corner_radius=t.RADIUS_SMALL, fg_color=t.SURFACE_2,
            button_color=t.SURFACE_3, button_hover_color=t.BORDER, text_color=t.TEXT,
            dropdown_fg_color=t.SURFACE_2, dropdown_hover_color=t.SURFACE_3,
            dropdown_text_color=t.TEXT, font=t.font(13), dropdown_font=t.font(13),
            dynamic_resizing=False, command=self._picked)
        self.saved_menu.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        row = ctk.CTkFrame(b, fg_color="transparent")
        row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        row.columnconfigure((0, 1, 2), weight=1, uniform="action")
        quiet_button(row, "Importar…", self.host.import_capture).grid(row=0, column=0, sticky="ew")
        quiet_button(row, "Excluir", lambda: self.host.delete_capture(self.selected_name())).grid(
            row=0, column=1, sticky="ew", padx=6)
        quiet_button(row, "Abrir pasta", self.host.open_capture_folder).grid(row=0, column=2, sticky="ew")
        self.saved_line = hint(b, "")
        self.saved_line.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.saved_line.grid_remove()
        return card

    # --- options the host reads ---------------------------------------------

    @property
    def record_moves(self) -> bool:
        return bool(self.moves_switch.get())

    @property
    def loop(self) -> bool:
        return bool(self.loop_switch.get())

    @property
    def speed_factor(self) -> float:
        return SPEEDS[self.speed.get()]

    def _loop_changed(self) -> None:
        self.repeats.enable(not self.loop)

    def _picked(self, name: str) -> None:
        if name not in (NONE_SAVED, CHOOSE):
            self.host.load_capture(name)

    # --- what the host shows here --------------------------------------------

    @staticmethod
    def _say(widget: ctk.CTkLabel, text: str, color: str | None = None) -> None:
        if color:
            widget.configure(text_color=color)
        widget.configure(text=text)
        if text:
            widget.grid()
        else:
            widget.grid_remove()

    def set_recording(self, on: bool) -> None:
        if on:
            self.record_button.configure(text="■   PARAR GRAVAÇÃO   ·   F9")
        else:
            self.record_button.configure(text="●   GRAVAR   ·   F9")
            self.record_status("Pronto para gravar.", t.MUTED)

    def record_status(self, text: str, color: str = t.MUTED) -> None:
        self.record_line.configure(text=text, text_color=color)

    def set_playing(self, on: bool) -> None:
        self.play_button.configure(
            text="■   PARAR   ·   F10" if on else "▶   REPRODUZIR   ·   F10",
            fg_color=t.STOP if on else t.PLAY, hover_color=t.STOP_HOVER if on else t.PLAY_HOVER)
        # The bar is only there while something plays: at 0% it still draws its
        # rounded cap, a cyan dot that looked like a playback stuck at the start.
        if on:
            self.progress.set(0)
            self.progress.grid()
        else:
            self.progress.grid_remove()

    def play_status(self, text: str, color: str = t.MUTED, fraction: float | None = None) -> None:
        self._say(self.play_line, text, color)
        if fraction is not None:
            self.progress.set(min(max(fraction, 0.0), 1.0))

    def show_summary(self, text: str, warning: str = "") -> None:
        self.summary.configure(text=text or EMPTY_SUMMARY)
        self._say(self.summary_warning, warning)

    def set_saved_names(self, names: list[str], selected: str | None = None) -> None:
        """The folder's captures in the list; `selected` is shown as chosen if it is there."""
        values = list(names) or [NONE_SAVED]
        if list(self.saved_menu.cget("values")) != values:
            self.saved_menu.configure(values=values)
        self.saved_menu.configure(state="normal" if names else "disabled")
        if not names:
            self.saved_menu.set(NONE_SAVED)
        elif selected is not None:
            self.saved_menu.set(selected if selected in names else CHOOSE)
        elif self.saved_menu.get() not in names:
            self.saved_menu.set(CHOOSE)

    def selected_name(self) -> str:
        name = self.saved_menu.get()
        return "" if name in (NONE_SAVED, CHOOSE) else name

    def set_name(self, text: str) -> None:
        self.name_box.delete(0, "end")
        if text:
            self.name_box.insert(0, text)

    def saved_status(self, text: str, color: str = t.MUTED) -> None:
        self._say(self.saved_line, text, color)

    # --- remembered between sessions -----------------------------------------

    def settings(self) -> dict:
        return {"moves": self.record_moves, "repeats": self.repeats.get(), "loop": self.loop,
                "speed": self.speed.get()}

    def restore(self, saved: dict) -> None:
        for widget, key, default in ((self.moves_switch, "moves", True), (self.loop_switch, "loop", False)):
            widget.select() if store.pick_bool(saved, key, default) else widget.deselect()
        self.repeats.set(store.pick_int(saved, "repeats", 1, 9999, 1))
        self.speed.set(store.pick_choice(saved, "speed", SPEEDS, "1x"))
        self._loop_changed()
