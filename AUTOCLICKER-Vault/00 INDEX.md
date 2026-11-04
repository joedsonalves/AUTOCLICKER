---
tags: [index]
date: 2026-11-03
---

# AUTOCLICKER — the brain

My autoclicker for Roblox. I press **F6** and it clicks and presses keys for
me at the rate I set — at the cursor or into a window in the background, keys
in sequence or together with the click. **F9** records everything I do with
the mouse and the keyboard, **F10** plays it back, and every recording I save
goes to `CAPTURA/`, ready in a dropdown. A badge over the game says what is
running. The window is dark or light — the sun and the moon — and remembers
how I left it.

One Python program for Windows (v3.0), started with a double-click on
`Autoclicker.py`. The versions before this history, 1.0 to 1.5, are copies one
folder up.

## Product

- [[Prompt v1 - as I wrote it]] — what I asked for, word for word
- [[Prompt v2 - the professional brief]] — the same, made precise
- [[Prompt v3 - as I wrote it]] — the morning after: a light face, the configuration kept and cleared, the night
- [[State of play]] — what works today, the bugs I know of, what comes next
- [[Architecture]] — the modules, the threads and who talks to whom

## Decisions

- [[ADR 001 - Keys go out as scan codes, tagged as mine]]
- [[ADR 002 - One keyboard hook, decided in its filter]]
- [[ADR 003 - Keys go in sequence or together with the click]]
- [[ADR 004 - A capture is JSON, one event per line]]
- [[ADR 005 - CAPTURA lives next to the program]]
- [[ADR 006 - The recorder leaves my window out, and never a release]]
- [[ADR 007 - Playback keeps the recording's clock]]
- [[ADR 008 - One thing drives the input at a time]]
- [[ADR 009 - The new face is customtkinter, one palette]]
- [[ADR 010 - The badge never takes the focus nor a click]]
- [[ADR 011 - The window remembers, in config.json]]
- [[ADR 012 - Two faces, one palette in pairs]]

## Traps — each of these puts a click in the wrong place

- [[python is not py on this machine]]
- [[An arrow key is Num 4 without the extended bit]]
- [[A hotkey the game also sees does two things]]
- [[Holding a key repeats it]]
- [[pynput says ready before the hook exists]]
- [[A sleeping loop wakes into the next run]]
- [[A fallback that clicks for real defeats the background mode]]
- [[AltGr is two keys]]
- [[A mouse move of zero pixels never happened]]
- [[Sleeping after each click loses the rate]]
- [[A posted click is read in the window's own coordinates]]
- [[A game may ignore a posted click]]
- [[A thread that calls Tk dies with the window]]
- [[Closing with a key held leaves it held]]
- [[A message about a failed import must come before the import]]
- [[A pipe hid a red test]]
- [[Tk ignores set on a disabled Scale]]
- [[A frame in a canvas does not follow its width]]
- [[One Tk per process, even in the tests]]
- [[A Toplevel inherits the main window's title]]
- [[A window off the screen is never painted]]

## Measurements

- [[2026-11-03 - Waits on this machine]] — what `time.sleep` and `Event.wait` really take, and the rate v1.5 really reaches
- [[2026-11-03 - The rate before and after the absolute schedule]] — 629/s → 1000/s at 1 ms, 100% everywhere

## Operation

- [[Running it]] — which Python runs it, the libraries, the hotkeys, what it remembers
- `README.md` at the repository root — what it does, with both tabs pictured

## Sessions

- [[2026-11-03 — From v1.5 to v3.0]] — the whole build, in order, and what went wrong
- [[2026-11-04 — A light face, Limpar, and a night left open]] — #28–#32, and what was found about the night before
