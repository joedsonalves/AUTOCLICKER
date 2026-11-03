---
tags: [trap, operation, python]
date: 2026-11-03
---

# A message about a failed import must come before the import

v1.5 imported pyautogui, pynput and pywin32 on its first lines, and caught
`ImportError` inside `main()` to print "Bibliotecas não instaladas!" and the
pip line. `main()` only runs after the module has finished importing — so a
missing library raised on line 3, and the message meant for exactly that case
could never be reached. With [[python is not py on this machine]], that case is
one `python Autoclicker.py` away.

## What the app does

Everything that needs a library outside the standard one is imported inside a
`try` at the top of `Autoclicker.py`. `app/requirements.py`, standard library
only, turns the failure into a dialog (and a console line) that names the
library, **the interpreter that is running**, and the pip line for that
interpreter:

```
"C:\...\hermes-agent\venv\Scripts\python.exe" -m pip install pynput
```

An `ImportError` from my own code (a name that does not exist in `app.clicker`)
is not disguised as a missing library: it is raised as it is. Checked by
running the app with pynput blocked. Fixed in #18; `requirements.txt` lists
what to install.
