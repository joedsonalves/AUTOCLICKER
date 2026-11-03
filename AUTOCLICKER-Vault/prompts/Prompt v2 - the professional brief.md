---
tags: [prompt]
date: 2026-11-03
---

# Prompt v2 — the professional brief

[[Prompt v1 - as I wrote it]], made precise. Where v1 left a choice open, the
choice I made is written here, so the code has something to be checked against.

## 1. Keys in the autoclicker

- A switch turns key presses on. The mouse click gets its own switch, so I can
  run keys only, clicks only, or both.
- **How many:** 1 to 10 key slots.
- **Which:** I set a slot by pressing the key itself — any key, including Space,
  Shift, the arrows and the F-keys, except the app's own hotkeys. Esc cancels.
- **In sequence or together with the click:**
  - *Em sequência* — every cycle clicks first, then presses each key in order,
    one after the other, with a gap between them.
  - *Junto com o clique* — every cycle holds all the keys down, clicks while
    they are held, then lets them go (Shift+click; a chord when the mouse is
    off).
- How long a key stays down, and the gap between keys, are settings: a game
  misses a key that goes down and up inside one frame.
- Every key the clicker pressed is released when it stops, however it stops.

## 2. The Captura tab

- **F9** starts recording, F9 again stops. It records mouse movement, clicks
  of every button, the wheel, and every key going down and up — each with its
  time.
- It does not record the hotkeys themselves, nor what I do inside the
  autoclicker's own window.
- **F10** plays the current capture, F10 again stops. Repetitions (or a loop
  until I stop it) and speed are settings.
- **Salvar** writes the capture to `CAPTURA/<nome>.json`, next to the program.
- Every capture in `CAPTURA/` is listed in a dropdown, and picking one loads it,
  ready for F10. No upload step — but a capture file from somewhere else can be
  imported into the folder.
- Keys and buttons the playback pressed are released when it stops.
- One thing drives the input at a time: starting a recording or a playback
  stops the clicker, and the other way round.

## 3. The new face, and the bugs

After the features: a modern dark interface, and every bug in [[State of play]]
fixed, each in its own pull request.

## 4. How the work is done

- This brain, updated in the same pull request as the change it explains.
- One pull request per micro-change: branch, commit, pull request, merge.
- Commits, pull requests and code comments in the first person, as me. No
  trailers.
