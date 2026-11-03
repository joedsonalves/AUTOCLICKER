---
tags: [trap, keyboard]
date: 2026-11-03
---

# An arrow key is Num 4 without the extended bit

`MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX)` is documented to return the E0
prefix of an extended key. On this machine (ABNT2, layout `0x0416`) it
returns `0x004B` for the left arrow — the scan code of **Num 4** — and does
the same for the whole cluster between the letters and the numpad:

| key | MapVirtualKey says | that code without the extended bit |
|---|---|---|
| ← ↑ → ↓ | 0x4B 0x48 0x4D 0x50 | Num 4, Num 8, Num 6, Num 2 |
| Insert / Delete | 0x52 / 0x53 | Num 0 / Num Del |
| Home / End | 0x47 / 0x4F | Num 7 / Num 1 |
| Page Up / Page Down | 0x49 / 0x51 | Num 9 / Num 3 |
| Num Lock | 0x45 | Pause |

`GetKeyNameText` on those codes prints exactly that: "Num 4", "Num 8",
"Pause". The prefix did come back for right Ctrl (E01D), right Alt (E038),
the Windows keys, Num / and the media keys.

Pause itself is `E1 1D 45` and has no plain scan code (it maps to 0), and
Print Screen comes back as 0x54, which is Sys Req.

## Why it would cost

An automation set to press ← would type 4 into the game's chat with Num Lock
on, or walk with the numpad's arrow — and nothing on screen would say why.

## What the app does

`EXTENDED_VKS` in `app/winput.py` lists the extended keys from the keyboard
documentation, and Pause, Print Screen, Break and the media keys go out by
virtual key (`SEND_BY_VK`). A key captured or recorded by the hook keeps the
scan code and extended bit the hook saw, so it never goes through the lookup
at all. See [[ADR 001 - Keys go out as scan codes, tagged as mine]].
