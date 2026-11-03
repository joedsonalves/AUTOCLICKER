---
tags: [trap, hotkeys]
date: 2026-11-03
---

# A hotkey the game also sees does two things

v1.5 listened to F6, F7 and F8 without stopping them, so every press also
reached the app in focus. In Chrome or Edge, F7 asks whether to turn on caret
browsing — a dialog over the game I was clicking. And the hotkeys I asked for
next are worse: **F9 opens Roblox's developer console**, the very window I want
to record in.

## Why it would cost

Starting a recording would open a console over the game, and the recording
would start with me closing it.

## What the app does

The keyboard hook swallows its hotkeys, the press and the release, before any
other program sees them — [[ADR 002 - One keyboard hook, decided in its filter]].
While the app is open, F6–F8 (and F9/F10 when they arrive) belong to it.
Fixed in #4.
