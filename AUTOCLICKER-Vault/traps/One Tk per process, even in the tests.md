---
tags: [trap, tkinter, testing]
date: 2026-11-03
---

# One Tk per process, even in the tests

The window's tests first created a fresh `CTk()` for every test — a new Tcl
interpreter each time — and destroyed it afterwards. Every few runs one of
them failed to start:

```
_tkinter.TclError: Can't find a usable init.tcl ...
couldn't read file ".../tcl8.6/init.tcl": No error
```

Measured on the window tests alone under the hermes interpreter: **5 runs out
of 8** had at least one such error, at a different test each time; the same
errors had shown up once under `py` too. The file is there; reading it again
and again in one process is what fails, for a reason Windows does not report
("No error").

## Why it would cost

A test gate that goes red at random is a gate I would learn to ignore — and
the gate exists because I once ignored a red ([[A pipe hid a red test]]).

## What the app does

The program creates exactly one Tk and keeps it, so it never met this. The
tests now do the same: `tests/conftest.py` holds one hidden `CTk` for the whole
session, the tabs are built inside it, and `App(master=...)` builds the window
as a `CTkToplevel` inside it. 0 failures in 8 runs afterwards. Found by the
gate in #23.
