---
tags: [decision, capture, recorder]
date: 2026-11-03
---

# ADR 006 — The recorder leaves my window out, and never a release

**Status:** accepted · **Date:** 2026-11-03

## Context

F9 records "tudo que eu fizer": the mouse moving, every click, every key. But
not everything I do while recording is the thing I mean to record. I may start
and stop the recording from the window's buttons, scroll the window, type a
name for the capture. Replayed, a click on my own Stop button would stop the
replay, or worse, start another recording.

And a recording can end in the middle of anything: a key held, a button down
while dragging.

## Decision

`app/recorder.py`, fed by the keyboard hook's tap and by a mouse hook
(`MouseHook` in `app/hooks.py`) that only runs while recording:

- **My own windows are left out.** A click, a wheel turn or a move over any
  window of this process — the main window, a dialog, a dropdown — and a key
  pressed while one of them is in front. "Mine" is decided by the process id
  of the window, so it covers windows the app has not opened yet.
- **Never a release.** A release is recorded whenever its press was,
  wherever the cursor is by then; a release whose press was left out, or
  happened before the recording started, is dropped. So a replay never leaves
  a key or a button down, and never lets go of something it did not press.
- **Hotkeys and my own input never get there**: the keyboard hook swallows
  the hotkeys before the tap, and both hooks drop events tagged as mine
  ([[ADR 001 - Keys go out as scan codes, tagged as mine]]).
- **Moves are kept one every 5 ms**, and the last one always. A mouse reports
  up to 1000 positions a second; 200 is plenty to replay a path, and every
  button and wheel event carries its own position. Moves can be switched off.
- **Held keys repeat in the recording** as they did on the keyboard, counted
  once.

## Consequences

- A capture is safe to replay in a loop: it ends with nothing held, and
  contains nothing aimed at the autoclicker.
- Checked against the real hooks under both interpreters: F24 and a one-pixel
  move "by hand" were recorded with their exact pixels; the same key and move
  tagged as mine never reached the recorder. The hook was up 2.7 ms after
  `start()`.
- [[A mouse move of zero pixels never happened]] — learned while testing it.
