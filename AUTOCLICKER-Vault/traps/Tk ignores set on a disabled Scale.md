---
tags: [trap, tkinter, ui]
date: 2026-11-03
---

# Tk ignores set on a disabled Scale

Turning turbo off in v1.5 ran, in this order:

```python
self.multi_slider.config(state='disabled')
self.multi_slider.set(1)
```

Tk's documentation for `scale set`: the command has no effect if the scale is
disabled. So the slider stayed on its last value, its `command` never ran, and
the label kept saying "5x" with turbo off. Reproduced in the first pull
request: 5 and "5x". Harmless to the clicking (turbo off sent one click per
cycle anyway), but the window said one thing and did another.

## What the app does

The new face has no turbo switch and no disabled slider: *Cliques por ciclo*
is a stepper that is always live, from 1 to 20, and 1 is simply "no turbo".
Gone with v1.5's widgets in #23. The lesson stays: set a widget's value
**before** disabling it.
