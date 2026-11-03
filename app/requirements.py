"""What the app needs installed, and what to tell me when it is missing.

Standard library only: this module is what runs when something else could
not be imported. On this machine `python` and `py` are different
interpreters with different libraries, so the message names the interpreter
that is running and gives the pip line for that one.
"""
from __future__ import annotations

import sys

#: Third-party modules the app imports, and the pip package of each.
PACKAGES = {"pynput": "pynput", "customtkinter": "customtkinter"}


def missing_library_message(module: str, python: str | None = None) -> str:
    package = PACKAGES.get(module, module)
    python = python or sys.executable
    return (f"Falta a biblioteca \"{package}\" neste Python:\n{python}\n\n"
            f"Abra o Prompt de Comando e rode:\n\n\"{python}\" -m pip install {package}\n\n"
            "Depois abra o AutoClicker de novo.")


def is_missing_library(error: ImportError) -> bool:
    """A library that is not installed — not a mistake inside my own code."""
    return (error.name or "").split(".")[0] in PACKAGES


def explain_and_exit(error: ImportError) -> None:
    """Say which library is missing and how to install it, in a dialog and on the console."""
    if not is_missing_library(error):
        raise error
    message = missing_library_message(error.name.split(".")[0])
    print(message, file=sys.stderr)
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror("AutoClicker — falta uma biblioteca", message, parent=root)
        root.destroy()
    except Exception:
        pass  # no Tk at all: the console line is all there is
    sys.exit(1)
