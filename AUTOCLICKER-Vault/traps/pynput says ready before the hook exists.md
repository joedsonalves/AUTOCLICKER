---
tags: [trap, hooks, pynput]
date: 2026-11-03
---

# pynput says ready before the hook exists

The first end-to-end test of the new hook failed in a way that made no sense at
first: F24, pressed as if by hand right after `start()`, fired nothing and
reached the listener behind mine — but its *release* was swallowed.

pynput's `_run` calls `_mark_ready()` and only then enters `SystemHook`, which
calls `SetWindowsHookEx`. `listener.wait()` returns at `_mark_ready()`. For a
few milliseconds the listener is "ready" and there is no hook: the key down went
by unseen, and the key up arrived after the hook was in.

## Why it would cost

A recording started with F9 would miss whatever I did in its first
milliseconds — a click right after the hotkey — with nothing to say so.

## What the app does

`wait_until_hooked()` in `app/hooks.py` waits until the hook has registered
itself under its thread's id and Windows has handed back its handle. It took
7.6–8.4 ms on this machine, under both interpreters. With it, the same test
passes: the key fires its action once and never reaches the listener behind.
It reads pynput's `SystemHook._HOOKS`, an internal; the two versions on this
machine (1.8.1 and 1.8.2) have it, and if a future one does not, `start()` logs
a warning after a second and carries on.
