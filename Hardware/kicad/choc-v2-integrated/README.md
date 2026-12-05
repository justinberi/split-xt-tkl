# zx66 integrated (66-key split) — KiCad hardware

> The earlier 66-key design, kept for reference. The current design is the [split TKL](../split-tkl/README.md).

A wireless split keyboard: two low-profile Kailh Choc v2 halves, each with its own nRF52840 module, battery and two USB-C ports, along a **core bar** at the top of the half. There is no separate controller board and no ribbon cable. The split edges sit on the half-pitch line, so the two halves also butt together into a one-piece board. Both halves are ordered as one JLC panel.

| folder | content |
|---|---|
| `left/`, `right/` | the two halves: root sheet = `keys.kicad_sch` + `core.kicad_sch`; PCB = keys + bar |
| `core-bar/` | the bar on its own (master copy): `core.kicad_sch` (the sheet), `core-bar.kicad_pcb` (22 × 92 mm, routed) |
| `panel/` | both halves in one outline for JLC (`zx66-panel.kicad_pcb`) + `fab/` Gerbers, BOM, CPL |
| `lib/` | `zx66` (key parts), `zx66core` (bar parts), 3D models, **`zx66.kicad_blocks/core-bar`** (KiCad 10 design block) |
| `../step/` | STEP exports of the halves, the bar and the panel (for case design and test-fit prints) |

Open any `*.kicad_pro` with KiCad 10. Every project carries its own `fp-lib-table` / `sym-lib-table` / 3D models, so nothing has to be installed. The KiCad files are the master copy: changes are made in KiCad (or as scripted ECOs on the committed boards, see Tools).

## Verification (kicad-cli 10.0.8)

| board | DRC errors | unconnected | sch↔pcb parity | ERC errors |
|---|---|---|---|---|
| core-bar, left, right | 0 | 0 | 0 | 0 |
| panel | 0 | 0 | – (no schematic) | – |

