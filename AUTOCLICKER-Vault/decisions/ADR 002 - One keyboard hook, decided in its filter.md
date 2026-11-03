---
tags: [decision, hooks, hotkeys]
date: 2026-11-03
---

# ADR 002 — One keyboard hook, decided in its filter

**Status:** accepted · **Date:** 2026-11-03

## Context

v1.5 listened with pynput's `on_press`, which receives a key object after the
fact: it cannot stop the key from reaching the app in focus, and it cannot see
`dwExtraInfo`, so it could not tell a key I pressed from one the app pressed.
Its handler also read the Tk slider from pynput's thread.

What is coming needs more from the keyboard: F9 and F10 must not reach Roblox
([[A hotkey the game also sees does two things]]), the clicker is about to
press keys of its own, a key slot has to be set by pressing the key, and the
recorder has to see every key with its scan code.

## Decision

`app/hooks.py` owns the one keyboard hook of the app:

- pynput installs it, and all the work happens inside `win32_event_filter`,
  which sees the raw `KBDLLHOOKSTRUCT`. The filter always returns False, so
  pynput never builds key objects or calls a callback.
- An event tagged as mine ([[ADR 001 - Keys go out as scan codes, tagged as mine]])
  is never a hotkey and is never swallowed.
- A hotkey is swallowed, down and up, so no other program sees it. Its action
  is posted to a queue; the window takes it off the queue in Tk's thread every
  30 ms.
- A toggle fires once per press; only F7 and F8 repeat while held
  ([[Holding a key repeats it]]).
- **Capturing a key for a slot** (#7): after `capture_next_key()`, the next key
  pressed is posted as `("captured", KeySpec)` with the scan code and extended
  bit the hook saw, and swallowed — down, repeats and release — so a Space
  never reaches the window and presses the slot's button again. Esc cancels;
  one of the app's own hotkeys is refused and capture keeps waiting; AltGr's
  fake Ctrl is skipped ([[AltGr is two keys]]).
- The filter never raises: pynput stops a listener whose callback raises.
- `start()` returns only once Windows has the hook
  ([[pynput says ready before the hook exists]]).

## Consequences

- F6–F8 no longer leak into Chrome, Edge or Roblox, and F9/F10 will not either.
- The hotkey path never touches Tk off its thread.
- Verified end to end with F24 under both interpreters: a key pressed as if by
  hand fired the action once and never reached a second listener installed
  before mine; the same key tagged as mine passed through untouched, with the
  tag intact in the hook's `dwExtraInfo`.
