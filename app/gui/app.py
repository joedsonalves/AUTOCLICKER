"""The window: a header, two tabs, a footer — and everything that runs behind them.

The tabs are views. This class owns the engines (clicker, recorder, player),
the hooks, the current capture and the CAPTURA folder, decides what each
hotkey does, and keeps one rule: one thing drives the input at a time
(vault: ADR 008).

Threads never touch Tk. The keyboard hook posts to a queue; every 30 ms the
window takes what is there and reads the engines' counters, in Tk's own
thread.
"""
from __future__ import annotations

import os
import queue
import time
import traceback
from collections import deque
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .. import settings as store
from .. import winput
from ..capture import CaptureError
from ..clicker import Clicker, ClickerConfig, target_at
from ..hooks import VK_F6, VK_F7, VK_F8, VK_F9, VK_F10, KeyboardHook, MouseHook
from ..library import Library, default_name
from ..player import Player
from ..recorder import Recorder
from . import text as x
from . import theme as t
from .capture_tab import CaptureTab
from .clicker_tab import ClickerTab
from .overlay import Overlay
from .widgets import FaceToggle, Pill, segmented, switch

VERSION = "3.0"
TITLE = f"AutoClicker TURBO {VERSION}"
TABS = ("Autoclicker", "Captura")
POLL_MS = 30
TARGET_COUNTDOWN = 3
SAVE_EVERY = 0.5  # seconds between looks at whether the settings changed


