---
tags: [trap, tooling]
date: 2026-11-04
---

# A window off the screen is never painted

**What happened.** To photograph the light face without anything showing over
Roblox, I created the window outside the virtual screen and captured it with
`PrintWindow(PW_RENDERFULLCONTENT)`. The picture came back almost white: the
text of the labels, and not one card, button or switch. A window that had
first been painted on the screen and then moved away came out right — until I
switched its face out there: then it came back white too.

**Why.** Windows asks a window to paint only what lies on some monitor.
customtkinter draws its rounded shapes on Tk canvases, which draw when they are
exposed; outside every monitor nothing is ever exposed. And switching the face
withdraws the window and shows it again (customtkinter repaints the title bar
that way, under 5.2.2 and 6.0.0 alike), which throws away what was painted.

**Rule.** To photograph the window without it covering anything: create it on
a screen with `-alpha 0`, send it to the bottom with
`SetWindowPos(HWND_BOTTOM, …, SWP_NOACTIVATE)`, make it opaque there and capture
it with `PrintWindow`. A window covered by every other one is painted; one
outside the screens is not. Give it its face before it is created, not after.
Tk also takes the focus when it first maps a window: hand it straight back with
`SetForegroundWindow` to whoever had it.
