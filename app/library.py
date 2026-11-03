"""The CAPTURA folder: every capture I save, ready to be picked from a list.

The folder lives next to the program — next to the .exe when it is built
with PyInstaller — and is created the first time something is saved in it.
What is in it is always a valid capture: Salvar writes it whole, and a file
brought in from elsewhere is read and checked before it is written there.
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .capture import Capture, CaptureError, dumps, loads

FOLDER_NAME = "CAPTURA"
SUFFIX = ".json"
MAX_IMPORT_BYTES = 50 * 1024 * 1024  # an hour of constant movement is ~11 MB

_BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
             *(f"LPT{i}" for i in range(1, 10))}


def app_dir() -> Path:
    """The folder the program runs from: the repository, or the .exe's folder."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def safe_name(name: str) -> str:
    """A capture name that is also a valid Windows file name; "" if nothing is left."""
    name = _BAD_CHARS.sub("", name)
    name = re.sub(r"\s+", " ", name).strip().rstrip(". ")[:80].rstrip(". ")
    if name.split(".")[0].upper() in _RESERVED:
        name = f"_{name}"
    return name


def default_name(now: datetime | None = None) -> str:
    return (now or datetime.now()).strftime("captura %Y-%m-%d %H-%M-%S")


def read_text(path: Path) -> str:
    # Notepad may save UTF-8 with a BOM, which json refuses.
    return Path(path).read_text(encoding="utf-8-sig")


@dataclass(frozen=True)
class Entry:
    name: str          # what the dropdown shows: the file name without .json
    path: Path
    modified: float


class Library:
    def __init__(self, folder: Path | None = None):
        self.folder = Path(folder) if folder else app_dir() / FOLDER_NAME

    def entries(self) -> list[Entry]:
        """Every capture in the folder, the newest first."""
        if not self.folder.is_dir():
            return []
        found = [Entry(p.stem, p, p.stat().st_mtime)
                 for p in self.folder.glob("*" + SUFFIX) if p.is_file()]
        found.sort(key=lambda e: (-e.modified, e.name.lower()))
        return found

    def names(self) -> list[str]:
        return [e.name for e in self.entries()]

    def path_for(self, name: str) -> Path:
        return self.folder / (safe_name(name) + SUFFIX)

    def exists(self, name: str) -> bool:
        return bool(safe_name(name)) and self.path_for(name).exists()

    def save(self, capture: Capture, name: str, overwrite: bool = False) -> str:
        """Write a capture under a name; returns the name as it was saved."""
        clean = safe_name(name)
        if not clean:
            raise ValueError("Dê um nome à captura.")
        path = self.path_for(clean)
        if path.exists() and not overwrite:
            raise FileExistsError(clean)
        self.folder.mkdir(parents=True, exist_ok=True)
        # Written beside it and swapped in, so a crash never leaves half a capture.
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(dumps(capture), encoding="utf-8")
        os.replace(tmp, path)
        return clean

    def load(self, name: str) -> Capture:
        return loads(read_text(self.path_for(name)))

    def delete(self, name: str) -> None:
        self.path_for(name).unlink(missing_ok=True)

    def unique_name(self, base: str) -> str:
        name, n = base, 2
        while self.path_for(name).exists():
            name = f"{base} ({n})"
            n += 1
        return name

    def import_file(self, source: Path) -> str:
        """Bring a capture in from anywhere, after reading it; returns its name here.

        Nothing is written unless the whole file reads as a capture.
        """
        source = Path(source)
        if source.stat().st_size > MAX_IMPORT_BYTES:
            raise CaptureError("o arquivo é grande demais para ser uma captura")
        capture = loads(read_text(source))
        name = self.unique_name(safe_name(source.stem) or "captura")
        return self.save(capture, name)
