# AutoClicker TURBO

My autoclicker for Roblox, on Windows. **F6** clicks and presses keys at the
rate I set; **F9** records what I do with the mouse and the keyboard and
**F10** plays it back; the captures I keep live in `CAPTURA/`, one dropdown
away.

<p align="center">
  <img src="docs/autoclicker.png" width="380" alt="The Autoclicker tab, dark face">
  <img src="docs/captura.png" width="380" alt="The Captura tab, dark face">
</p>
<p align="center">
  <img src="docs/autoclicker-light.png" width="380" alt="The keys and Limpar configuração, light face">
  <img src="docs/captura-light.png" width="380" alt="The saved captures, light face">
</p>

## What it does

**Autoclicker**

- An interval from 1 ms to 10 minutes — a logarithmic slider from 1 ms to 10 s,
  presets and an exact box — and it really clicks at that rate: 1000 clicks a
  second at 1 ms.
- Left, right or middle button, 1 to 20 clicks per cycle, at the cursor or
  posted to a window in the background (*Definir alvo*: three seconds to point
  at it), without moving the mouse.
- Keys: 1 to 10 of them, each set by pressing it. *Em sequência* presses them
  one by one after the click; *Junto com o clique* holds them while it clicks
  (Shift + click, or a chord with the mouse off). Hold and gap in milliseconds.
  Keys go out as hardware scan codes, the way games read them.
- *Limpar configuração*, at the bottom of the tab, asks and then puts the whole
  tab back to its defaults; the captures are not touched.

**Captura**

- **F9** records the mouse's movement, all five buttons, the wheel and every key,
  with their timing — but nothing done inside the AutoClicker's own window.
- **F10** plays it back on the recording's own clock: repetitions or a loop,
  0,25× to 4×. F10 while recording stops and plays what was just recorded.
- *Salvar* writes `CAPTURA\<nome>.json`; the dropdown loads any saved capture;
  *Importar…* checks a capture file from anywhere and copies it in.

**Always**

- The hotkeys belong to the app while it is open: the game never sees them.
- One thing drives the input at a time, and nothing is ever left held — not
  even when the window is closed in the middle of a held key.
- A badge at the top of the screen says GRAVANDO, REPRODUZINDO or CLICANDO over
  the game, without taking the focus or a click. It can be switched off.
- Light or dark: the sun and the moon at the top right switch the whole window.
- Every setting, the face and the capture loaded last come back at the next
  launch (`config.json`, written within half a second of a change); a line
  under the Autoclicker tab's cards says so — or says why it could not be
  written.

## Hotkeys

| Key | What it does |
|---|---|
| F6 | start / stop the clicker |
| F7 / F8 | a fifth faster / a quarter slower; they repeat while held |
| F9 | start / stop recording |
| F10 | play / stop the capture |

## Running it

Windows and Python 3.11 or newer.

```
py -m pip install -r requirements.txt
py Autoclicker.py
```

Or double-click `Autoclicker.py`. If a library is missing, a dialog says which
one, for which Python, and the exact line to install it.

## Limits

- Games may ignore clicks posted to a background window; in a game, click at the
  cursor.
- A capture replays at absolute pixels: on a screen of another size its clicks
  land elsewhere, and the window says so.
- Windows drops input sent to a program running as administrator unless the
  AutoClicker runs as administrator too.

## Working on it

- `scripts\check.bat` runs the tests under both Pythons of my machine; nothing
  in them clicks, types or moves the cursor.
- `CLAUDE.md` holds the conventions; `AUTOCLICKER-Vault/` (Obsidian) holds every
  decision, trap and measurement behind the code.
- Versions 1.0 to 1.5 were copies of one file, one folder up. 3.0 is this
  history.
