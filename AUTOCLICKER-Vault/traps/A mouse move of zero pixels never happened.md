---
tags: [trap, testing, mouse]
date: 2026-11-03
---

# A mouse move of zero pixels never happened

To check the recorder against the real mouse hook without moving my cursor, I
sent a relative move of (0, 0) "by hand". The hook saw nothing at all — not a
filtered event, no event. Windows drops a relative move that does not change
the position before any low-level hook is called. The recorder was fine; the
test input did not exist.

## Why it would cost

A test built on it would "prove" the mouse path is broken, or, worse, a test
that expects nothing would pass for the wrong reason.

## What I do instead

An **absolute** move of one pixel and back, built with `winput.normalize`:
imperceptible, and the cursor ends exactly where it started. The hook saw
`0x200` at x+1 and then at x, and the recorder kept both with those exact
pixels — which is also the first time `normalize` was checked against the real
desktop rather than against arithmetic: it landed on the pixel it aimed at.
