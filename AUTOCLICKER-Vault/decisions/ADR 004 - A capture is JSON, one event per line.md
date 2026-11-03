---
tags: [decision, capture, format]
date: 2026-11-03
---

# ADR 004 — A capture is JSON, one event per line

**Status:** accepted · **Date:** 2026-11-03

## Context

F9 will record everything I do with the mouse and the keyboard, Salvar will
write it to `CAPTURA/`, and I asked to be able to bring a capture in from
elsewhere ("fazer o upload dessa captura"). So a capture is a file that
outlives the program that wrote it, may be read by a person, and may arrive
from outside the folder — broken, or written by something else.

## Decision

`app/capture.py` defines a capture as a list of events, each at `t` seconds
from the start of the recording:

| row | event |
|---|---|
| `["m", t, x, y]` | the cursor reached a screen pixel |
| `["b", t, x, y, button, down]` | a button (`left`, `right`, `middle`, `x1`, `x2`) went down (1) or up (0) |
| `["w", t, x, y, delta, horizontal]` | the wheel turned; 120 is one notch |
| `["k", t, vk, scan, extended, down]` | a key, exactly as the hook saw it |

The file is JSON — `app`, `kind`, `version`, `created`, `duration`, `screen`
(the desktop's left, top, width and height when it was recorded) and
`events` — with **one event per line**. Times are kept to 0.1 ms.

Reading is strict and speaks pt-BR: every row is checked for its kind, its
arity, its types and its ranges (a coordinate beyond 100 000 px, a key outside
1–254, a button that does not exist), and the first bad one fails the whole
file with *which event and why*. A newer `version` is refused by number.
Events out of order are sorted by time; a `duration` shorter than the last
event is stretched to it.

## Consequences

- No dependency: `json` is in the standard library, and the file opens in
  Notepad. A recording of a minute with the mouse moving the whole time is a
  few thousand short lines.
- Keys keep their scan code and extended bit
  ([[ADR 001 - Keys go out as scan codes, tagged as mine]]), so a replay sends
  what the keyboard sent.
- The screen is stored so that playback can tell when the desktop has
  changed size since the recording; coordinates are absolute pixels.
- Flags written by hand as `true`/`false` are accepted; 0.5 is not.
