---
tags: [trap, threads, clicker]
date: 2026-11-03
---

# A sleeping loop wakes into the next run

v1.5's click loop ran `while self.running:` and slept the interval after every
click. Stopping set `running = False`; starting set it back to True and
launched a new loop. If I started again before the old loop's sleep ended, the
old loop woke up, found `running` True — not its own True, the next run's — and
carried on beside the new one.

Reproduced with the click replaced by a counter: at a 1000 ms interval, stop
and start within 0.4 s gave **1.97 clicks per second and two click threads
alive**. With F6 that is two quick presses; with the hotkey repeat
([[Holding a key repeats it]]) it did not even take two.

## Why it would cost

Double the rate I set, with nothing on screen to say so — and every extra
quick restart adds another loop.

## What the app does

`app/clicker.py` gives every run its own stop event and its own counters. A
loop only ever reads its own event, so an old one wakes up, sees that *it* was
stopped, and leaves without clicking. `test_a_quick_stop_and_start_leaves_one_loop_clicking`
repeats the reproduction and expects one thread. Fixed in #5.
