---
tags: [measurement, timing, clicker]
date: 2026-11-03
---

# The rate before and after the absolute schedule — 2026-11-03

The clicker engine run for 3 s at each interval with a click that does nothing
(so this is the timing alone), Python 3.12.8, this machine. The rate is the
clicks between the first and the last over the time between them.

| interval | target | before (#14) | after (#15) | median gap after |
|---|---|---|---|---|
| 1 ms | 1000/s | 629.0/s (62.9%) | **1000.0/s** | 1.053 ms |
| 2 ms | 500/s | 376.0/s (75.2%) | **500.0/s** | 2.064 ms |
| 5 ms | 200/s | 182.6/s (91.3%) | **200.0/s** | 4.984 ms |
| 10 ms | 100/s | 95.2/s (95.2%) | **100.0/s** | 10.006 ms |
| 50 ms | 20/s | 19.8/s (98.9%) | **20.0/s** | 50.014 ms |
| 100 ms | 10/s | 10.0/s (99.6%) | **10.0/s** | 100.010 ms |

Python 3.11.15 after #15: 100.0% at every interval as well.

## What changed

- **Before:** a cycle, then wait the interval. Every cycle cost the interval
  plus the click plus the sleep's overshoot; at 1 ms the sleep alone takes
  1.58 ms ([[2026-11-03 - Waits on this machine]]). v1.5 reached 640/s here;
  the engine of #5–#14 was slightly worse at 2 ms (376 vs 407/s), because its
  wait was sliced into 20 ms pieces, each overshooting.
- **After:** cycle *n* is due at `start + n × interval`, and the wait asks each
  sleep for 0.5 ms less than it needs and returns when less than that is
  left. A late cycle is paid back by a shorter next wait.

## The price

At 1 and 2 ms a single sleep cannot be shorter than ~1.05 ms, so the schedule
keeps the average by sometimes firing a cycle right after the previous one: the
minimum gap was 0.005 ms at 1 ms. The average is exact; the spacing is not.
From 5 ms up the gaps are regular (4.33–5.58 ms at 5 ms).

A cycle longer than the interval (a sequence of keys, say) does not leave a
debt to be paid in a burst: more than two intervals or 5 ms behind, the
schedule starts counting from now. Tested: a 50 ms cycle at a 5 ms interval
never clicked twice within 45 ms.
