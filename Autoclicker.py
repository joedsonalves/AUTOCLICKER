import queue
import tkinter as tk
from tkinter import ttk, messagebox
import pyautogui
import threading
import time
from pynput.mouse import Button, Controller

from app.hooks import KeyboardHook, VK_F6, VK_F7, VK_F8
import win32gui
import win32con
import win32api

class AutoClickerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("AutoClicker TURBO para Roblox v2.5")
        self.root.geometry("480x750")
        self.root.minsize(480, 650)
        self.root.configure(bg='#2b2b2b')
        
        # Variáveis
        self.running = False
        self.click_count = 0
        self.interval = 0.1
        self.turbo_mode = False
        self.multi_click = 1
        self.target_mode = False
        self.target_window = None
        self.target_position = None
        
        # Usa pynput mouse controller
        self.mouse = Controller()
        
        # Desabilitar failsafe do pyautogui
        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0
        
        # Configurar estilo
        self.setup_styles()
        
        # Criar interface com scrollbar
        self.create_widgets()
        
        self.setup_hotkeys()
        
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
        
    def create_widgets(self):
        # Canvas e Scrollbar para permitir scroll
        canvas = tk.Canvas(self.root, bg='#2b2b2b', highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        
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
        info_text = "Quando ativado: ao iniciar (F6), captura a janela\ne posição do mouse. Cliques ocorrem apenas lá,\nliberando seu mouse para outras tarefas!"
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
        
    def toggle_target_mode(self):
        """Ativa/desativa modo janela alvo"""
        self.target_mode = self.target_var.get()
        if not self.target_mode:
            self.target_window = None
            self.target_position = None
            self.target_status_label.config(text="⚪ Nenhuma janela capturada")
        
    def capture_target(self):
        """Captura a janela ativa e posição do mouse"""
        try:
            # Captura posição do mouse
            self.target_position = pyautogui.position()
            
            # Captura janela ativa
            hwnd = win32gui.GetForegroundWindow()
            if hwnd:
                self.target_window = hwnd
                window_title = win32gui.GetWindowText(hwnd)
                
                # Atualiza status
                status_text = f"🎯 Janela: {window_title[:30]}...\n📍 Posição: ({self.target_position.x}, {self.target_position.y})"
                self.target_status_label.config(
                    text=status_text,
                    foreground='#00ff00'
                )
                return True
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao capturar janela: {e}")
            return False
        return False
        
    def update_interval(self, value):
        """Atualiza o intervalo de clique"""
        interval_ms = int(float(value))
        self.interval = interval_ms / 1000.0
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
        # Se modo janela alvo estiver ativo, captura a janela
        if self.target_mode:
            if not self.capture_target():
                return
        
        self.running = True
        self.click_count = 0
        self.start_time = time.time()
        
        self.start_button.config(text="⏹ PARAR (F6)", bg='#aa0000', activebackground='#ff0000')
        self.status_label.config(text="● ATIVO", foreground='#00ff00')
        
        # Inicia threads
        self.click_thread = threading.Thread(target=self.click_loop_optimized, daemon=True)
        self.click_thread.start()
        
        self.cps_thread = threading.Thread(target=self.update_real_cps, daemon=True)
        self.cps_thread.start()
        
        self.time_thread = threading.Thread(target=self.update_time, daemon=True)
        self.time_thread.start()
        
    def stop_clicking(self):
        """Para o autoclicker"""
        self.running = False
        
        self.start_button.config(text="▶ INICIAR (F6)", bg='#00aa00', activebackground='#00ff00')
        self.status_label.config(text="● PARADO", foreground='#ffaa00')
        
    def click_loop_optimized(self):
        """Loop de cliques otimizado"""
        while self.running:
            if self.turbo_mode and self.multi_click > 1:
                for _ in range(self.multi_click):
                    if not self.running:
                        break
                    self.perform_click()
                    self.click_count += 1
            else:
                self.perform_click()
                self.click_count += 1
            
            if self.interval > 0:
                time.sleep(self.interval)
    
    def perform_click(self):
        """Executa clique na posição correta"""
        try:
            if self.target_mode and self.target_window and self.target_position:
                # Clica na janela alvo na posição específica
                self.click_on_target_window()
            else:
                # Clique normal na posição atual do mouse
                self.mouse.click(Button.left, 1)
        except:
            pyautogui.click()
    
    def click_on_target_window(self):
        """Clica na janela alvo sem mover o mouse do usuário"""
        try:
            # Verifica se janela ainda existe
            if not win32gui.IsWindow(self.target_window):
                return
            
            # Converte coordenadas para a janela
            x, y = self.target_position.x, self.target_position.y
            
            # Envia mensagem de clique diretamente para a janela
            lParam = win32api.MAKELONG(x, y)
            
            # Simula mouse down e mouse up
            win32gui.PostMessage(self.target_window, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lParam)
            time.sleep(0.001)  # Pequeno delay
            win32gui.PostMessage(self.target_window, win32con.WM_LBUTTONUP, 0, lParam)
            
        except:
            # Fallback: clica normalmente
            self.mouse.click(Button.left, 1)
    
    def update_real_cps(self):
        """Atualiza CPS real em tempo real"""
        last_count = 0
        while self.running:
            time.sleep(1.0)
            current_count = self.click_count
            cps = current_count - last_count
            last_count = current_count
            
            self.root.after(0, lambda c=cps: self.real_cps_label.config(text=f"{c} CPS"))
            self.root.after(0, self.update_click_count)
    
    def update_time(self):
        """Atualiza tempo ativo"""
        while self.running:
            elapsed = int(time.time() - self.start_time)
            hours = elapsed // 3600
            minutes = (elapsed % 3600) // 60
            seconds = elapsed % 60
            time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            self.root.after(0, lambda t=time_str: self.time_label.config(text=t))
            time.sleep(1)
            
    def update_click_count(self):
        """Atualiza contador de cliques na interface"""
        self.clicks_label.config(text=str(self.click_count))
        
    def setup_hotkeys(self):
        """F6, F7 and F8 come in through the keyboard hook and wait in a queue.

        The hook runs on its own thread and must not touch Tk, so it only
        posts an action; I take it off the queue here, in Tk's thread. F7 and
        F8 keep repeating while held, F6 toggles once per press.
        """
        self.hotkey_queue = queue.SimpleQueue()
        self.hotkeys = KeyboardHook(
            self.hotkey_queue.put,
            {VK_F6: "toggle", VK_F7: "faster", VK_F8: "slower"},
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
            if action == "toggle":
                self.toggle_clicking()
            elif action == "faster":
                self.interval_slider.set(max(1, self.interval_slider.get() - 10))
            elif action == "slower":
                self.interval_slider.set(min(1000, self.interval_slider.get() + 10))
        self.root.after(30, self.poll_hotkeys)

def main():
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
        
    except ImportError as e:
        print("\n❌ ERRO: Bibliotecas não instaladas!")
        print("\n📦 Execute este comando:")
        print("   pip install pyautogui pynput pywin32")
        input("\nPressione ENTER para sair...")
    except Exception as e:
        messagebox.showerror("Erro", f"Erro inesperado: {e}")

if __name__ == "__main__":
    main()