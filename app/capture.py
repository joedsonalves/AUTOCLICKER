"""A capture: everything I did with the mouse and the keyboard, with its timing.

A capture is a list of events, each at `t` seconds from the moment the
recording started:

- Move(t, x, y) — the cursor reached a screen pixel;
- Button(t, x, y, button, down) — a mouse button went down or up there;
- Wheel(t, x, y, delta, horizontal) — the wheel turned (120 is one notch);
- Key(t, vk, scan, extended, down) — a key went down or up, exactly as the
  hook saw it.

On disk it is JSON with one event per line, so a capture can be read, and
diffed, by a person. Reading is strict: a capture can arrive from outside the
CAPTURA folder, and a broken or hostile file must fail with a clear message
instead of driving the mouse somewhere strange.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import NamedTuple, Union

APP = "autoclicker"
KIND = "capture"
VERSION = 1

BUTTONS = ("left", "right", "middle", "x1", "x2")
COORD_LIMIT = 100_000  # no desktop is this wide; anything beyond is a broken file


class Move(NamedTuple):
    t: float
    x: int
    y: int


class Button(NamedTuple):
    t: float
    x: int
    y: int
    button: str
    down: bool


class Wheel(NamedTuple):
    t: float
    x: int
    y: int
    delta: int
    horizontal: bool


class Key(NamedTuple):
    t: float
    vk: int
    scan: int
    extended: bool
    down: bool


Event = Union[Move, Button, Wheel, Key]


class CaptureError(ValueError):
    """A capture file that cannot be used; the message is shown to me as is (pt-BR)."""


@dataclass
class Capture:
    events: list = field(default_factory=list)
    duration: float = 0.0
    screen: tuple = (0, 0, 0, 0)          # left, top, width, height when recorded
    created: str = ""

    def counts(self) -> dict:
        """How many of each thing the capture does: presses, not releases."""
        c = {"moves": 0, "clicks": 0, "wheels": 0, "keys": 0}
        for e in self.events:
            if isinstance(e, Move):
                c["moves"] += 1
            elif isinstance(e, Button):
                c["clicks"] += e.down
            elif isinstance(e, Wheel):
                c["wheels"] += 1
            else:
                c["keys"] += e.down
        return c

    @property
    def empty(self) -> bool:
        return not self.events


# --- writing ---------------------------------------------------------------

def _row(e: Event) -> list:
    t = round(e.t, 4)
    if isinstance(e, Move):
        return ["m", t, e.x, e.y]
    if isinstance(e, Button):
        return ["b", t, e.x, e.y, e.button, int(e.down)]
    if isinstance(e, Wheel):
        return ["w", t, e.x, e.y, e.delta, int(e.horizontal)]
    return ["k", t, e.vk, e.scan, int(e.extended), int(e.down)]


def dumps(capture: Capture) -> str:
    head = {
        "app": APP,
        "kind": KIND,
        "version": VERSION,
        "created": capture.created or datetime.now().isoformat(timespec="seconds"),
        "duration": round(capture.duration, 4),
        "screen": list(capture.screen),
    }
    lines = ["{"]
    lines += [f"  {json.dumps(k)}: {json.dumps(v)}," for k, v in head.items()]
    rows = [json.dumps(_row(e), separators=(",", ":")) for e in capture.events]
    if rows:
        lines.append('  "events": [')
        lines += [f"    {r}," for r in rows[:-1]] + [f"    {rows[-1]}"]
        lines.append("  ]")
    else:
        lines.append('  "events": []')
    lines.append("}")
    return "\n".join(lines) + "\n"


# --- reading ---------------------------------------------------------------

def _num(v, what) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise CaptureError(f"{what} não é um número")
    return v


def _int(v, what, lo, hi) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise CaptureError(f"{what} fora do lugar: {v!r}")
    return v


def _flag(v, what) -> bool:
    if v in (0, 1) and not isinstance(v, float):
        return bool(v)
    raise CaptureError(f"{what} deveria ser 0 ou 1: {v!r}")


def _event(row, n) -> Event:
    where = f"evento {n}"
    if not isinstance(row, list) or not row or not isinstance(row[0], str):
        raise CaptureError(f"{where} não é um evento")
    kind, args = row[0], row[1:]
    arity = {"m": 3, "b": 5, "w": 5, "k": 5}.get(kind)
    if arity is None:
        raise CaptureError(f"{where}: tipo desconhecido {kind!r}")
    if len(args) != arity:
        raise CaptureError(f"{where}: esperava {arity} valores, veio {len(args)}")
    t = _num(args[0], f"{where}: o tempo")
    if t < 0:
        raise CaptureError(f"{where}: tempo negativo")
    if kind == "k":
        return Key(t, _int(args[1], f"{where}: a tecla", 1, 254),
                   _int(args[2], f"{where}: o scan code", 0, 0x1FF),
                   _flag(args[3], f"{where}: estendida"), _flag(args[4], f"{where}: pressionada"))
    x = _int(args[1], f"{where}: x", -COORD_LIMIT, COORD_LIMIT)
    y = _int(args[2], f"{where}: y", -COORD_LIMIT, COORD_LIMIT)
    if kind == "m":
        return Move(t, x, y)
    if kind == "b":
        if args[3] not in BUTTONS:
            raise CaptureError(f"{where}: botão desconhecido {args[3]!r}")
        return Button(t, x, y, args[3], _flag(args[4], f"{where}: pressionado"))
    return Wheel(t, x, y, _int(args[3], f"{where}: a roda", -120 * 1000, 120 * 1000),
                 _flag(args[4], f"{where}: horizontal"))


def loads(text: str) -> Capture:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError) as exc:
        raise CaptureError("o arquivo não é um JSON válido") from exc
    if not isinstance(data, dict) or data.get("app") != APP or data.get("kind") != KIND:
        raise CaptureError("o arquivo não é uma captura do AutoClicker")
    version = data.get("version")
    if version != VERSION:
        raise CaptureError(f"versão de captura {version!r} não suportada (esta é a {VERSION})")
    rows = data.get("events")
    if not isinstance(rows, list):
        raise CaptureError("a captura não tem a lista de eventos")
    events = [_event(row, n) for n, row in enumerate(rows, 1)]
    events.sort(key=lambda e: e.t)  # stable: same-time events keep their order
    duration = data.get("duration", 0)
    duration = max(_num(duration, "a duração") if duration else 0.0, events[-1].t if events else 0.0)
    screen = data.get("screen", [0, 0, 0, 0])
    if (not isinstance(screen, list) or len(screen) != 4
            or not all(isinstance(v, int) and not isinstance(v, bool) for v in screen)):
        screen = [0, 0, 0, 0]
    created = data.get("created", "")
    return Capture(events, float(duration), tuple(screen), created if isinstance(created, str) else "")
