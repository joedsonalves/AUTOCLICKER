---
tags: [trap, timing, clicker]
date: 2026-11-03
---

# Sleeping after each click loses the rate

The obvious loop — click, then `time.sleep(interval)` — never clicks at the
rate it is given. Each cycle lasts the interval **plus** the click **plus**
however late the sleep comes back, and on this machine a sleep is about half a
millisecond late and never shorter than ~1 ms. At "1 ms" that is 1.58 ms a
cycle: v1.5 reached 640 clicks a second, 64% of the slider.

## Why it would cost

The number on the screen is not the number in the game. At the small intervals
I use the turbo for, a third of the clicks were simply never sent, and the CPS
label kept promising them.

## What the app does

An absolute schedule — cycle *n* is due at `start + n × interval` — and a wait
that aims half a millisecond early (`app/timing.py`). Every interval from 1 to
100 ms now reaches 100.0% of its target, under both interpreters:
[[2026-11-03 - The rate before and after the absolute schedule]]. Fixed in #15;
the player uses the same wait, so its events land within half a millisecond of
their time too.
