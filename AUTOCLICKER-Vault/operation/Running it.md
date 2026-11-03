---
tags: [operation]
date: 2026-11-03
---

# Running it

Double-click `Autoclicker.py`. Windows opens `.py` files with the `py`
launcher, which runs **Python 3.12**
(`C:\Users\romeu\AppData\Local\Programs\Python\Python312`).

From a terminal it is `py Autoclicker.py` — not `python`. See
[[python is not py on this machine]].

## Libraries (v1.5)

pyautogui, pynput and pywin32, all installed in Python 3.12:

```
py -m pip install pyautogui pynput pywin32
```

## Hotkeys

| Key | What it does |
|---|---|
| F6 | start / stop |
| F7 | faster (interval −10 ms), repeats while held |
| F8 | slower (interval +10 ms), repeats while held |

They belong to the app while it is open: no other program sees them.

## Keys in the clicker

In TECLADO: tick *Apertar teclas*, choose *Quantas teclas*, click each slot and
press the key it should hold (Esc gives up; F6–F10 are refused). *Em sequência*
clicks first and then presses the keys one after the other; *Junto com o
clique* holds them while it clicks. Untick *Clicar com o mouse* to run the keys
alone.
