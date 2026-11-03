---
tags: [trap, threads, tkinter]
date: 2026-11-03
---

# A thread that calls Tk dies with the window

v1.5 kept the statistics fresh with two threads — one for the clicks per
second, one for the time — each calling `root.after(...)` once a second from
its own thread. tkinter forwards such calls to the main thread *while the main
loop runs*, which is why it seemed fine. Close the window while clicking and
the main loop is gone: both threads raised
`RuntimeError: main thread is not in main loop`. Reproduced with the real main
loop in the first pull request.

The same threads made the CPS label lie: they stopped updating when the
clicker stopped, so the last partial second (4 CPS) stayed on screen.

## What the app does

No thread touches Tk. The window already polls a queue every 30 ms in its own
thread (for the hotkeys); the statistics are read from the engine there:
clicks, the real rate over the last second (0 when stopped), the time. Closing
the window while clicking, with a key held for five seconds, printed nothing
on stderr. Fixed in #17, with [[Closing with a key held leaves it held]].
