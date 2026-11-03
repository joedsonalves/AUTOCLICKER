---
tags: [trap, clicker, target-window]
date: 2026-11-03
---

# A fallback that clicks for real defeats the background mode

The target-window mode exists so that the clicks go to one window while my
mouse does something else. v1.5 wrapped the posted click in a bare `except`
whose fallback was `self.mouse.click(Button.left, 1)` — a real click, wherever
my cursor happened to be at that moment. And when the target window was gone,
it returned without clicking but the loop still counted the click and the
status still said ATIVO.

## Why it would cost

The one mode that promises not to touch my mouse would click in whatever I was
doing instead, the moment anything went wrong; and a closed game would keep
"clicking" on the counter forever.

## What the app does

The engine has no fallback. Before each cycle it asks whether the target still
exists; when it does not, the run ends with the reason `target-gone`, nothing
is counted, and the window stops and says **JANELA ALVO FECHADA**. Fixed in #5,
with a test that expects zero calls of any kind.