0.15 mm clearance, 0.3 mm copper-to-edge. `tools/review_integrated.py`: 0 issues (matrix, LED chain, the bar circuit net by net, the nRF pin map, the 32 kHz crystal traces, part sides, the split-edge seam). `tools/pcbway_check.sh` against [PCBWay's standard capabilities](https://www.pcbway.com/capabilities.html) (trace/space ≥ 0.1 mm, annular ring ≥ 0.15 mm, drill ≥ 0.2 mm, silkscreen ≥ 0.15 mm lines and 0.8 mm text; 0.3 mm copper-to-edge): clean on all four. BOM: see [`BOM_REVIEW.md`](../BOM_REVIEW.md).

## Key area

* **Kailh Choc v2** (PG1353) with Kailh **CPG135001S30** hot-swap sockets on the back; 19.05 mm grid.
* Per-key **SK6812MINI-E** reverse-mount RGB LEDs through 3.4 × 3.0 mm cut-outs (chamfer = GND = the silk-marked corner); 10 µF at the VCC_RGB entry + 1 µF per LED row.
* **1N4148W** diodes (SOD-123, JLC Basic), COL2ROW.
* Stabilizer cut-outs for LShift, Space (2.75u at 5.00–7.75u), Backspace, Enter, MO(2) (marbastlib `STAB_choc_2u`, ±12 mm, plate-mount low-profile stabs, e.g. Kailh Choc v2 / Gateron KS-33). Plate cut-outs (13.8 mm) are drawn on `Eco2.User`.
* M2.5 mounting holes (2.7 mm plated, courtyard for an ISO 7380 button head Ø 4.7 mm).
* Y is on the right half (ROW1 / COL0).

## Core bar

* **22 × 92 mm, every part on the back** (the side the sockets, diodes and LEDs are on: single-sided assembly).
* Left to right: main USB-C (J101) + eFuse U107 / ESD U106 / TVS D105 | link USB-C (J102) + U108 / U105 / D104, link 5 V source U109 + D106 | **E73 module with its antenna on the top edge** (copper keep-out on both layers) | crystal under the module's XL pins, charger U102, LDO U110, LED switch U103, battery pads J103, reset SW102 | on the top edge at the bar's right end: power switch SW101 (lever over the edge) and the two side-view status LEDs.
* **USB-C input protection:** each port goes TVS (SMF5.0A) → **TPS25200 eFuse** (U107 main, U108 link; input rated 20 V, output clamped at 5.25–5.55 V, off above 7.6 V, current limit 1.2 A / 0.97 A set by R117 82 kΩ / R118 100 kΩ, soft start) → Schottky (D103 / D102) → the VBUS rail (diode-OR). Nothing rated below 20 V sits on the connector side. The nRF VBUS (USB-detect) pin only sees the main port. USBLC6-2SC6 ESD clamps (U106, U105) on both data pairs; 5.1 kΩ CC pull-downs on both ports.
* **Link port (J102):** UART over the D+/D− pins (4.7 kΩ series resistors R113/R114 into P0.22 / P1.00), both plug orientations tied. A half with main USB feeds the link cable through **U109 TPS2051B** + D106; the other half takes it through its own U108 eFuse and D102, so one cable charges both. Any C-to-C cable with USB 2.0 data wires works (not charge-only cables).
* **Battery and power path:** J103 (BAT− / BAT+ plated solder pads, 3 mm apart, marked − / + on both sides; BAT+ is the square pad) → SW101 → VBAT. **SW101 C&K PCM12SMTR**, right-angle SMD slide switch rated 300 mA at 6 V: it carries the whole battery current, key LEDs included. **U102 TP4054** charges from VBUS at ~200 mA (R104 5.1 kΩ) to 4.2 V; LED103 lights while charging. With USB present D101 feeds the regulator and **Q102 AO3401A** is off; without USB R103 pulls its gate low and the battery feeds the regulator. **U110 XC6220** 3.3 V LDO with 10 µF in and out (C103, C104). The battery only charges with SW101 on.
* **Switched LED rail VCC_RGB:** **U103 TPS2051B** (current limit 0.7–1.3 A, 500 mA continuous, soft start, input 2.7–5.5 V) from **LDO_IN**, i.e. from USB through D101 or from the battery through Q102: **the key LEDs also run on battery.** EN = P0.03 with R109 100 kΩ pull-down: the LEDs are off until firmware turns them on. On battery VCC_RGB is the battery voltage (Q102 and U103 drop only a few tens of mV). The SK6812MINI-E is specified from 3.7 V, so **firmware turns RGB off below ~3.7 V** (see Firmware). There is no 3.3 V reverse-mount addressable LED, and no single Li cell stays above 3.7 V, so a boost converter would be the only way around this; it was left out to keep the bar simple.
* **First LED (LED102, WS2812B-B-V6, 5050, shining into the case):** its data input switches at 0.55 × VDD (~2.6 V with VCC_RGB on USB, 2.0–2.3 V on battery), which the nRF's 3.3 V output meets with margin (VOH ≥ 2.9 V). It re-drives the data at VCC_RGB level through R116 330 Ω to the key LEDs (the SK6812MINI-E needs 0.7 × VDD, too much for a 3.3 V GPIO). `review_integrated.py` rejects any other part here.
* **Status LEDs:** LED101 (status, P1.11, R110) and LED103 (charging, R105): **Lite-On LTST-S270KRKT** red side-view LEDs on the back at the top edge beside SW101, the lens 0.4 mm inside the board edge, so they shine out of the edge. The case needs a small window or light pipe there.
* **32.768 kHz crystal** Y101 with 20 pF load caps C106/C107, traces 1.1–1.2 mm on the back, no vias, no power or USB copper over it.
* **Battery divider** R106 300 kΩ + R107 510 kΩ / R108 2 MΩ (ratio 0.712) into P0.28.
* **SWD:** four test pads on the **top** side above the module (TP101 3.3 V, TP102 SWDIO, TP103 SWCLK, TP104 GND, 2.8 mm pitch, labelled VDD / SWDIO / SWCLK / GND), reachable before the plate goes on.
* 16 unique JLC Extended parts for a half (unchanged by review 12: the LTST-S270KRKT is new, the PCM12 replaces the SS12D07, the 1.25 mm battery plug is gone).
* **Interface** (the bar's contract with a key layout): one via per net 0.8 mm above the bar's bottom edge, y = 21.2 mm from the bar's top edge, x from its left edge:

  | x (mm) | 32.0 | 33.0 | 34.0 | 35.0 | 36.0 | 39.0 | 40.0 | 41.0 | 42.0 | 53.5 | 54.5 | 55.5 | 56.5 | 57.5 | 58.5 | 59.6 | 60.7 | 61.9 |
  |---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
  | net | ROW0 | ROW1 | ROW2 | ROW3 | COL1 | P0.04 | COL7 | P0.08 | COL6 | COL5 | COL4 | COL3 | ROW4 | COL0 | COL2 | VCC33 | RGB_OUT | VCC_RGB (0.8 mm via) |

  GND: the key board's pours. P0.04 / P0.08 are spare GPIOs (encoder, OLED …) and VCC33 the 3.3 V rail; unused on the zx66 halves.
* **Reusing the bar in another layout:**
  * **script:** `python3.11 tools/place_bar.py core-bar/core-bar.kicad_pcb YOUR.kicad_pcb X Y` copies footprints (with their schematic links), tracks, vias, the antenna keep-out and silkscreen as one locked group `core-bar`, with the bar's top-left corner at (X, Y); the top edge of the bar must be the board edge. Add `core.kicad_sch` as a sheet named `core` (sheet pins = the interface nets, `tools/rootsheet.py` writes such a root sheet) and route the key matrix to the interface vias.
  * **KiCad GUI:** the design block `lib/zx66.kicad_blocks/core-bar` holds the sheet and the routed layout (no outline, no pours). Add `lib/zx66.kicad_blocks` under *Preferences → Manage Design Block Libraries*. Made by `tools/make_block.py`; not yet tried in the GUI.

## Halves

* **Size:** left 152.6 × 123.3 mm, right 166.9 × 123.3 mm.
* **Split edge on the half-pitch line:** every step of the split edge is exactly 9.525 mm from the neighbouring key centres. Butted together, the halves form a one-piece board with an unbroken 19.05 mm grid (checked row by row by `review_integrated.py`, 0.000 mm). The steps also lock the halves against sliding.
* **Bar position** (x of the part centres from the left edge of the half's bounding box):

  | half | bar | main USB-C J101 | link USB-C J102 | E73 U101 | LED103 / LED101 | power switch SW101 | battery pads J103 |
  |---|---|---|---|---|---|---|---|
  | left | 40–132 mm | 48.1 | 64.1 | 81.6 | 115.3 / 119.1 | 126.4 | 128.6 (y 12.6) |
  | right | 32–124 mm | 25.2 | 41.2 | 58.7 | 92.4 / 96.2 | 103.5 | 105.7 (y 12.6) |

  Both USB-C receptacles stand 1.1 mm proud of the top edge, the SW101 lever ~0.95 mm. The antenna is 50 mm (left) / 43 mm (right) from the split edge.
* **Battery:** solder pads J103 on the bar; slide switch SW101 on the top edge, reset SW102 on the bar's back side.

## Panel (`panel/`)

* Left half + right half turned 180°, straight bottom edges facing each other across a 2 mm slot, **three 5 mm breakaway tabs** with 0.5 mm mouse bites set 0.15 mm into each board edge (snapped, the edge is flush or slightly recessed; file the bumps flush). 171.8 × 248.6 mm, 2 layers, 1.6 mm.
* Right-half references have the suffix `_R`. `fab/zx66-panel-gerbers.zip`, `fab/zx66-panel-bom.csv`, `fab/zx66-panel-cpl.csv` (JLC format; **all placements on the bottom**; the battery pads J103 are not placed). Regenerate with `tools/jlc_fab.py`.
* **Why a panel:** each JLC assembly order pays the Extended-part fees ($3 per unique part) and setup once. Ordering the halves as two designs would pay them twice. JLC may still add a small "different designs" PCB fee for a panel of two outlines; it's less than the second set of fees.
* **Order:** 5 panels, assembly of **2 panels** (JLC's minimum: two keyboards' worth of electronics).
* **Estimated cost (JLC, without shipping, sockets, batteries, switches, keycaps, case):** parts for 2 panels ~$65, Extended-part fees 16 × $3 = $48, setup + stencil ~$10–20, joints ~$4, 5 bare panels ~$30–50 → **~$160–190 for two keyboards**.

## Rejoining the halves (magnetic, case)

* The PCB edges of the two halves touch along the whole stepped split line. Keep everything on the split side inside the PCB outline: the case under the PCB, the plate ending flush with the edge (2.6 mm of plate beside the 13.8 mm switch openings).
* Electrically nothing is needed: each half keeps its battery and the halves talk over BLE (or the link cable).
* **No case wall at the split:** the hot-swap sockets come within 0.33 mm of the split edges, so the case can't wrap around the PCB there. The tray under the board ends flush with the split edge; support the PCB on ribs or posts between the sockets.
* **Room under the PCB** (back side, measured from the 3D export): hot-swap sockets 1.8 mm, USB-C receptacles 3.3 mm (bar only), E73 module 2.0 mm, LED102 1.6 mm, everything else ≤ 1.5 mm. With 0.5 mm clearance and a 1.5 mm printed floor that is ~3.8 mm from the PCB's underside to the case bottom under the keys and ~5.3 mm under the bar, plus the battery's thickness wherever the battery sits.
* **Outer walls** (top, outer side, bottom): any thickness; leave ~0.5 mm around the PCB. Openings in the top wall: both USB-C ports, a slot for the SW101 lever (it protrudes ~0.95 mm; size the slot for the lever travel in the PCM12 datasheet), and windows / light pipes for LED101 / LED103.
* **Magnets:** in the floor of the tray along the split edge, below socket level, or in the free strip beside the bar (about 15 mm without parts on the left half's thumb side). Keep them and any metal away from the antenna corner.

## 3D models / test-fit prints

`lib/3d` holds the non-KiCad models; the rest come from KiCad's own library (`${KICAD10_3DMODEL_DIR}`). Exports (after the final DRC): `../step/zx66-integrated-left.step`, `../step/zx66-integrated-right.step`, `../step/zx66-integrated-core-bar.step`, `../step/zx66-integrated-panel.step`. Re-export with *File → Export → STEP* (or `kicad-cli pcb export step --subst-models`).

* Kailh CPG135001S30 socket: marbastlib (CERN-OHL-P).
* **Switch body: Kailh Choc *V1* model (kiswitch, CC-BY-SA)**: no open Choc v2 model was available. Same 15 mm housing footprint, but the v2 stem and height differ: replace it with Kailh's Choc v2 STEP before final case work.
* E73 module: a dimensioned STEP block (13 × 18 × 2 mm, made by `tools/step_box.py`). USB-C, the reset button and the slide switch (KiCad's PCM12) use the closest KiCad library parts; the side-view LEDs a box model (`tools/step_box.py`).

## Firmware

Pin map (same on both halves; E73 pin → nRF52840 GPIO):

| signal | GPIO | | signal | GPIO |
|---|---|---|---|---|
| COL0 | P1.13 | | ROW0 | **P0.10** (NFC2) |
| COL1 | P1.02 | | ROW1 | P1.06 |
| COL2 | P1.10 | | ROW2 | **P0.09** (NFC1) |
| COL3 | P0.29 | | ROW3 | P1.04 |
| COL4 | P0.31 | | ROW4 | P0.02 |
| COL5 | P0.30 | | RGB data (LED102 DIN) | P0.20 |
| COL6 | P0.05 | | link UART | P0.22 / P1.00 |
| COL7 (right half only) | P1.09 | | battery sense | P0.28 / AIN4 |
| status LED (LED101, active high) | P1.11 | | **RGB power enable** (U103 EN, active high) | P0.03 |
| reset button | P0.18 (nRESET) | | USB detect | VBUS pin |
| spare (interface vias) | P0.04, P0.08 | | | |

* Diode direction **COL2ROW**. The left half uses COL0–COL6; COL7 is not connected there (leave it out of the left matrix).
* **P0.09/P0.10 are NFC pins**: enable them as GPIO (ZMK: `&uicr { nfct-pins-as-gpios; };`, older `CONFIG_NFCT_PINS_AS_GPIOS=y`) or ROW0/ROW2 will not work.
* Battery divider 2 MΩ / (2 MΩ + 810 kΩ): ZMK `voltage-divider` with `output-ohms = <2000000>; full-ohms = <2810000>;`. Use a long SAADC acquisition time (≥ 40 µs, the source impedance is ~580 kΩ).
* 32.768 kHz crystal with load caps: LFXO can be used (ZMK default `CONFIG_CLOCK_CONTROL_NRF_K32SRC_XTAL`).
* Reset on P0.18 needs `PSELRESET` set in UICR (the Adafruit nRF52 bootloader and ZMK board files do this).
* **Flashing:** the bootloader goes in once over the SWD pads (pogo pins); after that, updates go over the main USB-C port.
* **Link port:** wired split over UART on P0.22/P1.00 (central TX=P0.22 RX=P1.00, peripheral swapped). **Use 115200 baud** (4.7 kΩ series resistors on each side + clamp capacitance give ~1 µs edges). **RX with a pull-down (not a pull-up)**: a powered peer's idle-high TX pulls it up, no peer reads low; a pull-up would hide the peer and push ~0.15 mA into an unpowered half.
* **Link power:** whichever half has main USB powers the other over the link cable; no firmware involved. The receiving half's 5 V rail sits at ~4.15–4.2 V (two Schottky drops + the switches), so its battery charges to ~4.1 V (~90 %) over the link; plug it in directly for a full charge.
* **RGB:** chain = LED102 (pixel 0) + 30 (left) / 36 (right) key LEDs: 31 / 37 pixels per half. The right chain starts at LED7 (LED7 → LED1 → LED8 … LED36), so per-key indices do not follow the reference order. **RGB power: the LEDs are off until P0.03 goes high.** ZMK: `ext-power { compatible = "zmk,ext-power-generic"; control-gpios = <&gpio0 3 GPIO_ACTIVE_HIGH>; init-delay-ms = <10>; };`. Keep the RGB data line low while the rail is off, so P0.20 does not feed LED102 through its data input.
* **RGB on battery:** turn RGB off when the battery falls below ~3.7 V (the SK6812MINI-E minimum; LED102 also loses margin) and keep the ~250 mA cap below, which also keeps SW101 inside its 300 mA rating. At 250 mA a 1000 mAh cell gives roughly 3–4 h of RGB; without RGB the halves run for weeks.
* **LED power budget:** at full white 36 LEDs draw ~1.3 A. **Cap the total RGB current at ~250 mA in firmware** (brightness ≈ 20 %): with ~200 mA charging that keeps a half inside a USB 2.0 port's 500 mA. With link power one port feeds both halves (~2 × 450 mA while both charge with RGB on): use a USB 3 (900 mA) or USB-C (1.5 A) port, or turn RGB down while both halves charge from a USB 2.0 port. U103 limits the rail to 0.7–1.3 A as a backstop only.
* **Keep the nRF52840 REG1 DC/DC disabled** unless you have confirmed that your E73 module has the DC/DC inductor fitted (Ebyte's documents do not say so). ZMK: do not set `CONFIG_BOARD_ENABLE_DCDC`; `&reg1 { regulator-initial-mode = <NRF5X_REG_MODE_LDO>; };`.

## Before ordering

* **Hot-swap socket Kailh CPG135001S30 (LCSC C5333465): out of stock at JLCPCB and LCSC** at the time of the review. Consign sockets, ask the assembler to source them, or assemble without them and hand-solder (large SMD pads). Switches can't be soldered straight to the PCB: their pins go through unplated holes beside the socket pads.
* **Assembly preview:** JLC rotates each part to its own library footprint for that part number, so check pin 1 / polarity of: U107, U108 (TPS25200, pin 1 and thermal pad); U103, U109 (TPS2051B on an SOT-25 footprint); U105, U106 (USBLC6-2SC6); D104, D105 (SMF5.0A TVS, reversed it shorts 5 V); D101–D103, D106 (1N5819W); LED101, LED103 (LTST-S270KRKT: lens towards the board edge, anode = pad 1); SW101 (PCM12: lever over the edge); LED102 (WS2812B-B-V6, pin 1); every key LED (chamfer on the marked GND corner); the 1N4148W key diodes (cathode to the row); Y101 and U101.
* **Ordering:** 2 layers, 1.6 mm, assembly on the **bottom** side only. No through-hole parts; only the battery leads are hand-soldered.
* **Battery:** a protected 1S LiPo, leads soldered to J103: red to **+** (square pad), black to **−**. Any protected cell of **≥ 200 mAh** works with R104 unchanged (~200 mA charge current). For RGB on battery use **~1000 mAh or more** (e.g. a 503450 or 603450 pouch cell; it charges in ~5–6 h at 200 mA). A faster charge (R104 3.3 kΩ ≈ 300 mA) only fits a USB 2.0 port's 500 mA if the RGB cap comes down to ~150 mA.
* **Case:** keep metal, the battery and screws away from the E73 antenna (the board edge at the module, marked by the keep-out). A full metal case blocks Bluetooth; leave a plastic section over the antenna end.
* The halves were routed by a script (A* grid router); they are DRC-clean but not "pretty". Tidy in KiCad if you like.

## Tools

Scripts in `tools/` (KiCad's bundled Python for those that import `pcbnew`, plain Python 3 for the rest):

* checks: `review_integrated.py` (electrical / layout review, with the frozen pin map and matrix in `reference_map.json`), `pcbway_check.sh`, `bom_review.py` (live JLC lookups via `jlc.py` / `lcsc.py`), `pcbnew_free_geom.py` (seam check), `drcsum.py`;
* routing and clean-up for ECOs on the committed boards: `incroute.py` (on `gridroute.py`), `add_nogo.py`, `connect_unconnected.py`, `ratsnest_plan.py`, `islands_plan.py`, `stitch.py`, `gnd_islands.py`, `gnd_orphans.py`, `gnd_rescue.py`, `drop_bad_vias.py`, `drop_island_vias.py`, `dedupe_vias.py`, `nudge_vias.py`, `bridge_gaps.py`, `snap_ends.py`, `drop_dangling.py`, `kicad_dangling.py`, `cleanup.py`, `drc_via_join.py`, `silk_fix.py`;
* reuse and production: `place_bar.py`, `make_block.py`, `rootsheet.py`, `renamenets.py`, `panelize.py`, `jlc_fab.py`, `step_box.py`;
* helpers: `netcmp.py` (netlist reader / compare), `schgeo.py` (schematic geometry).

The boards were first generated from the upstream EasyEDA project by converter and generator scripts; those were removed with the upstream sources once the KiCad boards became the master copy (see the git history before the `review-12` branch).
