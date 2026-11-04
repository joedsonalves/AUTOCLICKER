"""What the window remembers between sessions: config.json, next to the program.

Written whole and swapped in, like a capture, so a crash never leaves half a
file; and read defensively — a file that is missing, broken, edited by hand
or written by another version gives back nothing, and the window starts with
its defaults. Every value is checked again where it is used (`pick_*`).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .library import app_dir

FILE_NAME = "config.json"
VERSION = 1


def path() -> Path:
    return app_dir() / FILE_NAME


def load(file: Path | None = None) -> dict:
    """The saved settings, or {} when there are none worth reading."""
    try:
        data = json.loads(Path(file or path()).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return {}
    return data


def save(data: dict, file: Path | None = None) -> None:
    file = Path(file or path())
    tmp = file.with_name(file.name + ".tmp")
    tmp.write_text(json.dumps({"version": VERSION, **data}, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    os.replace(tmp, file)


def section(data: dict, name: str) -> dict:
    value = data.get(name) if isinstance(data, dict) else None
    return value if isinstance(value, dict) else {}


def pick_int(data: dict, key: str, low: int, high: int, default: int) -> int:
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def pick_bool(data: dict, key: str, default: bool) -> bool:
    value = data.get(key)
    return value if isinstance(value, bool) else default


def pick_choice(data: dict, key: str, choices, default: str) -> str:
    value = data.get(key)
    return value if isinstance(value, str) and value in choices else default


def pick_str(data: dict, key: str, default: str = "") -> str:
    value = data.get(key)
    return value if isinstance(value, str) else default
