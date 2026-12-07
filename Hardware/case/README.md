# Case and full assembly (split-xt-tkl)

Per half: a **3D-printed wall** (with the strip cover), a **bottom plate** (FR4 or aluminium), the switch plate from
`../plate/`, spacers and nuts. Built in SolidCraft from the KiCad boards (review 20; lowered to 6.6 mm in review 21).

![Exploded assembly](img/exploded-view.png)

| File | What |
|---|---|
| `split-tkl-assembly.sc` | Full assembly: both PCB STEPs (`../kicad/step/`), the switch plates (`../plate/split-tkl-plate.sc`) and the case (`split-tkl-case.sc`), linked by relative path. Exploded view `Exploded stack`. |
| `split-tkl-assembly.scdwg` | Its drawing: exploded view, assembled top and underside (`img/`) |
| `split-tkl-case.sc` | Case parts, grouped: `Case walls`, `Bottom plates`, `Batteries`, `Spacers low`, `Nuts`, `Spacers` |
| `case-wall-{left,right}.{step,stl}` | Printed walls (review 21) |
| `bottom-plate-{left,right}.step`, `bottom-plates-top.dxf` | Bottom plates (DXF: top view, mm, for laser/CNC or a PCB fab's outline) |
| `gen_case.py` → `case.json`, `case_groups.json`, `case_expect.json` | Generator: reads `board_facts.json`, writes the SolidCraft steps and the expected volume/bbox (78 771.3 mm³, 38 bodies) |
| `assembly.json` | Steps that rebuild the assembly, its exploded view and the interference check |

Rebuild: `python3 gen_case.py`, then run `case.json` (it ends with the grouping steps, which `case_groups.json` repeats on
its own for an already-built case) and `assembly.json` as SolidCraft `batch` steps. The last rebuild (review 21) found
**no interferences** (1262 body pairs: both PCB STEPs with soldered switches and mid-mount USB-C, plates, case, spacers,
nuts, batteries). The MCP session may only touch its own folder, so the steps use a mirror of `Hardware/` there
(`…/hw/kicad`, `…/hw/plate`, `…/hw/case`); copy the results back.

## Stack (Z from the PCB's top face; review 21)

Review 21 lowered the case from 12.0 / 8.6 mm to a flat **6.6 mm** (bottom of the plate to the top of the switch plate):
soldered switches instead of hot-swap sockets, mid-mount USB-C receptacles, and the battery dropped through a pocket in
the PCB onto the bottom plate, so nothing stands above the switch plate.

| Part | Z (mm) | Notes |
|---|---|---|
| Nuts | −6.0 … −4.4 | M2.5 thin nuts (ISO 4035, 5 mm AF) under the plate, at all 6 holes per half |
| Bottom plate | −4.4 … −3.6 | 0.8 mm; 0.2 mm inside the wall |
| Lower spacers | −3.6 … −1.6 | 2.0 mm, Ø4.5, unthreaded M2.5, at all 6 holes |
| PCB | −1.6 … 0 | Below it: Choc pins 1.35 mm + solder, USB-C 1.6 mm, SK6812MINI-E 1.79 mm |
| Upper spacers | 0 … 1.0 | at the key-area holes H2–H5 |
| Switch plate | 1.0 … 2.2 | `../plate/` |
| Strip cover | 1.0 … 2.2 | 1.2 mm, level with the switch plate; cavity 0 … 1.0 over the bar's parts |
| Battery | −3.6 … 0.4 | dummy 80 × 20 × 4 (402080) on the plate, in the PCB pocket; 0.6 mm under the cover |

Overall height without keycaps or feet: **6.6 mm** everywhere (−4.4 … 2.2); the top is one flat face.

## Walls

- **Clearance and thickness:** 0.3 mm clearance and 2.0 mm wall on the outer edges. On the split edge, 0.2 mm and
  0.8 mm, so each wall ends exactly on the half-pitch line and the cased halves butt together with the 19.05 mm
  pitch unbroken.
- **Openings:** both USB-C ports (12.4 × 6.4 mm, wide enough for plug overmolds, centred on the receptacle 1.6 mm
  below the PCB's top face; open at the bottom, 0.6 mm of wall left above), the power switch (4.5 × 2.2 mm, the
  lever sits ~1.4 mm inside the wall face, so use a fingernail or a pin), the two status LEDs (2.2 × 1.4 mm).
- **Battery:** the wall's inner face closes the pocket's open side. The cell sits on the bottom plate with 0.5 mm
  each side in the pocket.
- **Corners:** outer corners r 3 mm.
- **Screw bosses:** Ø6 mm under the cover at the strip holes H1 and H6, with a countersunk M2.5 hole (ISO 10642)
  from the cover's top face.

## Bottom plate: FR4 or aluminium

- **Windows:** the E73 module (and its antenna, ± 2 mm) and the reset button SW102 both reach 2.09 mm below the PCB,
  past the 2.0 mm gap, so the plate has a window under each (0.5 mm margin). The E73 window is open to the top edge;
  a 0.5 mm plastic tongue of the wall fills it, flush with the plate's underside, 0.2 mm clearance on its free sides
  (`ANT_CLR`), so the antenna only has plastic below it. The reset window doubles as the pin hole.
- **FR4 (recommended):** cheaper, and RF-transparent. Order it as a 0.8 mm board with **no copper** on any layer
  (solder mask and silkscreen are fine).
- **Aluminium:** works with the window and tongue. Metal still surrounds the antenna on three sides, so expect less
  range than with FR4; do a range test with the first one.
- **Holes:** 6 × Ø2.7 (M2.5 clearance).

## Screws

Every hole is a through-bolt: screw from the top, nut under the bottom plate.

- **Key-area holes (H2–H5):** low wafer-head **M2.5 × 8** through the switch plate (1.2), the upper spacer (1.0), the
  PCB (1.6), the lower spacer (2.0) and the bottom plate (0.8); the thin nut takes the last 1.4 mm. Check that the
  head clears a pressed keycap (`../plate/README.md`).
- **Strip holes (H1, H6):** countersunk **M2.5 × 8** (ISO 10642) from the cover's top face through the boss, the PCB,
  the lower spacer and the plate, into the same nut.
- **Feet:** the nuts stand 1.6 mm proud of the plate, so use feet at least 2 mm tall. The USB-C plug overmold also
  reaches ~0.45 mm below the case bottom, which needs feet anyway.
- **Review 21:** the hole between the two USB-C ports (review 9) is gone: the mid-mount receptacles' shell legs at
  ± 5.62 mm leave no room for a screw head. 6 holes per half.

## Exploded view

`Exploded stack` moves the groups along Z: nuts −255, bottom plates −170, lower spacers and batteries −85, upper
spacers +85, switch plates +170, walls +255 (PCBs stay put). In the drawing, the switch models (Choc v1 stand-ins) and the small board
parts are hidden. Only the bare boards, E73, USB-C and power switch are kept, because the full boards exceed the
drawing exporter's line limit. The batteries sit in the PCB pockets at the back, in the strip.

## Before ordering

- [ ] Print one wall and check the PCB drops in, the split walls meet flush, and the ports line up.
- [ ] Check the antenna tongue's fit in the E73 window on the printed wall (0.2 mm clearance; adjust `ANT_CLR`).
- [ ] Check the cell drops into the pocket and the leads reach the BAT pads.
- [ ] Feet at least 2 mm tall (the nuts stand 1.6 mm proud).
