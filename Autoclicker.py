import os
import queue
import tkinter as tk
from collections import deque
from tkinter import filedialog, ttk, messagebox
import time

from app.requirements import explain_and_exit

# Everything that needs a library outside the standard one is imported here,
# inside the try: v1.5 caught ImportError in main(), after the imports had
# already failed at the top of the file, so its message never showed.
try:
    from app import winput
    from app.capture import CaptureError
    from app.clicker import SEQUENCE, TOGETHER, Clicker, ClickerConfig, target_at
    from app.hooks import KeyboardHook, MouseHook, VK_F6, VK_F7, VK_F8, VK_F9, VK_F10
    from app.library import Library, default_name
    from app.player import SPEEDS, Player
    from app.recorder import Recorder
except ImportError as missing:
    explain_and_exit(missing)

class AutoClickerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoClicker TURBO para Roblox v2.5")
        self.root.geometry("480x750")
        self.root.minsize(480, 650)
        self.root.configure(bg='#2b2b2b')
        
        # Variáveis
        self.running = False
        self.interval = 0.1
        self.turbo_mode = False
        self.multi_click = 1
        self.target_mode = False

        # The clicking itself runs in the engine; the window only configures it.
        self.clicker = Clicker(ClickerConfig(interval=self.interval))
        self.cps_samples = deque()  # (time, clicks) over the last second, for the real CPS

        # The Captura tab: F9 records what I do, F10 plays it back.
        self.recorder = Recorder()
        self.mouse_hook = MouseHook(self.recorder.on_mouse)
        self.player = Player()
        self.library = Library()   # the CAPTURA folder
        self.capture = None        # the capture F10 plays
        self.capture_origin = ""   # where it came from, for the summary
        self.recording = False
        self.playing = False

        # Configurar estilo
        self.setup_styles()
        
        # Criar interface com scrollbar
        self.create_widgets()
        
        self.setup_hotkeys()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Title.TLabel', 
                       background='#2b2b2b', 
                       foreground='#00ff88',
                       font=('Segoe UI', 16, 'bold'))
        
        style.configure('Info.TLabel', 
                       background='#2b2b2b', 
                       foreground='#ffffff',
                       font=('Segoe UI', 10))
        
        style.configure('Status.TLabel',
                       background='#2b2b2b',
                       foreground='#ffaa00',
                       font=('Segoe UI', 11, 'bold'))

        style.configure('TNotebook', background='#2b2b2b', borderwidth=0)
        style.configure('TNotebook.Tab', background='#3a3a3a', foreground='#bbbbbb',
                        padding=(16, 6), font=('Segoe UI', 10, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', '#2b2b2b')],
                  foreground=[('selected', '#00ff88')])
        style.map('TCombobox', fieldbackground=[('readonly', '#2b2b2b')],
                  foreground=[('readonly', '#ffffff')], background=[('readonly', '#3a3a3a')])
        self.root.option_add('*TCombobox*Listbox.background', '#2b2b2b')
        self.root.option_add('*TCombobox*Listbox.foreground', '#ffffff')
        self.root.option_add('*TCombobox*Listbox.selectBackground', '#00aa66')

    def create_widgets(self):
        # Two tabs: the autoclicker as it was, and the capture.
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True)
        clicker_tab = tk.Frame(notebook, bg='#2b2b2b')
        capture_tab = tk.Frame(notebook, bg='#2b2b2b')
        notebook.add(clicker_tab, text="🖱️ Autoclicker")
        notebook.add(capture_tab, text="⏺ Captura")
        self.notebook = notebook
        self.create_capture_tab(capture_tab)

        # Canvas e Scrollbar para permitir scroll
        canvas = tk.Canvas(clicker_tab, bg='#2b2b2b', highlightthickness=0)
        scrollbar = ttk.Scrollbar(clicker_tab, orient="vertical", command=canvas.yview)
        
        # Frame scrollável
        scrollable_frame = tk.Frame(canvas, bg='#2b2b2b')
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas e scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Habilitar scroll com mouse wheel
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Frame principal dentro do scrollable
        main_frame = tk.Frame(scrollable_frame, bg='#2b2b2b')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Título
        title = ttk.Label(main_frame, text="⚡ AUTOCLICKER TURBO", style='Title.TLabel')
        title.pack(pady=(0, 20))
        
        # Frame de configurações
        config_frame = tk.LabelFrame(main_frame, text=" ⚙️ Configurações ", 
                                     bg='#3a3a3a', fg='#00ff88',
                                     font=('Segoe UI', 10, 'bold'),
                                     relief='groove', bd=2)
        config_frame.pack(fill='x', pady=(0, 15))
        
        # Intervalo de clique
        interval_frame = tk.Frame(config_frame, bg='#3a3a3a')
        interval_frame.pack(fill='x', padx=15, pady=10)
        
        ttk.Label(interval_frame, text="Intervalo entre cliques:", style='Info.TLabel').pack(side='left')
        
        self.interval_label = ttk.Label(interval_frame, text="100 ms", style='Status.TLabel')
        self.interval_label.pack(side='right')
        
        # Slider de intervalo
        self.interval_slider = tk.Scale(config_frame, from_=1, to=1000, 
                                       orient='horizontal',
                                       bg='#3a3a3a', fg='#ffffff',
                                       activebackground='#00ff88',
                                       troughcolor='#2b2b2b',
                                       highlightthickness=0,
                                       length=380,
                                       command=self.update_interval)
        self.interval_slider.set(100)
        self.interval_slider.pack(padx=15, pady=(0, 10))
        
        # CPS Label
        cps_frame = tk.Frame(config_frame, bg='#3a3a3a')
        cps_frame.pack(fill='x', padx=15, pady=(0, 10))
        
        ttk.Label(cps_frame, text="CPS Alvo:", style='Info.TLabel').pack(side='left')
        
        self.cps_label = ttk.Label(cps_frame, text="10.0 CPS", style='Status.TLabel')
        self.cps_label.pack(side='right')

        # The mouse click has its own switch, so the keys can run alone.
        self.mouse_var = tk.BooleanVar(value=True)
        tk.Checkbutton(config_frame, text="🖱️ Clicar com o mouse",
                       variable=self.mouse_var, command=self.update_keys_config,
                       bg='#3a3a3a', fg='#ffffff', activebackground='#3a3a3a',
                       activeforeground='#00ff88', selectcolor='#2b2b2b',
                       font=('Segoe UI', 9, 'bold')).pack(padx=15, pady=(0, 10), anchor='w')

        # Frame MODO JANELA ALVO
        target_frame = tk.LabelFrame(main_frame, text=" 🎯 MODO JANELA ALVO ", 
                                     bg='#3a3a3a', fg='#00aaff',
                                     font=('Segoe UI', 10, 'bold'),
                                     relief='groove', bd=2)
        target_frame.pack(fill='x', pady=(0, 15))
        
        # Checkbox Janela Alvo
        self.target_var = tk.BooleanVar()
        target_check = tk.Checkbutton(target_frame, 
                                      text="🖱️ Fixar em Janela e Posição Específica",
                                      variable=self.target_var,
                                      command=self.toggle_target_mode,
                                      bg='#3a3a3a', fg='#ffffff',
                                      activebackground='#3a3a3a',
                                      activeforeground='#00aaff',
                                      selectcolor='#2b2b2b',
                                      font=('Segoe UI', 9, 'bold'))
        target_check.pack(padx=15, pady=10)
        
        # Info sobre janela alvo
        info_text = ("Deixe o mouse sobre o ponto do jogo e aperte F6: os cliques\n"
                     "vão para aquela janela, naquele ponto, sem mexer no seu mouse.\n"
                     "Alguns jogos (como o Roblox) ignoram cliques em segundo plano.")
        self.target_info = ttk.Label(target_frame, text=info_text, 
                                    style='Info.TLabel', justify='left',
                                    foreground='#aaaaaa')
        self.target_info.pack(padx=15, pady=(0, 10))
        
        # Status da janela alvo
        self.target_status_label = ttk.Label(target_frame, 
                                            text="⚪ Nenhuma janela capturada", 
                                            style='Info.TLabel',
                                            foreground='#ffaa00')
        self.target_status_label.pack(padx=15, pady=(0, 10))
        
        # Frame TURBO MODE
        turbo_frame = tk.LabelFrame(main_frame, text=" 🚀 MODO TURBO ", 
                                    bg='#3a3a3a', fg='#ff3333',
                                    font=('Segoe UI', 10, 'bold'),
                                    relief='groove', bd=2)
        turbo_frame.pack(fill='x', pady=(0, 15))
        
        # Checkbox Turbo
        self.turbo_var = tk.BooleanVar()
        turbo_check = tk.Checkbutton(turbo_frame, 
                                     text="⚡ Ativar Multi-Click (cliques simultâneos)",
                                     variable=self.turbo_var,
                                     command=self.toggle_turbo,
                                     bg='#3a3a3a', fg='#ffffff',
                                     activebackground='#3a3a3a',
                                     activeforeground='#00ff88',
                                     selectcolor='#2b2b2b',
                                     font=('Segoe UI', 9))
        turbo_check.pack(padx=15, pady=10)
        
        # Multi-click slider
        multi_frame = tk.Frame(turbo_frame, bg='#3a3a3a')
        multi_frame.pack(fill='x', padx=15, pady=(0, 10))
        
        ttk.Label(multi_frame, text="Cliques por ciclo:", style='Info.TLabel').pack(side='left')
        
        self.multi_label = ttk.Label(multi_frame, text="1x", style='Status.TLabel')
        self.multi_label.pack(side='right')
        
        self.multi_slider = tk.Scale(turbo_frame, from_=1, to=10, 
                                     orient='horizontal',
                                     bg='#3a3a3a', fg='#ffffff',
                                     activebackground='#ff3333',
                                     troughcolor='#2b2b2b',
                                     highlightthickness=0,
                                     length=380,
                                     command=self.update_multi_click,
                                     state='disabled')
        self.multi_slider.set(1)
        self.multi_slider.pack(padx=15, pady=(0, 10))

        self.create_keyboard_panel(main_frame)

        # Frame de controles
        control_frame = tk.LabelFrame(main_frame, text=" 🎮 Controles ", 
                                      bg='#3a3a3a', fg='#00ff88',
                                      font=('Segoe UI', 10, 'bold'),
                                      relief='groove', bd=2)
        control_frame.pack(fill='x', pady=(0, 15))
        
        # Botão Start/Stop
        self.start_button = tk.Button(control_frame, 
                                      text="▶ INICIAR (F6)",
                                      command=self.toggle_clicking,
                                      font=('Segoe UI', 12, 'bold'),
                                      bg='#00aa00', fg='#ffffff',
                                      activebackground='#00ff00',
                                      relief='raised', bd=3,
                                      cursor='hand2',
                                      height=2)
        self.start_button.pack(fill='x', padx=15, pady=15)
        
        # Frame de estatísticas
        stats_frame = tk.LabelFrame(main_frame, text=" 📊 Estatísticas ", 
                                    bg='#3a3a3a', fg='#00ff88',
                                    font=('Segoe UI', 10, 'bold'),
                                    relief='groove', bd=2)
        stats_frame.pack(fill='x', pady=(0, 15))
        
        # Contador de cliques
        clicks_frame = tk.Frame(stats_frame, bg='#3a3a3a')
        clicks_frame.pack(fill='x', padx=15, pady=10)
        
        ttk.Label(clicks_frame, text="Total de cliques:", style='Info.TLabel').pack(side='left')
        
        self.clicks_label = ttk.Label(clicks_frame, text="0", style='Status.TLabel')
        self.clicks_label.pack(side='right')

        keys_frame = tk.Frame(stats_frame, bg='#3a3a3a')
        keys_frame.pack(fill='x', padx=15, pady=(0, 10))
        ttk.Label(keys_frame, text="Teclas apertadas:", style='Info.TLabel').pack(side='left')
        self.keys_label = ttk.Label(keys_frame, text="0", style='Status.TLabel')
        self.keys_label.pack(side='right')
        self.shown_keys = 0

        # CPS Real
        real_cps_frame = tk.Frame(stats_frame, bg='#3a3a3a')
        real_cps_frame.pack(fill='x', padx=15, pady=(0, 10))
        
        ttk.Label(real_cps_frame, text="CPS Real:", style='Info.TLabel').pack(side='left')
        
        self.real_cps_label = ttk.Label(real_cps_frame, text="0.0 CPS", style='Status.TLabel')
        self.real_cps_label.pack(side='right')
        
        # Status
        status_frame = tk.Frame(stats_frame, bg='#3a3a3a')
        status_frame.pack(fill='x', padx=15, pady=(0, 10))
        
        ttk.Label(status_frame, text="Status:", style='Info.TLabel').pack(side='left')
        
        self.status_label = ttk.Label(status_frame, text="● PARADO", style='Status.TLabel')
        self.status_label.pack(side='right')
        
        # Tempo ativo
        time_frame = tk.Frame(stats_frame, bg='#3a3a3a')
        time_frame.pack(fill='x', padx=15, pady=(0, 15))
        
        ttk.Label(time_frame, text="Tempo ativo:", style='Info.TLabel').pack(side='left')
        
        self.time_label = ttk.Label(time_frame, text="00:00:00", style='Status.TLabel')
        self.time_label.pack(side='right')
        
        # Frame de atalhos
        hotkey_frame = tk.LabelFrame(main_frame, text=" ⌨️ Atalhos ", 
                                     bg='#3a3a3a', fg='#00ff88',
                                     font=('Segoe UI', 10, 'bold'),
                                     relief='groove', bd=2)
        hotkey_frame.pack(fill='x', pady=(0, 10))
        
        hotkeys_text = "F6 - Iniciar/Parar  |  F7 - Mais rápido  |  F8 - Mais lento"
        ttk.Label(hotkey_frame, text=hotkeys_text,
                 style='Info.TLabel', justify='center').pack(padx=15, pady=10)

    KEY_SLOTS = 10
    EMPTY_SLOT = "clique e aperte a tecla"

    def create_keyboard_panel(self, parent):
        """Which keys the clicker presses, how many of them, and how they go with the click."""
        frame = tk.LabelFrame(parent, text=" ⌨️ TECLADO ", bg='#3a3a3a', fg='#ffcc00',
                              font=('Segoe UI', 10, 'bold'), relief='groove', bd=2)
        frame.pack(fill='x', pady=(0, 15))
        check = dict(bg='#3a3a3a', fg='#ffffff', activebackground='#3a3a3a',
                     activeforeground='#ffcc00', selectcolor='#2b2b2b')
        spin = dict(width=6, bg='#2b2b2b', fg='#ffffff', buttonbackground='#3a3a3a',
                    readonlybackground='#2b2b2b', insertbackground='#ffffff',
                    font=('Segoe UI', 10), justify='center')

        self.keys_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="⌨️ Apertar teclas", variable=self.keys_var,
                       command=self.update_keys_config, font=('Segoe UI', 9, 'bold'),
                       **check).pack(padx=15, pady=10, anchor='w')

        count_row = tk.Frame(frame, bg='#3a3a3a')
        count_row.pack(fill='x', padx=15, pady=(0, 8))
        ttk.Label(count_row, text="Quantas teclas:", style='Info.TLabel').pack(side='left')
        self.key_count_var = tk.IntVar(value=1)
        tk.Spinbox(count_row, from_=1, to=self.KEY_SLOTS, textvariable=self.key_count_var,
                   state='readonly', command=self.update_key_slots, **spin).pack(side='right')

        # One button per slot: click it, then press the key you want there.
        slots = tk.Frame(frame, bg='#3a3a3a')
        slots.pack(fill='x', padx=15)
        self.slot_keys = [None] * self.KEY_SLOTS
        self.slot_rows, self.slot_buttons = [], []
        self.capturing_slot = None
        for i in range(self.KEY_SLOTS):
            row = tk.Frame(slots, bg='#3a3a3a')
            ttk.Label(row, text=f"Tecla {i + 1}:", style='Info.TLabel').pack(side='left')
            button = tk.Button(row, text=self.EMPTY_SLOT, width=26, bg='#2b2b2b', fg='#ffffff',
                               activebackground='#555555', activeforeground='#ffffff',
                               relief='groove', cursor='hand2', font=('Segoe UI', 9, 'bold'),
                               command=lambda i=i: self.capture_slot(i))
            button.pack(side='right')
            self.slot_rows.append(row)
            self.slot_buttons.append(button)
        self.capture_hint = ttk.Label(frame, text="", style='Info.TLabel', foreground='#ffaa00',
                                      background='#3a3a3a')
        self.capture_hint.pack(padx=15, pady=(4, 0), anchor='w')

        mode_row = tk.Frame(frame, bg='#3a3a3a')
        mode_row.pack(fill='x', padx=15, pady=8)
        ttk.Label(mode_row, text="Como apertar:", style='Info.TLabel').pack(side='left')
        self.key_mode_var = tk.StringVar(value=SEQUENCE)
        for text, value in (("Em sequência", SEQUENCE), ("Junto com o clique", TOGETHER)):
            tk.Radiobutton(mode_row, text=text, value=value, variable=self.key_mode_var,
                           command=self.update_keys_config, font=('Segoe UI', 9),
                           **check).pack(side='left', padx=(8, 0))

        self.key_hold_var = tk.StringVar(value="50")
        self.key_gap_var = tk.StringVar(value="50")
        rows = (("Tempo pressionada (ms):", self.key_hold_var),
                ("Intervalo entre teclas (ms):", self.key_gap_var))
        self.key_spinboxes = []
        for label, var in rows:
            row = tk.Frame(frame, bg='#3a3a3a')
            row.pack(fill='x', padx=15, pady=(0, 8))
            ttk.Label(row, text=label, style='Info.TLabel').pack(side='left')
            box = tk.Spinbox(row, from_=0, to=5000, increment=10, textvariable=var,
                             command=self.update_keys_config, **spin)
            box.pack(side='right')
            box.bind('<KeyRelease>', lambda e: self.update_keys_config())
            self.key_spinboxes.append(box)

        info = ("Em sequência: clica e depois aperta cada tecla, uma após a outra.\n"
                "Junto com o clique: segura as teclas enquanto clica (ex.: Shift + clique).\n"
                "Sem o mouse, as teclas vão sozinhas.")
        ttk.Label(frame, text=info, style='Info.TLabel', justify='left',
                  foreground='#aaaaaa').pack(padx=15, pady=(0, 10), anchor='w')
        self.update_key_slots()

    def update_key_slots(self):
        count = self.key_count_var.get()
        for i, row in enumerate(self.slot_rows):
            if i < count:
                row.pack(fill='x', pady=2)
            else:
                row.pack_forget()
        self.update_keys_config()

    def capture_slot(self, i):
        """Wait for the next key; a second click on a slot gives up."""
        previous = self.capturing_slot
        if previous is not None:
            self.end_capture()
            if previous == i:
                return
        self.capturing_slot = i
        self.slot_buttons[i].config(text="aperte a tecla… (Esc cancela)", bg='#665500')
        self.capture_hint.config(text="")
        self.hotkeys.capture_next_key()

    def end_capture(self):
        self.hotkeys.cancel_capture()
        i, self.capturing_slot = self.capturing_slot, None
        if i is not None:
            self.refresh_slot(i)

    def refresh_slot(self, i):
        key = self.slot_keys[i]
        self.slot_buttons[i].config(text=key.name if key else self.EMPTY_SLOT,
                                    bg='#004d33' if key else '#2b2b2b')

    def on_key_captured(self, key):
        i, self.capturing_slot = self.capturing_slot, None
        if i is None:
            return
        self.slot_keys[i] = key
        self.capture_hint.config(text="")
        self.refresh_slot(i)
        self.update_keys_config()

    @staticmethod
    def read_ms(var, default):
        """A number of milliseconds from a box I can type in, kept between 0 and 5000."""
        try:
            return min(max(int(float(var.get())), 0), 5000)
        except (ValueError, tk.TclError):
            return default

    def update_keys_config(self):
        """Hand the keyboard settings to the engine; a running clicker picks them up next cycle."""
        cfg = self.clicker.config
        cfg.mouse_enabled = self.mouse_var.get()
        cfg.keys_enabled = self.keys_var.get()
        count = self.key_count_var.get()
        cfg.keys = tuple(k for k in self.slot_keys[:count] if k is not None)
        cfg.key_mode = self.key_mode_var.get()
        cfg.key_hold = self.read_ms(self.key_hold_var, 50) / 1000
        cfg.key_gap = self.read_ms(self.key_gap_var, 50) / 1000
        # The gap only means something between keys of a sequence.
        self.key_spinboxes[1].config(state='normal' if cfg.key_mode == SEQUENCE else 'disabled')

    def toggle_target_mode(self):
        """Ativa/desativa modo janela alvo"""
        self.target_mode = self.target_var.get()
        if not self.target_mode:
            self.target_status_label.config(text="⚪ Nenhuma janela capturada", foreground='#ffaa00')

    def capture_target(self):
        """The window under the cursor becomes the target, at the point the cursor is on.

        Pressing F6 with the mouse over the game is how this is meant to be
        used. With the mouse over the autoclicker itself — clicking INICIAR —
        there is nothing to aim at, and I say so instead of aiming at myself.
        """
        target = target_at(*winput.cursor_pos())
        if target is None:
            self.target_status_label.config(
                text="⚠ Deixe o mouse sobre o ponto do jogo e aperte F6\n"
                     "(o alvo não pode ser o próprio AutoClicker).", foreground='#ff5555')
            return None
        title = target.title if len(target.title) <= 40 else target.title[:39] + "…"
        self.target_status_label.config(
            text=f"🎯 Janela: {title or '(sem título)'}\n📍 Ponto ({target.x}, {target.y}) dentro dela",
            foreground='#00ff00')
        return target
        
    def update_interval(self, value):
        """Atualiza o intervalo de clique"""
        interval_ms = int(float(value))
        self.interval = interval_ms / 1000.0
        self.clicker.config.interval = self.interval
        self.clicker.config.clicks_per_cycle = self.multi_click if self.turbo_mode else 1
        self.interval_label.config(text=f"{interval_ms} ms")
        
        cps = 1000.0 / interval_ms if interval_ms > 0 else 1000
        if self.turbo_mode:
            cps *= self.multi_click
        self.cps_label.config(text=f"{cps:.1f} CPS")
        
    def update_multi_click(self, value):
        """Atualiza quantidade de cliques simultâneos"""
        self.multi_click = int(float(value))
        self.multi_label.config(text=f"{self.multi_click}x")
        self.update_interval(self.interval_slider.get())
        
    def toggle_turbo(self):
        """Ativa/desativa modo turbo"""
        self.turbo_mode = self.turbo_var.get()
        if self.turbo_mode:
            self.multi_slider.config(state='normal')
        else:
            self.multi_slider.config(state='disabled')
            self.multi_slider.set(1)
        self.update_interval(self.interval_slider.get())
        
    def toggle_clicking(self):
        """Inicia ou para o autoclicker"""
        if not self.running:
            self.start_clicking()
        else:
            self.stop_clicking()
            
    def start_clicking(self):
        """Inicia o autoclicker"""
        if self.capturing_slot is not None:
            self.end_capture()
        self.stop_recording()  # one thing drives the input at a time
        self.stop_playback()
        self.update_keys_config()
        if not self.clicker.config.has_work:
            self.status_label.config(text="● NADA PARA FAZER", foreground='#ff5555')
            self.capture_hint.config(text="Ative 'Clicar com o mouse' ou defina uma tecla.")
            return
        # Se modo janela alvo estiver ativo, captura a janela
        if self.target_mode:
            target = self.capture_target()
            if target is None:
                return
            self.clicker.config.target = target
        else:
            self.clicker.config.target = None

        self.running = True
        self.cps_samples.clear()
        self.clicker.start()

        self.start_button.config(text="⏹ PARAR (F6)", bg='#aa0000', activebackground='#ff0000')
        self.status_label.config(text="● ATIVO", foreground='#00ff00')

    def stop_clicking(self):
        """Para o autoclicker"""
        self.running = False
        self.clicker.stop()

        self.start_button.config(text="▶ INICIAR (F6)", bg='#00aa00', activebackground='#00ff00')
        self.status_label.config(text="● PARADO", foreground='#ffaa00')

    @property
    def click_count(self):
        return self.clicker.clicks

    def refresh_stats(self):
        """Clicks, clicks per second and time, read from the engine in Tk's own thread.

        v1.5 had two threads calling Tk once a second for this; they are what
        spilled RuntimeErrors when the window closed while clicking.
        """
        now = time.perf_counter()
        clicks = self.clicker.clicks
        samples = self.cps_samples
        samples.append((now, clicks))
        while len(samples) > 2 and now - samples[0][0] > 1.0:
            samples.popleft()
        if self.running and len(samples) > 1 and now - samples[0][0] > 0.2:
            cps = (clicks - samples[0][1]) / (now - samples[0][0])
        else:
            cps = 0.0  # stopped is zero, not the last second it clicked
        self.clicks_label.config(text=str(clicks))
        self.real_cps_label.config(text=f"{cps:.1f} CPS".replace(".", ","))
        elapsed = int(self.clicker.elapsed) if self.running or clicks else 0
        self.time_label.config(text=f"{elapsed // 3600:02d}:{elapsed % 3600 // 60:02d}:{elapsed % 60:02d}")

    def on_close(self):
        """Closing the window stops everything and lets go of every key first.

        A key the clicker or the player is holding would otherwise stay down in
        Windows after the process is gone, until I pressed it myself.
        """
        if self.recording:
            self.mouse_hook.stop()
            self.hotkeys.tap = None
            self.recorder.stop()
        self.clicker.stop(wait=0.5)
        self.player.stop(wait=0.5)
        self.hotkeys.stop()
        self.root.destroy()

    # --- Captura -------------------------------------------------------------

    def create_capture_tab(self, parent):
        """F9 records everything I do, F10 plays it back."""
        frame_style = dict(bg='#3a3a3a', font=('Segoe UI', 10, 'bold'), relief='groove', bd=2)
        check = dict(bg='#3a3a3a', fg='#ffffff', activebackground='#3a3a3a',
                     activeforeground='#00ff88', selectcolor='#2b2b2b', font=('Segoe UI', 9))
        main = tk.Frame(parent, bg='#2b2b2b')
        main.pack(fill='both', expand=True, padx=20, pady=20)
        ttk.Label(main, text="⏺ CAPTURA", style='Title.TLabel').pack(pady=(0, 15))

        rec = tk.LabelFrame(main, text=" ⏺ GRAVAÇÃO ", fg='#ff5555', **frame_style)
        rec.pack(fill='x', pady=(0, 15))
        self.record_button = tk.Button(rec, text="⏺ GRAVAR (F9)", command=self.toggle_recording,
                                       font=('Segoe UI', 12, 'bold'), bg='#aa2222', fg='#ffffff',
                                       activebackground='#dd3333', relief='raised', bd=3,
                                       cursor='hand2', height=2)
        self.record_button.pack(fill='x', padx=15, pady=(15, 8))
        self.record_moves_var = tk.BooleanVar(value=True)
        tk.Checkbutton(rec, text="Gravar o movimento do mouse (não só os cliques)",
                       variable=self.record_moves_var, **check).pack(padx=15, anchor='w')
        self.record_status = ttk.Label(rec, text="● Pronto para gravar", style='Info.TLabel',
                                       background='#3a3a3a', foreground='#aaaaaa')
        self.record_status.pack(padx=15, pady=(6, 12), anchor='w')

        play = tk.LabelFrame(main, text=" ▶ REPRODUÇÃO ", fg='#00aaff', **frame_style)
        play.pack(fill='x', pady=(0, 15))
        self.play_button = tk.Button(play, text="▶ REPRODUZIR (F10)", command=self.toggle_playback,
                                     font=('Segoe UI', 12, 'bold'), bg='#0066aa', fg='#ffffff',
                                     activebackground='#0088dd', relief='raised', bd=3,
                                     cursor='hand2', height=2)
        self.play_button.pack(fill='x', padx=15, pady=(15, 8))
        row = tk.Frame(play, bg='#3a3a3a')
        row.pack(fill='x', padx=15, pady=4)
        ttk.Label(row, text="Repetições:", style='Info.TLabel').pack(side='left')
        self.repeat_var = tk.StringVar(value="1")
        tk.Spinbox(row, from_=1, to=9999, textvariable=self.repeat_var, width=6, bg='#2b2b2b',
                   fg='#ffffff', buttonbackground='#3a3a3a', insertbackground='#ffffff',
                   font=('Segoe UI', 10), justify='center').pack(side='left', padx=(8, 12))
        self.loop_var = tk.BooleanVar(value=False)
        tk.Checkbutton(row, text="Repetir sem parar", variable=self.loop_var, **check).pack(side='left')
        row = tk.Frame(play, bg='#3a3a3a')
        row.pack(fill='x', padx=15, pady=4)
        ttk.Label(row, text="Velocidade:", style='Info.TLabel').pack(side='left')
        self.speed_var = tk.DoubleVar(value=1.0)
        for speed in SPEEDS:
            label = f"{speed:g}x".replace(".", ",")
            tk.Radiobutton(row, text=label, value=speed, variable=self.speed_var,
                           **check).pack(side='left', padx=(6, 0))
        self.play_status = ttk.Label(play, text="", style='Info.TLabel', background='#3a3a3a',
                                     foreground='#aaaaaa')
        self.play_status.pack(padx=15, pady=(6, 12), anchor='w')

        current = tk.LabelFrame(main, text=" 📄 CAPTURA ATUAL ", fg='#ffcc00', **frame_style)
        current.pack(fill='x', pady=(0, 15))
        self.capture_summary = ttk.Label(current, text="Nenhuma captura ainda — aperte F9.",
                                         style='Info.TLabel', background='#3a3a3a',
                                         justify='left', wraplength=400)
        self.capture_summary.pack(padx=15, pady=12, anchor='w')

        saved = tk.LabelFrame(main, text=" 💾 CAPTURAS SALVAS (pasta CAPTURA) ", fg='#00ff88',
                              **frame_style)
        saved.pack(fill='x', pady=(0, 15))
        button = dict(font=('Segoe UI', 9, 'bold'), bg='#2b2b2b', fg='#ffffff',
                      activebackground='#555555', activeforeground='#ffffff',
                      relief='groove', cursor='hand2')
        row = tk.Frame(saved, bg='#3a3a3a')
        row.pack(fill='x', padx=15, pady=(12, 6))
        ttk.Label(row, text="Nome:", style='Info.TLabel').pack(side='left')
        self.capture_name_var = tk.StringVar()
        tk.Entry(row, textvariable=self.capture_name_var, bg='#2b2b2b', fg='#ffffff',
                 insertbackground='#ffffff', font=('Segoe UI', 10)).pack(
            side='left', fill='x', expand=True, padx=8)
        tk.Button(row, text="💾 Salvar", command=self.save_capture, **button).pack(side='right')
        row = tk.Frame(saved, bg='#3a3a3a')
        row.pack(fill='x', padx=15, pady=6)
        ttk.Label(row, text="Salvas:", style='Info.TLabel').pack(side='left')
        self.saved_var = tk.StringVar()
        self.saved_box = ttk.Combobox(row, textvariable=self.saved_var, state='readonly',
                                      postcommand=self.refresh_saved_list,
                                      font=('Segoe UI', 10))
        self.saved_box.pack(side='left', fill='x', expand=True, padx=8)
        self.saved_box.bind('<<ComboboxSelected>>', lambda e: self.load_saved_capture())
        row = tk.Frame(saved, bg='#3a3a3a')
        row.pack(fill='x', padx=15, pady=(6, 6))
        tk.Button(row, text="📂 Importar…", command=self.import_capture, **button).pack(
            side='left', expand=True, fill='x')
        tk.Button(row, text="🗑 Excluir", command=self.delete_saved_capture, **button).pack(
            side='left', expand=True, fill='x', padx=6)
        tk.Button(row, text="📁 Abrir pasta", command=self.open_capture_folder, **button).pack(
            side='left', expand=True, fill='x')
        self.saved_status = ttk.Label(saved, text="", style='Info.TLabel', background='#3a3a3a',
                                      foreground='#aaaaaa', wraplength=400, justify='left')
        self.saved_status.pack(padx=15, pady=(0, 10), anchor='w')
        self.refresh_saved_list()

        info = ("F9 começa e termina a gravação; F10 reproduz e para.\n"
                "F10 durante a gravação termina a gravação e já reproduz.\n"
                "Nada do que você fizer na janela do AutoClicker é gravado.")
        ttk.Label(main, text=info, style='Info.TLabel', foreground='#aaaaaa',
                  justify='left').pack(anchor='w')

    def toggle_recording(self):
        if self.recording:
            self.stop_recording()
        else:
            self.start_recording()

    def start_recording(self):
        if self.capturing_slot is not None:
            self.end_capture()
        if self.running:
            self.stop_clicking()
        self.stop_playback()
        self.recorder.record_moves = self.record_moves_var.get()
        self.recorder.start()
        self.hotkeys.tap = self.recorder.on_key
        self.mouse_hook.start()
        self.recording = True
        self.record_button.config(text="⏹ PARAR GRAVAÇÃO (F9)", bg='#ff3333')
        self.notebook.select(1)

    def stop_recording(self):
        if not self.recording:
            return
        self.mouse_hook.stop()
        self.hotkeys.tap = None
        self.recording = False
        capture = self.recorder.stop()
        self.record_button.config(text="⏺ GRAVAR (F9)", bg='#aa2222')
        if capture.empty:
            # An F9 pressed twice by accident must not throw away the last capture.
            self.record_status.config(
                text="● Nada foi gravado" + (" — a captura anterior continua." if self.capture else "."),
                foreground='#ffaa00')
            return
        self.capture = capture
        self.capture_origin = "gravada agora · não salva"
        self.capture_name_var.set(default_name())
        self.saved_var.set("")
        self.record_status.config(text="● Pronto para gravar", foreground='#aaaaaa')
        self.show_capture_summary()

    # --- the CAPTURA folder -----------------------------------------------

    def refresh_saved_list(self):
        """Read the folder again, so captures copied into it by hand show up too."""
        self.saved_box.config(values=self.library.names())

    def save_capture(self):
        if self.capture is None or self.capture.empty:
            self.saved_status.config(text="Nada para salvar: grave com F9 primeiro.",
                                     foreground='#ff5555')
            return
        name = self.capture_name_var.get().strip() or default_name()
        try:
            try:
                saved = self.library.save(self.capture, name)
            except FileExistsError as exists:
                if not messagebox.askyesno(
                        "Substituir captura?",
                        f"Já existe uma captura chamada \"{exists}\" na pasta CAPTURA.\n\n"
                        "Substituir pela captura atual?", parent=self.root):
                    return
                saved = self.library.save(self.capture, name, overwrite=True)
        except (ValueError, OSError) as problem:
            self.saved_status.config(text=f"Não deu para salvar: {problem}", foreground='#ff5555')
            return
        self.capture_name_var.set(saved)
        self.refresh_saved_list()
        self.saved_var.set(saved)
        self.capture_origin = f"salva como \"{saved}\""
        self.saved_status.config(text=f"✔ Salva em CAPTURA\\{saved}.json", foreground='#00ff88')
        self.show_capture_summary()

    def load_saved_capture(self):
        name = self.saved_var.get()
        if not name:
            return
        try:
            capture = self.library.load(name)
        except (CaptureError, OSError) as problem:
            self.saved_status.config(text=f"Não deu para abrir \"{name}\": {problem}",
                                     foreground='#ff5555')
            return
        self.stop_playback()
        self.capture = capture
        self.capture_origin = f"salva como \"{name}\""
        self.capture_name_var.set(name)
        self.saved_status.config(text=f"Carregada: {name}. F10 reproduz.", foreground='#aaaaaa')
        self.show_capture_summary()

    def import_capture(self):
        """Bring a capture file in from anywhere: it is checked, then copied into CAPTURA."""
        path = filedialog.askopenfilename(
            parent=self.root, title="Importar captura",
            filetypes=[("Captura do AutoClicker", "*.json"), ("Todos os arquivos", "*.*")])
        if not path:
            return
        try:
            name = self.library.import_file(path)
        except (CaptureError, OSError, UnicodeDecodeError) as problem:
            self.saved_status.config(text=f"Não é uma captura válida: {problem}",
                                     foreground='#ff5555')
            return
        self.refresh_saved_list()
        self.saved_var.set(name)
        self.load_saved_capture()
        self.capture_origin = f"importada como \"{name}\""
        self.saved_status.config(text=f"✔ Importada para CAPTURA\\{name}.json", foreground='#00ff88')
        self.show_capture_summary()

    def delete_saved_capture(self):
        name = self.saved_var.get()
        if not name:
            self.saved_status.config(text="Escolha na lista a captura que quer excluir.",
                                     foreground='#ffaa00')
            return
        if not messagebox.askyesno("Excluir captura?",
                                   f"Excluir \"{name}\" da pasta CAPTURA?", parent=self.root):
            return
        self.library.delete(name)
        self.saved_var.set("")
        self.refresh_saved_list()
        if self.capture_origin.endswith(f"\"{name}\""):
            # It stays loaded, so F10 still plays it; it just is not on disk any more.
            self.capture_origin = "carregada · não salva"
            self.show_capture_summary()
        self.saved_status.config(text=f"Excluída: {name}.", foreground='#aaaaaa')

    def open_capture_folder(self):
        self.library.folder.mkdir(parents=True, exist_ok=True)
        os.startfile(self.library.folder)

    def toggle_playback(self):
        if self.playing:
            self.stop_playback()
        else:
            self.start_playback()

    def start_playback(self):
        self.stop_recording()  # F10 while recording: stop, then play what was just recorded
        if self.running:
            self.stop_clicking()
        if self.capture is None or self.capture.empty:
            self.play_status.config(text="Nada para reproduzir: grave com F9 primeiro.",
                                    foreground='#ff5555')
            return
        try:
            repeats = min(max(int(self.repeat_var.get()), 1), 9999)
        except ValueError:
            repeats = 1
        self.player.play(self.capture, repeats=repeats, speed=self.speed_var.get(),
                         loop=self.loop_var.get())
        self.playing = True
        self.play_button.config(text="⏹ PARAR (F10)", bg='#0099ff')

    def stop_playback(self):
        if not self.playing:
            return
        self.player.stop()
        self.playing = False
        self.play_button.config(text="▶ REPRODUZIR (F10)", bg='#0066aa')

    def show_capture_summary(self):
        cap = self.capture
        if cap is None:
            self.capture_summary.config(text="Nenhuma captura ainda — aperte F9.")
            return
        seconds = f"{cap.duration:.1f}".replace(".", ",")
        origin = self.capture_origin[:1].upper() + self.capture_origin[1:]  # not capitalize(): it lowercases the name
        text = f"{origin} · {seconds} s\n{self.count_text(cap.counts(), wheels=True)}"
        screen = tuple(cap.screen)
        now = winput.virtual_screen()
        if screen[2:] != (0, 0) and screen != now:
            text += (f"\n⚠ Gravada numa tela de {screen[2]}×{screen[3]}; esta tem "
                     f"{now[2]}×{now[3]}. Os cliques podem cair em outro lugar.")
        self.capture_summary.config(text=text)

    @staticmethod
    def count_text(c, wheels=False):
        """'1 clique · 3 teclas · 0 movimentos', with the plural where it belongs."""
        def n(count, one, many):
            return f"{count} {one if count == 1 else many}"
        parts = [n(c['clicks'], "clique", "cliques"), n(c['keys'], "tecla", "teclas"),
                 n(c['moves'], "movimento", "movimentos")]
        if wheels:
            parts.append(n(c['wheels'], "giro da roda", "giros da roda"))
        return " · ".join(parts)

    def refresh_capture_tab(self):
        """The live part of the Captura tab, every time the queue is polled."""
        if self.recording:
            seconds = f"{self.recorder.elapsed:.1f}".replace(".", ",")
            self.record_status.config(
                text=f"● GRAVANDO {seconds} s — {self.count_text(self.recorder.counts)}",
                foreground='#ff5555')
        if self.playing:
            rep, done, total = self.player.progress
            of = "∞" if self.loop_var.get() else self.repeat_var.get()
            self.play_status.config(text=f"▶ Repetição {rep} de {of} · evento {done} de {total}",
                                    foreground='#00aaff')
            if not self.player.playing:  # it reached its end by itself
                self.stop_playback()
                if self.player.stop_reason == "done":
                    self.play_status.config(text="✔ Reprodução concluída.", foreground='#00ff88')

    def setup_hotkeys(self):
        """F6 to F10 come in through the keyboard hook and wait in a queue.

        The hook runs on its own thread and must not touch Tk, so it only
        posts an action; I take it off the queue here, in Tk's thread. F7 and
        F8 keep repeating while held; F6, F9 and F10 toggle once per press.
        """
        self.hotkey_queue = queue.SimpleQueue()
        self.hotkeys = KeyboardHook(
            self.hotkey_queue.put,
            {VK_F6: "toggle", VK_F7: "faster", VK_F8: "slower",
             VK_F9: "record", VK_F10: "play"},
            repeating=(VK_F7, VK_F8),
        )
        self.hotkeys.start()
        self.root.after(30, self.poll_hotkeys)

    def poll_hotkeys(self):
        while True:
            try:
                action = self.hotkey_queue.get_nowait()
            except queue.Empty:
                break
            if isinstance(action, tuple):  # a key slot waiting for its key
                kind = action[0]
                if kind == "captured":
                    self.on_key_captured(action[1])
                elif kind == "capture-cancelled":
                    self.end_capture()
                elif kind == "capture-refused":
                    self.capture_hint.config(
                        text=f"{action[1]} é atalho do app — escolha outra tecla")
            elif action == "toggle":
                self.toggle_clicking()
            elif action == "record":
                self.toggle_recording()
            elif action == "play":
                self.toggle_playback()
            elif action == "faster":
                self.interval_slider.set(max(1, self.interval_slider.get() - 10))
            elif action == "slower":
                self.interval_slider.set(min(1000, self.interval_slider.get() + 10))
        if self.clicker.keys != self.shown_keys:
            self.shown_keys = self.clicker.keys
            self.keys_label.config(text=str(self.shown_keys))
        # A run can end by itself, when its target window closes.
        if self.running and not self.clicker.running:
            self.stop_clicking()
            if self.clicker.stop_reason == "target-gone":
                self.status_label.config(text="● JANELA ALVO FECHADA", foreground='#ff5555')
        self.refresh_capture_tab()
        self.refresh_stats()
        self.root.after(30, self.poll_hotkeys)

def main():
    # Physical pixels everywhere, before the first window exists. pyautogui
    # used to do this as a side effect of being imported.
    winput.make_dpi_aware()
    try:
        root = tk.Tk()
        app = AutoClickerGUI(root)
        
        # Centralizar janela na tela
        root.update_idletasks()
        width = 480
        height = 750
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        root.geometry(f'{width}x{height}+{x}+{y}')
        
        root.mainloop()

    except Exception as e:
        messagebox.showerror("Erro", f"Erro inesperado: {e}")

if __name__ == "__main__":
    main()