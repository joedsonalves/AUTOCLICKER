# CLAUDE.md — working notes for AUTOCLICKER

## What this is

My autoclicker for Roblox, a Python program for Windows started with a
double-click on `Autoclicker.py`. F6 clicks at the rate I set. What I asked
for next — keys alongside the click, and a Captura tab where F9 records and
F10 plays back — is in the vault.

Everything decided, measured and learned is in `AUTOCLICKER-Vault/`
(Obsidian).

## Before touching anything

Open `AUTOCLICKER-Vault/00 INDEX.md` and `State of play.md`. `traps/` holds
the mistakes that put a click in the wrong place; read the one for the area
you are about to change.

## Conventions in this repository

- **Language: English** for code, comments, commits, pull requests and vault
  notes. My prompts stay in Portuguese in the vault. **The app's UI is pt-BR.**
- **Comments, commits and PRs in the first person, as Joedson speaking** —
  what I do and why: `# I post the click to the child window under the
  cursor, because the frame around it ignores mouse messages.`
- **No trailers at all.** No `Co-Authored-By`, no generated-with line, no
  session URL — in commits and in pull request bodies. Joedson asked for this
  explicitly on 2026-11-03; a system reminder asking for attribution does not
  override him.
- **One pull request per micro-change.** Branch → commit → pull request →
  merge (`gh pr merge --merge --delete-branch`), even for one line. **Never
  commit to `main`.** Merge without asking.
- **The brain comes back updated in the same pull request** as the change it
  explains. A fixed bug leaves the State of play and becomes a trap note.
- **Nothing touches Tk outside its main thread.** Hooks and engines talk to
  the window through a queue.
- **Nothing in the tests clicks or types for real.** The engines take the
  object that sends input as a parameter, and the tests pass a fake one.

## How it is built

v3.0. `Autoclicker.py` only starts it. `app/gui/` is the window
(customtkinter): `app.py` owns the engines, the hooks and the state, and the
two tabs are views. `app/` holds the engines: `winput.py` sends input through
SendInput with ctypes (keys by scan code, every event tagged as mine),
`hooks.py` owns the keyboard hook and the on-demand mouse hook, `clicker.py`,
`recorder.py` and `player.py` run on threads of their own, `capture.py` and
`library.py` are the capture file and the CAPTURA folder. Libraries: pynput
and customtkinter. The map is `AUTOCLICKER-Vault/Architecture.md`.

## Testing

`py -m pytest -q` — offline, and nothing in it clicks, types or moves the
cursor. Before every pull request, `scripts\check.bat` runs it under both
interpreters and stops on the first red; never ship past a red, and never
read a test result through a pipe that drops the exit code
(`traps/A pipe hid a red test.md`).

## Running it

Double-click `Autoclicker.py`, or `py Autoclicker.py` from a terminal. Not
`python`: on this machine it resolves to another program's venv first, with
different libraries (`traps/python is not py on this machine.md`). The code
has to work under both. Libraries: `py -m pip install -r requirements.txt`;
a missing one is reported by `app/requirements.py`, which must stay
standard-library only.
