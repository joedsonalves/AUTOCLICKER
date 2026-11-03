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

## Libraries

Since #16 only **pynput** (pyautogui and pywin32 are no longer used); it is
installed in both interpreters on this machine. `requirements.txt` lists it:

```
py -m pip install -r requirements.txt
```

If one is missing, the app opens a dialog saying which library, which Python
is running, and the exact pip line for that Python (#18).

## Hotkeys

| Key | What it does |
|---|---|
| F6 | start / stop |
| F7 | faster (interval −10 ms), repeats while held |
| F8 | slower (interval +10 ms), repeats while held |
| F9 | start / stop recording (Captura) |
| F10 | play / stop the current capture; while recording, stop and play it |

They belong to the app while it is open: no other program sees them — not
even Roblox, where F9 would open the developer console.

## Captura

F9, do what I want recorded, F9. Nothing done inside the AutoClicker's own
window is recorded. F10 plays it back: *Repetições* or *Repetir sem parar*,
and a speed from 0,25x to 4x. Untick *Gravar o movimento do mouse* to keep
only clicks, wheel and keys (the clicks still happen where they were).

A new recording is not saved until *Salvar*: it gets a name like
`captura 2026-11-03 18-30-12`, which I can change, and goes to
`CAPTURA\<nome>.json` next to the program. *Salvas* lists the folder (it is
read again every time it opens) and loads what I pick, ready for F10.
*Importar…* checks a file from anywhere and copies it in; *Excluir* asks
first; *Abrir pasta* opens it in Explorer.

## Keys in the clicker

In TECLADO: tick *Apertar teclas*, choose *Quantas teclas*, click each slot and
press the key it should hold (Esc gives up; F6–F10 are refused). *Em sequência*
clicks first and then presses the keys one after the other; *Junto com o
clique* holds them while it clicks. Untick *Clicar com o mouse* to run the keys
alone.
