---
tags: [trap, tkinter, ui]
date: 2026-11-03
---

# A frame in a canvas does not follow its width

v1.5 scrolled its column by putting a frame inside a Canvas with
`canvas.create_window((0, 0), window=frame, anchor="nw")`. A window item keeps
the width it asked for; nothing told it to follow the canvas. Widen the window
and the content stayed at its natural width, against the left edge, with the
380 px sliders fixed besides.

## What the app does

The new face scrolls with `CTkScrollableFrame`, whose inner frame is resized
with its canvas, and every card is gridded `sticky="ew"` in a column with
weight 1. Photographed at 580 and at 900 pixels wide: every card, the slider,
the start button and the stat tiles stretch to the width. Gone with v1.5's
widgets in #23.
