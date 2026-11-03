---
tags: [trap, operation]
date: 2026-11-03
---

# python is not py on this machine

`where python` lists the hermes-agent venv first
(`...\hermes\hermes-agent\venv\Scripts\python.exe`, Python 3.11.15), because
that folder is the first entry of my user PATH. A double-click on a `.py` goes
through the `py` launcher instead, which picks Python 3.12.8.

They do not carry the same libraries:

| | `py` → 3.12.8 | `python` → hermes venv 3.11.15 |
|---|---|---|
| pynput | 1.8.1 | 1.8.2 |
| customtkinter | 5.2.2 | 6.0.0 |
| pywin32 | 311 | 311 |
| pyautogui | 0.9.54 | **missing** |
| pytest | yes | yes |

## Why it would cost

v1.5 imports pyautogui on its third line, so `python Autoclicker.py` from a
terminal dies on an ImportError while the double-click works. It looks like a
broken program when it is the wrong interpreter — and the friendly message meant
for exactly this never shows ([[State of play]], bug 9).

## What I do

- I run it with `py`, and the code has to work under both interpreters.
- Every library the app needs has to exist in both, or the app has to say
  which one is missing and the exact `py -m pip install` line.
