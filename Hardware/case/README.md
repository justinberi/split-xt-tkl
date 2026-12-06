# Case and full assembly (split-xt-tkl)

Per half: a **3D-printed wall** (with the battery-strip cover), a **bottom plate** (FR4 or aluminium), the
switch plate from `../plate/`, standoffs and spacers. Built in SolidCraft from the KiCad boards (review 20).

![Exploded assembly](img/exploded-view.png)

| File | What |
|---|---|
| `split-tkl-assembly.sc` | Full assembly: both PCB STEPs (`../kicad/step/`), the switch plates (`../plate/split-tkl-plate.sc`) and the case (`split-tkl-case.sc`), linked by relative path. Exploded view `Exploded stack`. |
| `split-tkl-assembly.scdwg` | Its drawing: exploded view, assembled top and underside (`img/`) |
| `split-tkl-case.sc` | Case parts, grouped: `Case walls`, `Bottom plates`, `Batteries (dummy)`, `Standoffs`, `Spacers` |
| `case-wall-{left,right}.{step,stl}` | Printed walls |
| `bottom-plate-{left,right}.step`, `bottom-plates-top.dxf` | Bottom plates (DXF: top view, mm, for laser/CNC or a PCB fab's outline) |
| `gen_case.py` → `case.json`, `case_groups.json`, `case_expect.json` | Generator: reads `board_facts.json`, writes the SolidCraft steps and the expected volume/bbox (108 578.9 mm³, 28 bodies) |
| `assembly.json` | Steps that rebuild the assembly, its exploded view and the interference check |

Rebuild: `python3 gen_case.py`, then run `case.json`, `case_groups.json` and `assembly.json` as SolidCraft `batch`
steps. The MCP session may only touch its own folder, so the steps use a mirror of `Hardware/` there
(`…/hw/kicad`, `…/hw/plate`, `…/hw/case`); copy the results back.

## Stack (Z from the PCB's top face)

| Part | Z (mm) | Notes |
|---|---|---|
| Bottom plate | −6.4 … −5.2 | 1.2 mm; 0.2 mm inside the wall |
| Standoffs | −5.2 … −1.6 | 3.6 mm, Ø4.5, M2.5 F-F, at all 7 holes per half. Sockets reach 3.09 mm and USB-C 3.26 mm below the PCB. |
| PCB | −1.6 … 0 | |
| Spacers | 0 … 1.0 | at the key-area holes H2–H5 |
| Switch plate | 1.0 … 2.2 | `../plate/` |
| Wall top (key area) | 2.2 | flush with the switch plate |
| Battery | 0 … 4.0 | dummy 80 × 20 × 4 (402080); the zone takes ≤ 89 × 20.5 × 4 |
| Strip cover | 4.4 … 5.6 | 0.4 mm over the cell; front lip 0.8 mm down to the PCB just behind the switch plate edge |

Overall height without keycaps: 12.0 mm (−6.4 … 5.6) at the strip, 8.6 mm in the key area.

## Walls

- **Clearance and thickness:** 0.3 mm clearance and 2.0 mm wall on the outer edges. On the split edge, 0.2 mm and
  0.8 mm, so each wall ends exactly on the half-pitch line and the cased halves butt together with the 19.05 mm
  pitch unbroken.
- **Openings:** both USB-C ports (12.4 × 6.8 mm, wide enough for plug overmolds), the power switch (4.5 × 2.2 mm,
  the lever sits ~1.4 mm inside the wall face, so use a fingernail or a pin), the two status LEDs (2.2 × 1.4 mm).
- **Antenna covers:** a 1.2 mm plastic tongue of each wall fills the bottom plate's antenna notch, flush with the
  plate's underside, with 0.2 mm clearance on its three free sides (`ANT_CLR`). The plate slides up around it on
  assembly. Printed bottom-down, it lies on the bed and needs no supports. It sits 1.6 mm below the E73 module.
- **Corners:** outer corners r 3 mm.
- **Screw bosses:** Ø6 mm at the strip holes H1, H6 and H7, with a countersunk M2.5 hole (ISO 10642) from the top
  of the cover.
- **Interference:** `inspect.interference` over the whole assembly (1 662 bodies, part-to-part) finds none.

## Bottom plate: FR4 or aluminium

- **Antenna notch, any material:** the plate has a 19 × 8 mm notch in its top edge under each E73 antenna (the
  module is on the board's underside, at the top edge). The wall's plastic tongue fills it, so the antenna only has
  plastic below it whichever plate material is used.
- **FR4 (recommended):** cheaper, and RF-transparent. Order it as a 1.2 mm board with **no copper** on any layer
  (solder mask and silkscreen are fine).
- **Aluminium:** works with the notch and cover. Metal still surrounds the antenna on three sides, so expect less
  range than with FR4; do a range test with the first one.
- **Holes:** 7 × Ø2.7 (M2.5 clearance), plus a Ø2.5 hole under the reset button for a pin.

## Screws and the open item

- **Key-area holes (H2–H5):** from the top, a low wafer-head M2.5 × 5 through the switch plate, the 1.0 mm spacer
  and the PCB engages 1.2 mm in the standoff. From the bottom, M2.5 × 3 engages 1.8 mm. Together that fills 3.0 of
  the 3.6 mm of standoff thread. Check that the screw head clears a pressed keycap (`../plate/README.md`).
- **Strip holes (H1, H6, H7):** **open item.** From the top, a countersunk M2.5 × 10 through the cover/boss (5.6 mm)
  and the PCB reaches z −4.4. It engages 2.8 mm and leaves only 0.8 mm of standoff thread for a bottom screw, which
  is too little. Options to choose at the test fit:
  1. Leave the bottom plate unscrewed at those three holes; the four key-area screws hold it.
  2. Put heat-set inserts (M2.5, about 4 mm long) in the printed bosses and screw everything from below. This needs
     the boss holes changed from countersunk to insert holes.
  3. Through-bolt with a nut under the bottom plate. A nut needs feet at least 2 mm tall.
- **Standoff height:** fixed at 3.6 mm by the socket and USB-C height, so the problem can't be fixed by making the
  standoffs longer.

## Exploded view

`Exploded stack` moves the groups along Z: bottom plates −170, standoffs −85, spacers and batteries +85, switch
plates +170, walls +255 (PCBs stay put). In the drawing, the switch models (Choc v1 stand-ins) and the small board
parts are hidden. Only the bare boards, E73, USB-C and power switch are kept, because the full boards exceed the
drawing exporter's line limit. The batteries appear at the plate's front edge only because they're 85 mm lower in
the view: they sit on the PCB at the back, in the strip.

## Before ordering

- [ ] Print one wall and check the PCB drops in, the split walls meet flush, and the ports line up.
- [ ] Decide the strip-hole screwing (above).
- [ ] Check the antenna cover's fit in the notch on the printed wall (0.2 mm clearance; adjust `ANT_CLR`).
- [ ] Feet: the bottom screw heads stand proud of the plate; use feet taller than the heads.
