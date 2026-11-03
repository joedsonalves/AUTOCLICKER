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
| Tk main loop | at launch | the window |
| pynput keyboard listener | at launch | F6 toggles; F7/F8 read and move the interval slider |
| click loop | every start | click, then `time.sleep(interval)`, while `running` |
| CPS | every start | once a second: clicks since the last second → label |
| timer | every start | once a second: elapsed time → label |

- A click goes out through pynput's mouse `Controller` (SendInput). In the
  target-window mode it is a `WM_LBUTTONDOWN`/`WM_LBUTTONUP` pair posted with
  pywin32 to the window that had focus when F6 was pressed.
- pyautogui is imported for `position()` and as a fallback click.
- Every thread stops by reading one shared flag, `running` — which is how two
  loops end up alive at once ([[State of play]], bug 4).
- The listener, the CPS thread and the timer thread all call into Tk from their
  own threads (bug 6).

## `app/` — what is not the window

| Module | What it is for |
|---|---|
| `winput.py` | everything that leaves for the mouse and the keyboard: SendInput (keys by scan code, clicks, wheel, absolute moves), messages posted to a window, the window under a point, key names in pt-BR, DPI awareness |

Every event `winput` injects carries `INJECTED_TAG` in `dwExtraInfo` —
[[ADR 001 - Keys go out as scan codes, tagged as mine]]. Nothing in the window
uses it yet.

Tests live in `tests/` and send nothing: they check the arithmetic and the
structures (`py -m pytest -q`).
