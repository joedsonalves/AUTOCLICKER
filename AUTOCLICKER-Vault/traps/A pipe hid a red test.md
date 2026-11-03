---
tags: [trap, process, testing]
date: 2026-11-03
---

# A pipe hid a red test

Pull request #20 was merged with one test failing under the hermes
interpreter. I ran both suites in one shell line, each piped into `tail -1` to
keep the output short, and chained the merge after them with `&&`. `tail`
succeeds whatever the tests did, so the chain went on: the line I was meant to
read said `1 failed, 222 passed`, and the merge happened beside it.

The test itself did not fail again in 4 plain runs, 12 runs of the timing
tests under both interpreters at once, nor 10 full runs. It was one of the
real-time tests whose bounds measured how busy the machine was as much as the
code: the rate at 2 ms had to land between 470 and 520 in one second, and two
"let go right away" tests allowed 100 ms.

## What I do now

- `scripts\check.bat` runs the whole suite under both interpreters and stops on
  the first red with exit code 1; my shipping script runs the same gate and
  refuses to open a pull request on a red.
- Real-time bounds are set by the bug they must catch, not by the best run:
  the rate test asks for 90% of the target (the old loop reached 63–75%), and
  "right away" is under 250 ms against a five-second hold.

Found and fixed in #21.

## The gate's first catch

On its first real use (#22) the gate refused to ship: a player test counted
every thread named "player" in the whole process and found one from another
test still winding down. Two tests counted threads that way (the player's and
the clicker's quick restart); both now hold on to the two runs they start and
check those threads alone. Green three times in a row under both interpreters
afterwards.
