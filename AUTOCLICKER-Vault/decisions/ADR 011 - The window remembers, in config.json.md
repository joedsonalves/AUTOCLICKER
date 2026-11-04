---
tags: [decision, settings]
date: 2026-11-03
---

# ADR 011 — The window remembers, in config.json

**Status:** accepted · **Date:** 2026-11-03

## Context

Every launch started from 100 ms, no keys, the Autoclicker tab: the slots I
had set by pressing each key, the speed I play at, the badge I switched off
for a recording — all gone each time. And I tend to close the console that
`py` opens rather than the window, which ends the process without any close
handler running.

## Decision

`app/settings.py` and `config.json` next to the program (gitignored, like
`CAPTURA/`):

- **What:** the Autoclicker tab (interval, mouse, button, clicks per cycle,
  where, keys on/off, how many, every slot with its scan code and extended bit,
  mode, hold, gap); the Captura tab's options (moves, repetitions, loop,
  speed); the window (tab, badge, *Fixar no topo*, and since #29 the face —
  [[ADR 012 - Two faces, one palette in pairs]]); and the capture loaded last,
  if it is in CAPTURA — loaded again, ready for F10.
- **Not** the background target: a window handle means nothing in the next
  session.
- **When:** every half second the window compares what it would save with what
  it saved, and writes only on a difference; and once more on close. So closing
  the console loses at most half a second of changes. (It was every 2 seconds
  until #30, when I asked again that the configuration be kept; the look costs
  a few widget reads, the write happens only on a change.)
- **Said, not hidden** (#30): a line under the Autoclicker tab's cards says the
  configuration is kept and comes back on the next launch. If `config.json`
  cannot be written, the same line says so in red, and why; the next change
  that saves puts it back. Until #30 a failure to write was swallowed in
  silence.
- **How:** written whole and swapped in with `os.replace`; read defensively — a
  missing, broken, hand-edited or other-version file gives back nothing and the
  window starts from its defaults; every value is checked again where it is
  used (a slot with a key of 300 is no slot; an interval of "fast" is 100 ms).

- **Limpar** (#31): *Limpar configuração*, next to that line, puts the
  Autoclicker tab back to how it first opens — 100 ms, left click at the
  cursor, every slot empty, no target. It asks first (a yes/no like *Excluir*),
  stops the clicker if it runs, and writes the defaults at once instead of at
  the next look. The Captura tab and the saved captures are not touched: I
  asked to clear the autoclicker's configuration, not my recordings.

## Consequences

- Deleting `config.json` resets everything; *Limpar configuração* resets the
  Autoclicker tab only.
- The tests point the window at a config in a temporary folder; the suite never
  touches mine. Checked with the real app: F7 in one session (100 → 80 ms), the
  next session opened at 80 ms.
