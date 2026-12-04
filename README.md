# zx66

A 66-key wireless split keyboard with low-profile Kailh Choc v2 switches, designed in KiCad 10.

* **Two halves, no controller board, no ribbon cable.** Each half carries its own nRF52840 module (Ebyte E73), LiPo charger, 3.3 V regulator and two protected USB-C ports, on a 22 × 92 mm core bar along its top edge.
* **Wireless or wired.** The halves talk over Bluetooth, or over a USB-C cable between their link ports. One cable also powers and charges the other half.
* **Rejoinable.** The split edges sit exactly on the half-pitch line, so the halves butt together into a one-piece board with an unbroken 19.05 mm key grid. Magnets in the case can hold them together.
* **Per-key RGB** (SK6812MINI-E, reverse mount), on USB or battery, and hot-swap sockets.
* **One-sided assembly**, ordered as one JLC panel for both halves (about $160–190 for two keyboards' worth of assembled boards).
* The core bar is a reusable KiCad sheet + routed layout (script and design block) for other key layouts.

## Repository

| path | content |
|---|---|
| [`Hardware/kicad/`](Hardware/kicad/README.md) | the KiCad projects, fab files, STEP exports and the design notes |
| `Hardware/kicad/BOM_REVIEW.md` | BOM checked against live JLCPCB stock |
| `tools/` | review, routing and production scripts |
| `Firmware/` | upstream RMK and ZMK configurations (submodules), kept for reference; to be updated for this hardware |

## Origin and license

zx66 started from [zx66-keybord](https://github.com/zongxin1993/zx66-keybord) by xin zong (MIT), an MX-switch split keyboard with a separate nRF52840 core board on a ribbon cable. Its key layout and core circuit (nRF52840 module, TP4054 charger, XC6220 regulator) were the starting point. This design was redone from there: Choc v2 switches, the integrated core bar, USB-C link port with power sharing, input protection, and the review fixes listed in the hardware notes.

MIT licensed: see [LICENSE](LICENSE).
