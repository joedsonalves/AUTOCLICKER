---
tags: [decision, capture, storage]
date: 2026-11-03
---

# ADR 005 — CAPTURA lives next to the program

**Status:** accepted · **Date:** 2026-11-03

## Context

I asked for "o botão salvar leva a captura para a pasta CAPTURA", and then
corrected myself in the same sentence: maybe upload a capture later, "ou na
verdade ela já ficar salva para eu apenas selecione no dropdown". So the
folder is the library, the dropdown is its index, and bringing a file in from
elsewhere is the "upload".

## Decision

`app/library.py`:

- **Where:** `CAPTURA/` beside `Autoclicker.py`, or beside the `.exe` when it
  is built with PyInstaller. Created on the first save. It is mine, not the
  repository's (`.gitignore`).
- **Names:** what I type, made into a valid Windows file name — no
  `< > : " / \ | ? *`, no trailing dots, at most 80 characters, and `CON`,
  `NUL`, `COM1`… prefixed with `_`. The dropdown shows the file name. A name
  that already exists (Windows ignores case) is not overwritten without asking.
- **Saving:** written to a `.tmp` beside it and swapped in with `os.replace`,
  so a crash never leaves half a capture.
- **The list:** every `.json` in the folder, newest first.
- **Importing:** the file is read and checked as a capture first
  ([[ADR 004 - A capture is JSON, one event per line]]), then written into the
  folder under its own name, `(2)`, `(3)`… if taken. Nothing is written when
  the file is not a capture. Files over 50 MB are refused before reading; a
  UTF-8 BOM (Notepad) is accepted.

## Consequences

- Everything in `CAPTURA/` reads back as a capture, because nothing gets there
  without being one.
- Copying the program folder copies my captures with it.
