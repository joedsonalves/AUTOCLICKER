---
tags: [measurement, timing]
date: 2026-11-03
---

# Waits on this machine — 2026-11-03

How long a wait really takes, because every interval in the app is one.
200 samples for each value, timed with `perf_counter`, on Windows 11 Pro
(build 26300) with nothing heavy running, under both interpreters
([[python is not py on this machine]]).

| asked | `time.sleep` mean / p95 | `Event.wait` mean / p95 |
|---|---|---|
| 0.5 ms | 1.06 / 1.36 ms | 15.49 / 16.10 ms |
| 1 ms | 1.58 / 1.66 ms | 15.49 / 16.16 ms |
| 2 ms | 2.49 / 2.66 ms | 15.53 / 16.13 ms |
| 5 ms | 5.39 / 5.60 ms | 15.53 / 16.17 ms |
| 10 ms | 10.36 / 10.60 ms | 15.50 / 16.09 ms |

Python 3.12.8; 3.11.15 gave the same numbers within 0.02 ms.

## The rate v1.5 really reaches

Its loop clicks, then sleeps the interval. Run for 3 s at each interval with a
click that does nothing, so this is the timing alone — a real click only adds
to it:

| interval | target | reached |
|---|---|---|
| 1 ms | 1000/s | 640.5/s (64%) |
| 2 ms | 500/s | 407.2/s (81%) |
| 5 ms | 200/s | 185.3/s (93%) |
| 10 ms | 100/s | 96.7/s (97%) |
| 50 ms | 20/s | 20.0/s |
| 100 ms | 10/s | 10.0/s |

## What it means

- **`Event.wait(t)` never waits less than one 15.6 ms tick.** It goes through a
  lock with a millisecond timeout, which the system timer rounds up. A loop that
  waits on an Event cannot pass ~64 cycles per second, whatever the slider says.
- **`time.sleep` is high-resolution since Python 3.11, but it overshoots by
  0.4–0.6 ms and never sleeps less than ~1 ms.** Sleeping the interval after
  each click adds that overshoot to every cycle.

## What follows

- Waits are `time.sleep` in short slices with a stop flag checked between them,
  never `Event.wait`.
- The schedule is absolute: cycle *n* is due at `start + n × interval`, so the
  overshoot of one sleep is paid back by the next instead of adding up.
