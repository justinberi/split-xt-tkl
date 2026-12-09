# split-xt-tkl

A wireless split tenkeyless (80 % ANSI) keyboard with low-profile Kailh Choc v2 switches, designed in KiCad 10.

![layout](Hardware/layout/split-tkl.svg)

* **90 keys, two halves:** 44 on the left (with a 3-wide F-key block) and 46 on the right (with the navigation cluster and arrows). Soldered Kailh Choc v2 switches (low profile, MX stem; no hot-swap) and per-key RGB (SK6812MINI-E, reverse mount).
* **No controller board, no ribbon cable.** Each half carries its own nRF52840 module (Ebyte E73), LiPo charger, 3.3 V regulator, power switch and two protected USB-C ports, on a 22 × 92 mm core bar along its top edge. A flat cell (up to 20.5 × 89 × 4 mm) lies beside the bar, in a pocket in the PCB.
* **Wireless or wired.** The halves talk over Bluetooth, or over a USB-C cable between their link ports, which also powers and charges the other half (an ideal diode on the link input keeps the voltage high enough for the charger; charging both halves from one cable needs a port that supplies more than 500 mA).
* **Rejoinable.** Both split edges follow the same stepped line along the key-cell boundaries, the case's split faces on that line (each PCB 1.0 mm inside it, enclosed by the case). The cased halves butt together into a one-piece TKL with an unbroken 19.05 mm grid.
* **Printed case.** Two printed parts per half, 7.4 mm, flat top and bottom, the PCB recessed 1.0 mm inside the top part's skirt so no board edge shows, flush USB-C ports and a printed power-switch cap; five M2.5 countersunk screws per half from the top into hex nuts (`Hardware/case/`). The review-22 FR4 layer-cake case (8.2 mm) is kept as an alternative; it needs a frame layer round the recessed PCB before it can be ordered again.
* **One-sided assembly,** ordered as one JLC panel for both halves.

## Repository

| path | content |
|---|---|
| [`Hardware/kicad/split-tkl/`](Hardware/kicad/split-tkl/README.md) | the current design: both halves, both core bars, the panel and fab files, firmware notes, review history |
| [`Hardware/kicad/`](Hardware/kicad/README.md) | index of the KiCad designs, STEP exports and BOM reviews |
| [`Hardware/case/`](Hardware/case/README.md) | the printed case (STLs, generator report, SolidCraft assembly) and the FR4 alternative |
| `Hardware/keycaps/` | the 3D-printed spacebars (SolidCraft) |
| `Hardware/layout/` | layout and keycap drawings ([keycap set](Hardware/layout/split-tkl-keycaps.svg)) |
| `tools/` | layout generation, routing, review and production scripts (`tools/tkl/` for the split TKL) |
| `Firmware/` | upstream RMK and ZMK configurations (submodules), kept for reference; the pin map for this hardware is in the split-TKL notes |

## Origin and license

This design was inspired by the original **zx66**, [zx66-keybord](https://github.com/zongxin1993/zx66-keybord) by xin zong (MIT): an MX-switch 66-key split keyboard with a separate nRF52840 core board on a ribbon cable. Its core circuit (nRF52840 module, TP4054 charger, XC6220 regulator) was the starting point. Everything else has been redone: the split TKL layout, Choc v2 switches, the integrated core bar, the USB-C link port with power sharing, input protection, the P-FET power switch, and the fixes from the design reviews. The earlier 66-key version of this redesign was removed after review 21; it is in the history (`git worktree add ../zx66-integrated 968ac79`).

MIT licensed: see [LICENSE](LICENSE).
