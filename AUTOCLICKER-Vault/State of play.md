---
tags: [status]
date: 2026-11-04
---

# State of play — 2026-11-04

**v3.0**, built in one long day from v1.5, one pull request per change (#1–#27):
[[2026-11-03 — From v1.5 to v3.0]]. Both things I asked for are in, the new
face is the window, every bug I found in v1.5 is fixed, and the README shows
both tabs. The day after (#28–#32): a light face with the sun and the moon,
the configuration that says it is kept, and *Limpar configuração* —
[[2026-11-04 — A light face, Limpar, and a night left open]].

## What works

**The window** (#23): a customtkinter face
([[ADR 009 - The new face is customtkinter, one palette]]) with a header
(status pill: PARADO / CLICANDO / GRAVANDO / REPRODUZINDO / ESPERANDO TECLA,
*Indicador na tela* and *Fixar no topo*), two tabs and a footer with the
hotkeys. The hotkeys belong to the app while it is open; no other program sees
them ([[ADR 002 - One keyboard hook, decided in its filter]]).

**Light or dark** (#28–#29): the sun and the moon in the header switch the whole
window between a light and a dark face, and the choice is remembered — every
colour is a (light, dark) pair ([[ADR 012 - Two faces, one palette in pairs]]).
Dark is the default, and the dark face is exactly the one it had.

**Autoclicker tab**
- **Velocidade**: interval from 1 ms to 10 min, on a logarithmic slider (1 ms
  to 10 s), presets and an exact box; F7/F8 a fifth faster / a quarter slower.
  The rate reaches 100% of the target at every interval from 1 to 100 ms
  ([[Sleeping after each click loses the rate]]).
- **Mouse**: on/off, left/right/middle, 1–20 clicks per cycle, at the cursor or
  in a background window — *Definir alvo* gives 3 s to point at it, or F6 with
  the mouse over it; posted to the control under the point, in its own
  coordinates ([[A posted click is read in the window's own coordinates]]).
  Games may ignore that mode ([[A game may ignore a posted click]]).
- **Teclado**: 1–10 keys, each set by pressing it, *Em sequência* or *Junto com
  o clique*, hold and gap — [[ADR 003 - Keys go in sequence or together with the click]].
- The start button and the numbers stay visible under the settings.
- Under the cards (#30–#31): a line saying the configuration is kept, and
  **Limpar configuração**, which asks and then puts the whole tab back to its
  defaults.

**Captura tab**
- F9 records the mouse (moves, five buttons, wheel) and the keyboard, with
  their timing, leaving the AutoClicker's own window out
  ([[ADR 006 - The recorder leaves my window out, and never a release]]).
- F10 plays it back: repetitions or loop, 0.25×–4×, on the recording's clock
  ([[ADR 007 - Playback keeps the recording's clock]]); F10 while recording
  stops and plays.
- *Salvar* writes `CAPTURA\<nome>.json`; the dropdown lists the folder and
  loads what I pick; *Importar…* checks a file and copies it in; *Excluir*,
  *Abrir pasta* — [[ADR 004 - A capture is JSON, one event per line]],
  [[ADR 005 - CAPTURA lives next to the program]].

**On screen** (#24): a badge at the top of the screen says GRAVANDO,
REPRODUZINDO or CLICANDO over the game, without taking the focus or a click —
[[ADR 010 - The badge never takes the focus nor a click]]; *Indicador na tela*
switches it off.

**Remembered** (#25, #30): every setting of both tabs, the window's switches,
the face and the capture loaded last come back in the next session, from
`config.json`, written within half a second of a change; a line under the
Autoclicker tab's cards says so — or says why it could not be written —
[[ADR 011 - The window remembers, in config.json]].

**Always**: one engine at a time ([[ADR 008 - One thing drives the input at a time]]);
no key or button is ever left down, not even when the window closes mid-hold
([[Closing with a key held leaves it held]]); a missing library opens a
dialog with the exact pip line for the Python that is running.

## The bugs I found in v1.5 — all fixed

| # | Bug | Fixed in |
|---|---|---|
| 1 | The target-window click landed in the wrong place | #16 — [[A posted click is read in the window's own coordinates]] |
| 2 | Starting the target mode with the button targeted the autoclicker itself | #16 |
| 3 | A gone target kept counting; a failed post clicked for real at my cursor | #5 — [[A fallback that clicks for real defeats the background mode]] |
| 4 | Two quick F6 presses ran two click loops (1.97 clicks/s at 1000 ms) | #5 — [[A sleeping loop wakes into the next run]] |
| 5 | The rate fell short at small intervals (640/s at 1 ms) | #15 — [[Sleeping after each click loses the rate]] |
| 6 | Closing while clicking spilled RuntimeErrors | #17 — [[A thread that calls Tk dies with the window]] |
| 7 | "CPS Real" kept the last partial second after stopping | #17 |
| 8 | Turning turbo off left the slider at its old value | #23 — [[Tk ignores set on a disabled Scale]] |
| 9 | The "libraries not installed" message never appeared | #18 — [[A message about a failed import must come before the import]] |
| 10 | F6–F8 also reached the app in focus | #4 — [[A hotkey the game also sees does two things]] |
| 11 | The content did not follow the window's width | #23 — [[A frame in a canvas does not follow its width]] |
| 12 | Holding F6 toggled at the keyboard's repeat rate (found while writing the hook) | #4 — [[Holding a key repeats it]] |

One hypothesis was wrong: I expected the total-clicks label to lose its last
second when I stopped. It did not.

And one mistake was mine: #20 was merged with a red test hidden by a pipe —
[[A pipe hid a red test]]. No red can reach `main` since #21.

## Known limits

- Games may ignore background clicks and keys (posted messages).
- A capture replays at absolute pixels: if the screen changed size since it was
  recorded, the window warns, and the clicks may land elsewhere.
- Input to a window running as administrator is dropped by Windows unless the
  app runs as administrator too.

## Open

- **The night of 2026-11-03**: the window was found closed in the morning, and
  nothing recorded why — no crash in Windows' logs, and the app keeps no log of
  its own. I asked to leave it; what was found is in
  [[2026-11-04 — A light face, Limpar, and a night left open]].

## What comes next

- ~~An on-screen indicator.~~ Done in #24.
- ~~The settings remembered between sessions.~~ Done in #25.
- ~~A README.~~ Done in #27.
- ~~A light mode, with a sun and a moon.~~ Done in #28–#29.
- ~~The configuration kept, and a button to clear it.~~ Done in #30–#31.

Nothing I asked for is left. Ideas, none of them asked for yet: hotkeys I can
choose; replaying a capture scaled to a screen of another size; a portable
`.exe` built with PyInstaller; a log file next to the program, so that a window
that closes on its own leaves its reason behind.
