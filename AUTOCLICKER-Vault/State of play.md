---
tags: [status]
date: 2026-11-03
---

# State of play — 2026-11-03

Version 1.5, the one that works, is the first commit of the history. Nothing
is built on top of it yet.

## What works

- **F6** starts and stops clicking at the cursor; **F7** and **F8** move the
  interval 10 ms down or up (1 to 1000 ms). Since #4 the three come from one
  keyboard hook that swallows them —
  [[ADR 002 - One keyboard hook, decided in its filter]].
- **Turbo**: 1 to 10 clicks per cycle.
- Since #5 the clicking runs in `app/clicker.py`, one thread and one stop
  event per run; the window only configures it and reads its counters.
- **Keys** (#6–#8): the TECLADO section turns them on, says how many (1–10),
  takes each one by pressing it in its slot, and chooses *Em sequência* or
  *Junto com o clique*, with the hold and the gap in milliseconds. "Clicar com
  o mouse" is its own switch, so the keys can run alone. No key is ever left
  down — [[ADR 003 - Keys go in sequence or together with the click]]. A start
  with nothing to do is refused with NADA PARA FAZER.
- **Statistics**: total clicks, real clicks per second, time active.
- **Target window**: meant to click a window in the background without moving
  my mouse — see bugs 1 to 3, it does not do that yet.

## Known bugs

Found by reading the code before touching it, and reproduced where I could
without clicking anything for real (the click was replaced by a counter). They
get fixed after the new features, each in its own pull request.

1. **The target-window click lands in the wrong place.** It posts the cursor's
   *screen* coordinates as if they were *client* coordinates, and posts them to
   the top-level frame, while the control under the cursor is usually a child
   window. *Read in the code.*
2. **Starting the target mode with the button targets the autoclicker
   itself.** The target is `GetForegroundWindow()` at the moment of the start,
   which is this window when I click INICIAR instead of pressing F6. *Read.*
3. ~~A target that is gone keeps counting; a failed post clicks for real at my
   cursor.~~ **Fixed in #5** —
   [[A fallback that clicks for real defeats the background mode]].
4. ~~Two quick F6 presses run two click loops.~~ *Reproduced:* 1.97 clicks per
   second at 1000 ms. **Fixed in #5** — [[A sleeping loop wakes into the next run]].
5. **The rate falls short at small intervals.** It sleeps the interval after
   each click, and a sleep always overshoots. *Measured* with a click that does
   nothing: 640/s at 1 ms (64%), 407/s at 2 ms, 185/s at 5 ms, 96.7/s at 10 ms
   — see [[2026-11-03 - Waits on this machine]].
6. **Closing the window while clicking spills `RuntimeError: main thread is
   not in main loop`** from the CPS and timer threads, which call Tk from their
   own threads. *Reproduced* with the real main loop. (The hotkey listener
   did the same; since #4 hotkeys reach Tk through a queue.)
7. **"CPS Real" keeps showing the last partial second after I stop.**
   *Reproduced:* 4 CPS on the label, clicker stopped.
8. **Turning turbo off leaves the slider at its old value.** `Scale.set(1)`
   runs after the scale is disabled, and Tk ignores `set` on a disabled scale.
   *Reproduced:* 5 and "5x" with turbo off.
9. **The friendly "libraries not installed" message never appears.** The
   imports are at the top of the file, outside the `try` in `main()` that is
   meant to catch them — and [[python is not py on this machine]] shows how
   easy that error is to hit. *Read.*
10. ~~F6–F8 also reach the app in focus.~~ **Fixed in #4** — the hook swallows
    its hotkeys: [[A hotkey the game also sees does two things]].
11. **The content does not follow the window's width** — the scrollable frame
    is never stretched to the canvas. *Read.*
12. ~~Holding F6 toggles the clicker at the keyboard's repeat rate.~~ Found
    while writing the hook; **fixed in #4** — [[Holding a key repeats it]].

### A hypothesis that was wrong

I also expected the total-clicks label to lose the last second of clicks when
I stop. It does not: the CPS thread updates once more after its last sleep
before it checks the flag (24 on the label, 24 real). Only the CPS label is
left stale, which is bug 7.

## What comes next

1. ~~Keys in the autoclicker.~~ Done in #6–#8.
2. ~~The Captura tab.~~ Done in #9–#14: F9 records, F10 plays (repetitions,
   loop, 0.25×–4×), with live counters, a summary of the current capture and a
   warning when the screen changed size; one engine at a time —
   [[ADR 008 - One thing drives the input at a time]]. Salvar writes to
   `CAPTURA/` (asking before replacing), the dropdown lists the folder and
   loads what I pick, *Importar…* brings a file in after checking it,
   *Excluir* and *Abrir pasta*. The file format (#9 —
   [[ADR 004 - A capture is JSON, one event per line]]), the folder (#10 —
   [[ADR 005 - CAPTURA lives next to the program]]), the recorder (#11 —
   [[ADR 006 - The recorder leaves my window out, and never a release]]) and
   the player (#12 — [[ADR 007 - Playback keeps the recording's clock]]).
3. Then the new face, and every bug above.
