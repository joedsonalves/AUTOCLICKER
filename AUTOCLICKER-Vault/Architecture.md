---
tags: [architecture]
date: 2026-11-03
---

# Architecture

## v1.5: one file, one class

`Autoclicker.py` is the whole program. `AutoClickerGUI` builds the window
(tkinter, a scrollable column of LabelFrames) and does the clicking.

| Thread | Started | What it does |
|---|---|---|
| Tk main loop | at launch | the window, two tabs since #13; every 30 ms it takes hotkey actions and captured keys off a queue and reads every counter from the engines (#17) |
| keyboard hook (pynput) | at launch | F6–F10 swallowed and posted to the queue (#4, #13); other keys tapped to the recorder while recording |
| mouse hook (pynput) | each recording | every mouse event to the recorder — since #11 |
| player run (`app/player.py`) | each playback | the capture on its own clock — since #12 |
| clicker run (`app/clicker.py`) | every start | cycles of clicks and keys on an absolute schedule (#15), until its own stop event — since #5 |

- A click goes out through `winput.click` (SendInput, tagged). In the
  target-window mode it is a move/down/up posted to the deepest window under
  the cursor when F6 was pressed, in that window's own coordinates
  (`clicker.target_at`, #16). Since #16 the app needs nothing but pynput.
- No thread but Tk's touches the window: the CPS and timer threads of v1.5
  are gone (#17). Closing the window stops every engine and waits for them to
  release their keys before it destroys anything.
- The CPS thread and the timer thread call into Tk from their own threads
  (bug 6). The hotkeys did too, until #4.

## `app/` — what is not the window

| Module | What it is for |
|---|---|
| `winput.py` | everything that leaves for the mouse and the keyboard: SendInput (keys by scan code, clicks, wheel, absolute moves), messages posted to a window, the window under a point, key names in pt-BR, DPI awareness |
| `hooks.py` | the one keyboard hook: hotkeys swallowed and posted to a queue, the next key captured for a slot, every other key tapped to a recorder, my own tagged keys ignored; and `MouseHook`, the mouse hook that only runs while something needs it |
| `recorder.py` | turns what the hooks see into a capture, leaving out my own windows and never a release — [[ADR 006 - The recorder leaves my window out, and never a release]] |
| `player.py` | plays a capture on its own thread: absolute schedule, speed, repetitions or loop, nothing left held — [[ADR 007 - Playback keeps the recording's clock]] |
| `timing.py` | `wait_until`: how every engine waits — short sleeps towards an absolute deadline, each aimed 0.5 ms early to cancel the overshoot, never `Event.wait` |
| `capture.py` | what a capture is (moves, buttons, wheel, keys, each at `t` seconds) and its file: JSON, one event per line, read strictly — [[ADR 004 - A capture is JSON, one event per line]] |
| `library.py` | the `CAPTURA/` folder: list (newest first), save (atomic, valid Windows names), load, delete, import a file from elsewhere after checking it — [[ADR 005 - CAPTURA lives next to the program]] |
| `clicker.py` | the clicker engine: `ClickerConfig` (interval, mouse on/off, clicks per cycle, button, target, keys and how they go), one thread and one stop event per run, counters, why a run ended by itself, and every key it pressed released when it ends — [[ADR 003 - Keys go in sequence or together with the click]] |

`app/gui/` is the new face, being built piece by piece (#19 on): `theme.py`
(palette, type, spacing) and `widgets.py` (card, stepper, stat tile, pill,
buttons, switches, segmented choices) — [[ADR 009 - The new face is customtkinter, one palette]];
`text.py` (pt-BR numbers, plurals, the log scale of the interval slider, the
F7/F8 steps — no Tk, all tested); `clicker_tab.py`, the Autoclicker tab (#20),
a view that writes every setting straight into the engine's config and asks
its host (the window) to start, capture keys and define the target;
`capture_tab.py`, the Captura tab (#22), a view of the recorder, the player,
the current capture and the CAPTURA folder, all owned by the host.

The engines take the object that sends input as a parameter — `winput` in the
app, a fake that records calls in the tests. `KeySpec` (virtual key, scan code,
extended bit, pt-BR name) lives in `winput` and is the one way a key travels
from the hook to the clicker.

Every event `winput` injects carries `INJECTED_TAG` in `dwExtraInfo` —
[[ADR 001 - Keys go out as scan codes, tagged as mine]] — and the hook lets it
pass untouched — [[ADR 002 - One keyboard hook, decided in its filter]].

Tests live in `tests/` and send nothing: they check the arithmetic and the
structures (`py -m pytest -q`).
