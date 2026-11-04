---
tags: [architecture]
date: 2026-11-03
---

# Architecture

## v3.0 (since #23)

`Autoclicker.py` only starts the program: it checks that the libraries are
installed in the Python that is running (`app/requirements.py`), makes the
process DPI aware, and opens the window. Everything else is in `app/`.

### The window — `app/gui/`

| Module | What it is for |
|---|---|
| `app.py` | the window and everything behind it: header (title, status pill, the sun and the moon, *Indicador na tela*, *Fixar no topo*), the tab switcher, the footer; the face in use; owns the engines, the hooks, the current capture, the background target and the CAPTURA folder; decides what each hotkey does; one thing drives the input at a time ([[ADR 008 - One thing drives the input at a time]]); closes by letting go of every key first |
| `clicker_tab.py` | the Autoclicker tab: speed, mouse, keys in a scroll; the start button and four stat tiles pinned under it |
| `capture_tab.py` | the Captura tab: recording, playback, the current capture, the CAPTURA folder |
| `overlay.py` | the badge at the top of the screen, over the game: never the focus, never a click — [[ADR 010 - The badge never takes the focus nor a click]] |
| `widgets.py`, `theme.py` | the shared pieces and the palette, every colour that changes with the face a (light, dark) pair — [[ADR 009 - The new face is customtkinter, one palette]], [[ADR 012 - Two faces, one palette in pairs]] |
| `text.py` | pt-BR numbers, plurals, the log scale of the interval, the F7/F8 steps (no Tk) |

The tabs are views: they write settings into the engines' configs and call
back into `App` for anything that starts, stops or listens.

### Threads

| Thread | Started | What it does |
|---|---|---|
| Tk main loop | at launch | the window; every 30 ms it takes hotkeys and captured keys off a queue and reads every counter from the engines |
| keyboard hook (pynput) | at launch | F6–F10 swallowed and posted to the queue; the next key captured for a slot; every other key tapped to the recorder while recording |
| mouse hook (pynput) | each recording | every mouse event to the recorder |
| clicker run | each start | cycles of clicks and keys on an absolute schedule, until its own stop event |
| player run | each playback | the capture on its own clock |

No thread but Tk's touches the window ([[A thread that calls Tk dies with the window]]).

### The engines — `app/`

| Module | What it is for |
|---|---|
| `winput.py` | everything that leaves for the mouse and the keyboard: SendInput (keys by scan code, clicks, wheel, absolute moves), messages posted to a window, the window under a point, key names in pt-BR, DPI awareness; `KeySpec` |
| `hooks.py` | the one keyboard hook (hotkeys swallowed, key capture, the recorder's tap, my own tagged keys ignored) and `MouseHook`, alive only while recording |
| `clicker.py` | the clicker: `ClickerConfig`, one thread and stop event per run, keys in sequence or together ([[ADR 003 - Keys go in sequence or together with the click]]), nothing left held, `target_at()` for the background mode |
| `capture.py` | what a capture is and its file — [[ADR 004 - A capture is JSON, one event per line]] |
| `library.py` | the CAPTURA folder — [[ADR 005 - CAPTURA lives next to the program]] |
| `recorder.py` | hook events → a capture, leaving my windows out and never a release — [[ADR 006 - The recorder leaves my window out, and never a release]] |
| `player.py` | plays a capture on an absolute schedule — [[ADR 007 - Playback keeps the recording's clock]] |
| `timing.py` | `wait_until`: how every engine waits |
| `settings.py` | `config.json`: saved when something changed and on close, read defensively — [[ADR 011 - The window remembers, in config.json]] |
| `requirements.py` | the missing-library dialog (standard library only) |

Every event `winput` injects carries `INJECTED_TAG` in `dwExtraInfo` —
[[ADR 001 - Keys go out as scan codes, tagged as mine]] — and both hooks let it
pass untouched — [[ADR 002 - One keyboard hook, decided in its filter]].

The engines take the object that sends input as a parameter: `winput` in the
app, a fake that records calls in the tests. Tests live in `tests/`, send
nothing, and run under both interpreters with `scripts\check.bat`.

## Before: v1.5

One file, one class: the window and the clicking in `AutoClickerGUI`, a click
loop, a CPS thread and a timer thread that all stopped by reading one shared
`running` flag, pyautogui and pywin32 for the target window. The bugs that
came from that are in [[State of play]].
