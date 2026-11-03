---
tags: [trap, keyboard, shutdown]
date: 2026-11-03
---

# Closing with a key held leaves it held

A key the app pressed through SendInput is down for Windows until the app
sends its release. The engines release everything they hold when a run ends
([[ADR 003 - Keys go in sequence or together with the click]],
[[ADR 007 - Playback keeps the recording's clock]]) — but their threads are
daemons. Close the window in the middle of a hold, the process exits, the
daemon thread is killed before its `finally`, and Shift (or W, in a game)
stays down until I press it myself.

## What the app does

The window's close button goes through `on_close`: it stops a recording (and
its mouse hook), then stops the clicker and the player **waiting up to half a
second** for each to let go — which takes one 20 ms slice — then unhooks the
keyboard and only then destroys the window. Checked under the real main loop:
closed in the middle of a five-second hold of E, the last thing sent was
E's release. Fixed in #17.
