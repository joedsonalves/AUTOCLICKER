"""Numbers the way I read them: pt-BR decimals and thousands, plurals, and the interval.

No Tk here, so all of it is tested without a window.

The interval slider is logarithmic. v1.5's went from 1 to 1000 ms in a
straight line, which put 1–50 ms — where the turbo lives — in the first
twentieth of its length; on a log scale every tenfold step gets the same
room, from 1 ms to 10 s. The box next to it takes anything up to 10 minutes.
"""
from __future__ import annotations

import math

MIN_MS = 1
SLIDER_MAX_MS = 10_000
MAX_MS = 600_000


def decimal(value: float, places: int = 1) -> str:
    return f"{value:.{places}f}".replace(".", ",")


def thousands(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def plural(n: int, one: str, many: str) -> str:
    return f"{thousands(n)} {one if n == 1 else many}"


def clamp_ms(ms: float) -> int:
    return int(min(max(round(ms), MIN_MS), MAX_MS))


def nice_ms(ms: float) -> int:
    """Round to steps a person would choose: 1 ms under 100, 5 under 1000, 50 above."""
    step = 1 if ms < 100 else 5 if ms < 1000 else 50
    return clamp_ms(round(ms / step) * step)


def slider_from_ms(ms: float) -> float:
    """Where an interval sits on the 0..1 slider."""
    ms = min(max(ms, MIN_MS), SLIDER_MAX_MS)
    return math.log10(ms) / math.log10(SLIDER_MAX_MS)


def ms_from_slider(position: float) -> int:
    position = min(max(position, 0.0), 1.0)
    return nice_ms(SLIDER_MAX_MS ** position)


def faster(ms: int) -> int:
    """F7: a fifth faster, and always at least one millisecond."""
    return clamp_ms(min(ms - 1, round(ms / 1.25)))


def slower(ms: int) -> int:
    """F8: a quarter slower, and always at least one millisecond."""
    return clamp_ms(max(ms + 1, round(ms * 1.25)))


def interval_text(ms: int) -> str:
    if ms < 1000:
        return f"{ms} ms"
    if ms < 60_000:
        seconds = ms / 1000
        return f"{decimal(seconds, 0 if seconds.is_integer() else 1)} s"
    minutes, seconds = divmod(round(ms / 1000), 60)
    return f"{minutes} min" + (f" {seconds} s" if seconds else "")


def rate_text(ms: int, per_cycle: int = 1, mouse: bool = True) -> str:
    """'10,0 cliques/s', or, for slow intervals, '1 clique a cada 2,5 s'."""
    unit_one, unit_many = ("clique", "cliques") if mouse else ("ciclo", "ciclos")
    count = per_cycle if mouse else 1
    per_second = 1000 / ms * count
    if per_second >= 1:
        return f"{decimal(per_second)} {unit_many}/s"
    return f"{plural(count, unit_one, unit_many)} a cada {interval_text(ms)}"


def clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def short_clock(seconds: float) -> str:
    """'0:12', '12:05', '1:02:05': the on-screen badge has little room."""
    s = int(seconds)
    if s < 3600:
        return f"{s // 60}:{s % 60:02d}"
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def counts_text(counts: dict, wheels: bool = False) -> str:
    """'1 clique · 3 teclas · 120 movimentos', with the plural where it belongs."""
    parts = [plural(counts["clicks"], "clique", "cliques"),
             plural(counts["keys"], "tecla", "teclas"),
             plural(counts["moves"], "movimento", "movimentos")]
    if wheels:
        parts.append(plural(counts["wheels"], "giro da roda", "giros da roda"))
    return " · ".join(parts)
