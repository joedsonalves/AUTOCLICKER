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

**pynput** and **customtkinter** (pyautogui and pywin32 left in #16); both are
installed in both interpreters on this machine. `requirements.txt` lists them:

```
py -m pip install -r requirements.txt
```

If one is missing, the app opens a dialog saying which library, which Python
is running, and the exact pip line for that Python (#18).

## What it remembers

Every setting, the switches in the header, the face (the sun or the moon) and
the capture loaded last are kept in `config.json` next to the program and come
back at the next launch, written within half a second of a change. *Limpar
configuração*, at the bottom of the Autoclicker tab, asks and then puts that
tab back to its defaults (the Captura tab and the saved captures stay); delete
the file to start everything from the defaults.

## Light or dark

The sun and the moon at the top right of the window: the one lit is the face
in use; a click on the other switches the whole window at once.

## Hotkeys

| Key | What it does |
|---|---|
| F6 | start / stop the clicker |
| F7 | a fifth faster (100 → 80 ms), repeats while held |
| F8 | a quarter slower (100 → 125 ms), repeats while held |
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

In *Teclado*: switch on *Apertar teclas*, choose *Quantas teclas*, click each
slot and press the key it should hold (Esc gives up; F6–F10 are refused; a
right click clears a slot). *Em sequência* clicks first and then presses the
keys one after the other; *Junto com o clique* holds them while it clicks.
Switch off *Clicar com o mouse* to run the keys alone.

## The background window

*Onde clicar → Janela em 2º plano*, then *Definir alvo (3 s)* and point at the
game within three seconds — or press F6 with the mouse over it. The clicks go
to that window without moving the mouse. Games may ignore them.
