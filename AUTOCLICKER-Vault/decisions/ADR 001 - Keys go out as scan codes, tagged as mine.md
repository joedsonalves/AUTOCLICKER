---
tags: [decision, input, keyboard]
date: 2026-11-03
---

# ADR 001 — Keys go out as scan codes, tagged as mine

**Status:** accepted · **Date:** 2026-11-03

## Context

The autoclicker is about to press keys and the recorder to replay them, in
Roblox first of all. There are three ways to send a key from Python:

- **pyautogui / `keybd_event`** — virtual key only, scan code 0. A game that
  reads the keyboard through raw input or DirectInput reads scan codes, and a
  key with scan code 0 never reaches it.
- **pynput's controller** — SendInput with the virtual key and a scan code.
  Better, but there is no way to mark the event as mine.
- **SendInput through ctypes with `KEYEVENTF_SCANCODE`** — the key is
  identified by its scan code, the way a keyboard driver sends it. This is
  what pydirectinput does, and why it works in games.

The hooks also have to tell my injected input from my hands: the recorder
must not record the clicker's clicks, and a hotkey must never fire from a key
the app pressed. `LLKHF_INJECTED` cannot tell me apart from every other
program that injects input; a value of my own in `dwExtraInfo` can.

## Decision

`app/winput.py` sends everything through `SendInput`:

- keys by scan code with `KEYEVENTF_SCANCODE`, plus `KEYEVENTF_EXTENDEDKEY`
  for the extended keys; Pause, Print Screen, Break and the media keys, which
  have no scan code SendInput can carry, by virtual key;
- clicks, the wheel and absolute moves as mouse input;
- every event with `dwExtraInfo = 0x41434C4B` ("ACLK").

A key the hook recorded or captured replays with exactly the scan code and
extended bit the hook saw.

## Consequences

- The extended bit cannot come from `MapVirtualKey` on this machine —
  [[An arrow key is Num 4 without the extended bit]] — so the extended keys are
  a fixed list.
- Input needs neither pyautogui nor pywin32; ctypes is in the standard library.
- Windows silently drops input sent to a window that runs as administrator
  (UIPI). Clicking such a window would need the app elevated too.
