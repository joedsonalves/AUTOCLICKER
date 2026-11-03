---
tags: [operation]
date: 2026-11-03
---

# Running it

Double-click `Autoclicker.py`. Windows opens `.py` files with the `py`
launcher, which runs **Python 3.12**
(`C:\Users\romeu\AppData\Local\Programs\Python\Python312`).

From a terminal it is `py Autoclicker.py` — not `python`. See
[[python is not py on this machine]].

## Libraries (v1.5)

pyautogui, pynput and pywin32, all installed in Python 3.12:

```
py -m pip install pyautogui pynput pywin32
```

## Hotkeys (v1.5)

| Key | What it does |
|---|---|
| F6 | start / stop |
| F7 | faster (interval −10 ms) |
| F8 | slower (interval +10 ms) |
