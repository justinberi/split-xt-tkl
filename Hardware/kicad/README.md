# zx66 KiCad hardware

Two KiCad 10 project sets live here:

| folder | what it is |
|---|---|
| `original/` | Faithful port of the EasyEDA Pro project `Hardware/JiLiChuang_ZX66_2026-02-28.epro2` (core-nrf52, left, right). Unchanged design, MX hot-swap. |
| `choc-v2/` | Low-profile redesign of the two key boards (Kailh Choc v2, Y moved, spacebar fixed). Use it with the unchanged `original/core-nrf52` core board. |

Open a `*.kicad_pro` in KiCad 10. Every project has its own `fp-lib-table` / `sym-lib-table` pointing at the `lib/` folder next to it, so nothing needs to be installed globally.

## `original/` — how the port was verified

The EasyEDA Pro v2 (`.epro2`/`.epru`) format is not supported by KiCad's importer, so it was converted with `tools/epru2kicad` (schematic + PCB + libraries). Checks run with `kicad-cli 10.0.8`:

* the schematic netlists match the EasyEDA PCB pad nets pin-for-pin (`tools/epru2kicad/netcmp.py`)
* `kicad-cli pcb drc --schematic-parity`: **0 parity differences, 0 unconnected items** on all three boards
* `kicad-cli sch erc`: **0 errors** (remaining warnings are EasyEDA-style net aliases, e.g. `P0.29` also labelled `COL3`)
* every track end lands on a pad/via of its own net (0 dangling of 3536)
* renders compared against the thumbnails EasyEDA stored in the project

Design rules are those of the EasyEDA project: 4 mil track–track, 6 mil everything else, 0.3/0.6 mm vias.
Known issues **inherited from the original** (kept on purpose in the faithful port):

* core-nrf52: the USB-C footprint's GND pads are 0.17 mm from its NPTH holes (DRC `hole_clearance`)
* left/right: traces run 0.15 mm from the LED cut-outs (fab houses usually want ≥ 0.2–0.3 mm)
* 3 stray vias connected on one layer only
* the spacebar / MO(2) dimension problem mentioned in the top-level README (see below)

## `choc-v2/` — what changed

| item | original | choc-v2 |
|---|---|---|
| switch | MX, Kailh MX hot-swap (CPG151101D13) | **Kailh Choc v2** (PG1353), Kailh **CPG135001S30** hot-swap socket |
| per-key LED | combined MX+LED footprint | separate **SK6812MINI-E** (reverse mount through a 3.5 × 3.0 mm cut-out), same pad geometry as the original |
| diode | SOD-123F 1N4148-class (`SOD4002-SH`, LCSC C154996) | unchanged part, separate footprint per key |
| Y key | left half, ROW1 / LEFT_COL6 | **right half, ROW1 / RIGHT_COL0** (that matrix position was free) |
| spacebar | 2.75u cap, switch 0.14 mm off centre, PCB 2.7 mm shorter than the cap, no stabilizer | **exact 2.75u at 5.00–7.75u**, PCB covers the whole cap, **stabilizer cut-outs** |
| keys ≥ 2u | no stabilizers | LShift, Space, Backspace, Enter, MO(2) all get stabilizer cut-outs; their switches are turned 90° so the socket clears the cut-outs |
| key grid | positions off by up to 0.13 mm | exact 19.05 mm grid |
| halves | bottom rows overlapped (left 7.59u, right from 7.64u) | halves meet exactly at 7.75u in the bottom row and 6.5u in the Y row |

Electrical interface to the core board is unchanged: same 16-pin 0.5 mm FPC (AFC01-S16FCA-00) with the same pin-out, same wire pads (RGB data, VCC50, VCC33, GND), same M2 holes.

### Things that moved (case designers take note)

* left FPC: 2.6 mm to the left (clears the spacebar stabilizer); the LAlt switch is turned 180°
* right FPC: 6.9 mm to the right (clears the MO(2) stabilizer)
* right board: wire pads moved 5.3 mm left; mounting hole H1 moved 3.2 mm right (the bottom-left corner now starts at 7.75u)
* left board: switches on the split edge (6, T, G, B) are turned 180° so their socket pad stays on the PCB
* the existing 3D-printed case and plate (`3D_Model/`) are for the MX build and **do not fit**: Choc v2 needs a 1.2–1.5 mm plate with 13.8 mm cut-outs (marked on `Eco2.User`) and a lower case

### Firmware impact

The Y key changed matrix position: left `ROW1, COL6` is now empty and right `ROW1, COL0` is Y. Update the keymap (RMK `keyboard.toml` / ZMK `zx66.keymap`) accordingly. Everything else (pins, rows, columns, LED chain on the RGB pad) is unchanged.

### Open points to check before ordering

* **Stabilizers**: cut-outs follow marbastlib's `STAB_choc_2u` (±12 mm, plate-mount low-profile stabs such as Kailh Choc v2 / Gateron KS-33 stabs). Check against the stabilizers you buy; the plate needs the matching cut-outs (on `Eco2.User`).
* **LED part number**: SK6812MINI-E is given as LCSC C5149201 — verify stock/part at your assembler.
* **Hot-swap socket**: CPG135001S30 has no LCSC number filled in; PCBWay can source by MPN.
* **LED current**: VCC_RGB uses 0.254 mm (10 mil) traces like the original; cap RGB brightness in firmware.