class App:
    def __init__(self, master=None):
        """The program's own window; or, given a `master`, a window inside an existing Tk.

        The tests use the second form: a process that creates a Tk interpreter
        per test fails to read Tcl's init.tcl every few runs, so they all share
        one. The program itself only ever creates one.
        """
        saved = store.load(store.path())
        # The face is set before the window exists: switching it later withdraws
        # the window and shows it again (customtkinter repaints the title bar so).
        self.face = store.pick_choice(store.section(saved, "window"), "face", t.FACES, t.DARK)
        t.apply(self.face)
        self.root = ctk.CTk(fg_color=t.BG) if master is None else ctk.CTkToplevel(master, fg_color=t.BG)
        self.root.title(TITLE)
        self.root.minsize(520, 600)

        self.clicker = Clicker(ClickerConfig())
        self.recorder = Recorder()
        self.mouse_hook = MouseHook(self.recorder.on_mouse)
        self.player = Player()
        self.library = Library()
        self.capture = None            # what F10 plays
        self.capture_origin = ""       # where it came from, for the summary
        self.last_capture = ""         # its name in CAPTURA, if it is saved there
        self.target = None             # the background window, once defined
        self.clicking = self.recording = self.playing = False
        self.closed = False
        self.capturing_slot: int | None = None
        self._cps_samples: deque = deque()
        self._countdown = 0
        self._last_list_refresh = 0.0

        self._build()
        self.overlay = Overlay(self.root)
        self._restore(saved)
        self._saved_settings = self._snapshot()
        self._last_save_look = time.perf_counter()
        self.events: queue.SimpleQueue = queue.SimpleQueue()
        self.hotkeys = KeyboardHook(
            self.events.put,
            {VK_F6: "clicker", VK_F7: "faster", VK_F8: "slower", VK_F9: "record", VK_F10: "play"},
            repeating=(VK_F7, VK_F8))
        self.hotkeys.start()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(POLL_MS, self._poll)

    # --- the frame of the window ---------------------------------------------

    def _build(self) -> None:
        root = self.root
        head = ctk.CTkFrame(root, fg_color="transparent")
        head.pack(fill="x", padx=20, pady=(16, 10))
        head.columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="AutoClicker TURBO", font=t.font(22, "bold"),
                     text_color=t.TEXT).grid(row=0, column=0, sticky="w")
        self.pill = Pill(head)
        self.pill.grid(row=0, column=1, sticky="e")
        self.face_toggle = FaceToggle(head, self.set_face, self.face)
        self.face_toggle.grid(row=0, column=2, sticky="e", padx=(10, 0))
        ctk.CTkLabel(head, text=f"v{VERSION} · cliques, teclas e capturas", font=t.font(12),
                     text_color=t.MUTED).grid(row=1, column=0, sticky="w")
        toggles = ctk.CTkFrame(head, fg_color="transparent")
        toggles.grid(row=1, column=1, columnspan=2, sticky="e", pady=(6, 0))
        # The badge shows over the game what F6, F9 and F10 just did; it can be
        # switched off, since it would also show up in a screen recording.
        self.badge_switch = switch(toggles, "Indicador na tela", self._badge_changed, on=True)
        self.badge_switch.pack(side="left")
        self.pin = switch(toggles, "Fixar no topo", self._pin_changed)
        self.pin.pack(side="left", padx=(12, 0))

        self.tab_choice = segmented(root, list(TABS), self._show_tab)
        self.tab_choice.pack(fill="x", padx=20, pady=(0, 12))
        body = ctk.CTkFrame(root, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=(20, 8))
        self.clicker_tab = ClickerTab(body, self)
        self.capture_tab = CaptureTab(body, self)

        foot = ctk.CTkFrame(root, fg_color=t.SURFACE, corner_radius=0, height=34)
        foot.pack(fill="x", side="bottom")
        ctk.CTkLabel(foot, text="F6 iniciar · F7/F8 velocidade · F9 gravar · F10 reproduzir",
                     font=t.font(12), text_color=t.MUTED).pack(pady=7)
        self._show_tab(TABS[0])
        self._refresh_pill()

    def _show_tab(self, name: str) -> None:
        self.tab_choice.set(name)
        show, hide = ((self.clicker_tab, self.capture_tab) if name == TABS[0]
                      else (self.capture_tab, self.clicker_tab))
        hide.pack_forget()
        show.pack(fill="both", expand=True)
        if name == TABS[1]:
            self._refresh_saved_list()

    def _pin_changed(self) -> None:
        self.root.attributes("-topmost", bool(self.pin.get()))

    def _badge_changed(self) -> None:
        if not self.badge_switch.get():
            self.overlay.hide()

    def set_face(self, face: str) -> None:
        """The sun or the moon. Every widget was given its colours as (light, dark)
        pairs, so each one follows by itself (vault: ADR 012)."""
        if face not in t.FACES or face == self.face:
            return
        self.face = face
        self.face_toggle.show(face)
        ctk.set_appearance_mode(face)

    # --- remembered between sessions -----------------------------------------

    def _snapshot(self) -> dict:
        return {
            "clicker": self.clicker_tab.settings(),
            "capture": self.capture_tab.settings(),
            "window": {"tab": self.tab_choice.get(), "badge": bool(self.badge_switch.get()),
                       "pin": bool(self.pin.get()), "face": self.face},
            "last_capture": self.last_capture,
        }

    def _restore(self, saved: dict) -> None:
        self.clicker_tab.restore(store.section(saved, "clicker"))
        self.capture_tab.restore(store.section(saved, "capture"))
        window = store.section(saved, "window")
        if not store.pick_bool(window, "badge", True):
            self.badge_switch.deselect()
        if store.pick_bool(window, "pin", False):
            self.pin.select()
            self._pin_changed()
        self._show_tab(store.pick_choice(window, "tab", TABS, TABS[0]))
        last = store.pick_str(saved, "last_capture")
        if last and last in self.library.names():
            self.load_capture(last)  # the capture I used last time, ready for F10

    def _save_settings(self) -> bool:
        """Write config.json when something changed; False if it could not be written.

        Every half second, not only on close: closing the console instead of the
        window ends the process without on_close, and nothing should be lost then.
        A folder that cannot be written costs the memory, not the session — but it
        is said under the cards instead of being swallowed.
        """
        self._last_save_look = time.perf_counter()
        snapshot = self._snapshot()
        if snapshot == self._saved_settings:
            return True
        try:
            store.save(snapshot, store.path())
        except OSError as problem:
            self.clicker_tab.show_kept(f"Não deu para salvar a configuração: {_why(problem)}.", t.ERROR)
            return False
        self._saved_settings = snapshot
        self.clicker_tab.show_kept()
        return True

    def _badge_state(self) -> tuple[str, str] | None:
        """What the badge says right now, or None when there is nothing to say."""
        if self.recording:
            return f"● GRAVANDO · {x.short_clock(self.recorder.elapsed)}", t.RECORD
        if self.playing:
            rep, _, _ = self.player.progress
            of = "∞" if self.capture_tab.loop else str(self.capture_tab.repeats.get())
            return f"▶ REPRODUZINDO · {rep} de {of}", t.PLAY
        if self.clicking:
            cfg = self.clicker.config
            rate = x.rate_text(self.clicker_tab.interval_ms, cfg.clicks_per_cycle, cfg.mouse_enabled)
            return f"● CLICANDO · {rate}", t.GO
        return None

    def _refresh_badge(self) -> None:
        state = self._badge_state() if self.badge_switch.get() else None
        if state is None:
            self.overlay.hide()
        else:
            self.overlay.show(*state)

    def run(self) -> None:
        self._center()
        self.root.mainloop()

    def _center(self) -> None:
        self.root.update_idletasks()
        scale = ctk.ScalingTracker.get_window_scaling(self.root)
        width = 580
        height = min(880, int((self.root.winfo_screenheight() - 80) / scale))
        x0 = (self.root.winfo_screenwidth() - int(width * scale)) // 2
        y0 = max((self.root.winfo_screenheight() - int(height * scale)) // 2 - 20, 0)
        self.root.geometry(f"{width}x{height}+{x0}+{y0}")

    # --- the queue, the counters, the badge ------------------------------------

    def _poll(self) -> None:
        """One turn of everything the window does on its own, every 30 ms.

        The next turn is booked in `finally`: an exception in one turn used to
        mean no next turn, and with it no hotkeys and no counters for the rest
        of the session. Now it is printed and the window carries on.
        """
        if self.closed:
            return
        try:
            while True:
                try:
                    event = self.events.get_nowait()
                except queue.Empty:
                    break
                self._handle(event)
            if self.clicking and not self.clicker.running:
                self._clicker_ended_by_itself()
            if self.playing and not self.player.playing:
                self._playback_ended_by_itself()
            self._refresh_clicker_stats()
            self._refresh_capture_live()
            self._refresh_pill()
            self._refresh_badge()
            if self.tab_choice.get() == TABS[1] and time.perf_counter() - self._last_list_refresh > 3:
                self._refresh_saved_list()  # a capture copied into the folder by hand shows up too
            if time.perf_counter() - self._last_save_look > SAVE_EVERY:
                self._save_settings()
        except Exception:
            traceback.print_exc()
        finally:
            if not self.closed:
                self.root.after(POLL_MS, self._poll)

    def _handle(self, event) -> None:
        if isinstance(event, tuple):  # a key slot waiting for its key
            kind = event[0]
            if kind == "captured" and self.capturing_slot is not None:
                slot, self.capturing_slot = self.capturing_slot, None
                self.clicker_tab.slot_set(slot, event[1])
            elif kind == "capture-cancelled":
                self.cancel_key_capture()
            elif kind == "capture-refused":
                self.clicker_tab.slot_refused(event[1])
        elif event == "clicker":
            self.toggle_clicker()
        elif event == "record":
            self.toggle_recording()
        elif event == "play":
            self.toggle_playback()
        elif event == "faster":
            self.clicker_tab.set_interval(x.faster(self.clicker_tab.interval_ms))
        elif event == "slower":
            self.clicker_tab.set_interval(x.slower(self.clicker_tab.interval_ms))

    def _refresh_clicker_stats(self) -> None:
        now = time.perf_counter()
        clicks = self.clicker.clicks
        samples = self._cps_samples
        samples.append((now, clicks))
        while len(samples) > 2 and now - samples[0][0] > 1.0:
            samples.popleft()
        cps = 0.0  # stopped is zero, not the last second it clicked
        if self.clicking and len(samples) > 1 and now - samples[0][0] > 0.2:
            cps = (clicks - samples[0][1]) / (now - samples[0][0])
        elapsed = self.clicker.elapsed if (self.clicking or clicks) else 0.0
        self.clicker_tab.refresh_stats(clicks, self.clicker.keys, cps, elapsed)

    def _refresh_capture_live(self) -> None:
        if self.recording:
            self.capture_tab.record_status(
                f"● Gravando · {x.decimal(self.recorder.elapsed)} s · "
                f"{x.counts_text(self.recorder.counts)}", t.RECORD)
        if self.playing:
            rep, done, total = self.player.progress
            of = "∞" if self.capture_tab.loop else str(self.capture_tab.repeats.get())
            self.capture_tab.play_status(
                f"Repetição {rep} de {of} · evento {x.thousands(done)} de {x.thousands(total)}",
                t.PLAY, done / total if total else 0.0)

    def _refresh_pill(self) -> None:
        if self.recording:
            self.pill.set("● GRAVANDO", t.RECORD)
        elif self.playing:
            self.pill.set("▶ REPRODUZINDO", t.PLAY)
        elif self.clicking:
            self.pill.set("● CLICANDO", t.GO)
        elif self.capturing_slot is not None:
            self.pill.set("ESPERANDO TECLA", t.WARN)
        else:
            self.pill.set("PARADO", t.IDLE)

    # --- the clicker -------------------------------------------------------

    def toggle_clicker(self) -> None:
        if self.clicking:
            self.stop_clicker()
        else:
            self.start_clicker()

    def start_clicker(self) -> None:
        self.cancel_key_capture()
        self.stop_recording()  # one thing drives the input at a time
        self.stop_playback()
        tab = self.clicker_tab
        tab.apply()
        if not self.clicker.config.has_work:
            tab.show_hint("Nada para fazer: ative “Clicar com o mouse” ou defina uma tecla.", t.WARN)
            return
        if tab.background:
            target = self._target_for_start()
            if target is None:
                tab.show_hint("Defina o alvo, ou aperte F6 com o mouse sobre o ponto do jogo.", t.WARN)
                return
            self.clicker.config.target = target
        else:
            self.clicker.config.target = None
        tab.show_hint("")
        self._cps_samples.clear()
        self.clicker.start()
        self.clicking = True
        tab.set_running(True)

    def stop_clicker(self) -> None:
        if not self.clicking:
            return
        self.clicker.stop()
        self.clicking = False
        self.clicker_tab.set_running(False)

    def _clicker_ended_by_itself(self) -> None:
        self.stop_clicker()
        if self.clicker.stop_reason == "target-gone":
            self.target = None
            self.clicker_tab.show_target("Nenhum alvo definido.", t.MUTED)
            self.clicker_tab.show_hint("A janela alvo foi fechada; o clicker parou.", t.ERROR)

    def clear_clicker_settings(self) -> None:
        """Limpar: the Autoclicker tab back to its defaults, once I say yes.

        The clicker stops first, so nothing keeps running on settings that are
        no longer on the screen, and the defaults are written at once instead
        of at the next look.
        """
        if not messagebox.askyesno(
                "Limpar configuração?",
                "A velocidade, o mouse e as teclas do Autoclicker voltam ao padrão: "
                "100 ms, clique esquerdo no cursor e nenhuma tecla.\n\n"
                "A aba Captura e as capturas salvas não mudam.", parent=self.root):
            return
        self.stop_clicker()
        self.cancel_key_capture()
        self.target = None
        tab = self.clicker_tab
        tab.reset()
        tab.show_target("Nenhum alvo definido.", t.MUTED)
        if self._save_settings():
            tab.show_kept("✔ Configuração limpa: tudo voltou ao padrão.", t.OK)

    # --- keys for the slots ------------------------------------------------

    def capture_key(self, slot: int) -> None:
        """The next key pressed fills `slot`; clicking the waiting slot again gives up."""
        previous = self.capturing_slot
        self.cancel_key_capture()
        if previous == slot:
            return
        self.capturing_slot = slot
        self.clicker_tab.slot_waiting(slot)
        self.hotkeys.capture_next_key()

    def cancel_key_capture(self) -> None:
        if self.capturing_slot is None:
            return
        self.hotkeys.cancel_capture()
        self.capturing_slot = None
        self.clicker_tab.slot_waiting(None)

    # --- the background target ---------------------------------------------

    def define_target(self) -> None:
        """Three seconds to point at the game; then the window under the cursor is the target."""
        if self._countdown:
            return
        self._countdown = TARGET_COUNTDOWN
        self._tick_countdown()

    def _tick_countdown(self) -> None:
        if self._countdown > 0:
            self.clicker_tab.show_target(f"Aponte para o ponto do jogo… {self._countdown}", t.WARN)
            self._countdown -= 1
            self.root.after(1000, self._tick_countdown)
            return
        target = target_at(*winput.cursor_pos())
        if target is None:
            self.clicker_tab.show_target("Isso é o próprio AutoClicker — tente de novo.", t.ERROR)
            return
        self.target = target
        self._show_target(target)

    def _target_for_start(self):
        if self.target is not None and winput.is_window(self.target.hwnd):
            return self.target
        target = target_at(*winput.cursor_pos())
        if target is not None:
            self.target = target
            self._show_target(target)
        return target

    def _show_target(self, target) -> None:
        title = target.title if len(target.title) <= 34 else target.title[:33] + "…"
        self.clicker_tab.show_target(f"{title or '(sem título)'} · ponto ({target.x}, {target.y})", t.TEXT)

    # --- recording -----------------------------------------------------------

    def toggle_recording(self) -> None:
        if self.recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self) -> None:
        self.cancel_key_capture()
        self.stop_clicker()
        self.stop_playback()
        self.recorder.record_moves = self.capture_tab.record_moves
        self.recorder.start()
        self.hotkeys.tap = self.recorder.on_key
        self.mouse_hook.start()
        self.recording = True
        self.capture_tab.set_recording(True)
        self._show_tab(TABS[1])  # without raising the window: the game keeps the focus

    def stop_recording(self) -> None:
        if not self.recording:
            return
        self.mouse_hook.stop()
        self.hotkeys.tap = None
        self.recording = False
        capture = self.recorder.stop()
        self.capture_tab.set_recording(False)
        if capture.empty:
            # An F9 pressed twice by accident must not throw away the last capture.
            self.capture_tab.record_status(
                "Nada foi gravado" + (" — a captura anterior continua." if self.capture else "."), t.WARN)
            return
        self.capture = capture
        self.capture_origin = "gravada agora · não salva"
        self.last_capture = ""
        self.capture_tab.set_name(default_name())
        self.capture_tab.set_saved_names(self.library.names(), selected="")
        self._show_summary()

    # --- playback ----------------------------------------------------------

    def toggle_playback(self) -> None:
        if self.playing:
            self.stop_playback()
        else:
            self.start_playback()

    def start_playback(self) -> None:
        self.stop_recording()  # F10 while recording: stop it, then play what was just recorded
        self.stop_clicker()
        self.cancel_key_capture()
        if self.capture is None or self.capture.empty:
            self.capture_tab.play_status("Nada para reproduzir: grave com F9 ou escolha uma salva.", t.WARN)
            self._show_tab(TABS[1])
            return
        tab = self.capture_tab
        self.player.play(self.capture, repeats=tab.repeats.get(), speed=tab.speed_factor, loop=tab.loop)
        self.playing = True
        tab.set_playing(True)

    def stop_playback(self) -> None:
        if not self.playing:
            return
        self.player.stop()
        self.playing = False
        self.capture_tab.set_playing(False)
        self.capture_tab.play_status("Reprodução interrompida.", t.MUTED)

    def _playback_ended_by_itself(self) -> None:
        self.playing = False
        self.capture_tab.set_playing(False)
        if self.player.stop_reason == "done":
            self.capture_tab.play_status("✔ Reprodução concluída.", t.OK, 1.0)

    # --- the current capture and the CAPTURA folder --------------------------

    def _show_summary(self) -> None:
        cap = self.capture
        if cap is None:
            self.capture_tab.show_summary("")
            return
        origin = self.capture_origin[:1].upper() + self.capture_origin[1:]  # not capitalize(): it lowercases the name
        text = f"{origin} · {x.decimal(cap.duration)} s\n{x.counts_text(cap.counts(), wheels=True)}"
        warning = ""
        screen, now = tuple(cap.screen), winput.virtual_screen()
        if screen[2:] != (0, 0) and screen != now:
            warning = (f"Gravada numa tela de {screen[2]}×{screen[3]}; esta tem {now[2]}×{now[3]}. "
                       "Os cliques podem cair em outro lugar.")
        self.capture_tab.show_summary(text, warning)

    def _refresh_saved_list(self) -> None:
        self._last_list_refresh = time.perf_counter()
        self.capture_tab.set_saved_names(self.library.names())

    def save_capture(self, name: str) -> None:
        tab = self.capture_tab
        if self.capture is None or self.capture.empty:
            tab.saved_status("Nada para salvar: grave com F9 primeiro.", t.WARN)
            return
        name = name.strip() or default_name()
        try:
            try:
                saved = self.library.save(self.capture, name)
            except FileExistsError as exists:
                if not messagebox.askyesno(
                        "Substituir captura?",
                        f"Já existe uma captura chamada “{exists}” na pasta CAPTURA.\n\n"
                        "Substituir pela captura atual?", parent=self.root):
                    return
                saved = self.library.save(self.capture, name, overwrite=True)
        except (ValueError, OSError) as problem:
            tab.saved_status(f"Não deu para salvar: {problem}", t.ERROR)
            return
        tab.set_name(saved)
        tab.set_saved_names(self.library.names(), selected=saved)
        self.capture_origin = f"salva como “{saved}”"
        self.last_capture = saved
        tab.saved_status(f"✔ Salva em CAPTURA\\{saved}.json", t.OK)
        self._show_summary()

    def load_capture(self, name: str) -> None:
        tab = self.capture_tab
        try:
            capture = self.library.load(name)
        except (CaptureError, OSError, UnicodeDecodeError) as problem:
            tab.saved_status(f"Não deu para abrir “{name}”: {problem}", t.ERROR)
            self._refresh_saved_list()
            return
        self.stop_playback()
        self.capture = capture
        self.capture_origin = f"salva como “{name}”"
        self.last_capture = name
        tab.set_saved_names(self.library.names(), selected=name)
        tab.set_name(name)
        tab.saved_status(f"Carregada: {name}. F10 reproduz.", t.MUTED)
        self._show_summary()

    def import_capture(self) -> None:
        path = filedialog.askopenfilename(
            parent=self.root, title="Importar captura",
            filetypes=[("Captura do AutoClicker", "*.json"), ("Todos os arquivos", "*.*")])
        if not path:
            return
        tab = self.capture_tab
        try:
            name = self.library.import_file(path)
        except (CaptureError, OSError, UnicodeDecodeError) as problem:
            tab.saved_status(f"Não é uma captura válida: {problem}", t.ERROR)
            return
        tab.set_saved_names(self.library.names(), selected=name)
        self.load_capture(name)
        self.capture_origin = f"importada como “{name}”"
        tab.saved_status(f"✔ Importada para CAPTURA\\{name}.json", t.OK)
        self._show_summary()

    def delete_capture(self, name: str) -> None:
        tab = self.capture_tab
        if not name:
            tab.saved_status("Escolha na lista a captura que quer excluir.", t.WARN)
            return
        if not messagebox.askyesno("Excluir captura?", f"Excluir “{name}” da pasta CAPTURA?",
                                   parent=self.root):
            return
        self.library.delete(name)
        tab.set_saved_names(self.library.names())
        if self.last_capture == name:
            self.last_capture = ""
        if self.capture_origin.endswith(f"“{name}”"):
            # Still loaded, so F10 still plays it; it just is not on disk any more.
            self.capture_origin = "carregada · não salva"
            self._show_summary()
        tab.saved_status(f"Excluída: {name}.", t.MUTED)

    def open_capture_folder(self) -> None:
        self.library.folder.mkdir(parents=True, exist_ok=True)
        os.startfile(self.library.folder)

    # --- closing -------------------------------------------------------------

    def on_close(self) -> None:
        """Stop everything and let go of every key before the window goes.

        The engines' threads are daemons: without the wait, a key held at the
        moment of closing would stay down in Windows after the process is gone.
        """
        if self.closed:
            return
        self._save_settings()
        self.closed = True
        if self.recording:
            self.mouse_hook.stop()
            self.hotkeys.tap = None
            self.recorder.stop()
        self.clicker.stop(wait=0.5)
        self.player.stop(wait=0.5)
        self.hotkeys.stop()
        self.overlay.destroy()
        self.root.destroy()


def _why(problem: OSError) -> str:
    """Why config.json could not be written, in words for the window."""
    if isinstance(problem, PermissionError):
        return "o Windows não deixou escrever na pasta do programa"
    return problem.strerror or str(problem)
