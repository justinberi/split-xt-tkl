# Case and full assembly (split-xt-tkl)

Review 22 (the user's design): the case is a **7-layer FR4 "layer cake"** (6 before review 22 round 3), bolted through from the top into SMT nuts
soldered on the bottom plate. There are **no printed parts**. The layers close the sides themselves and enclose
everything, battery included; the only side openings are the USB-C ports, the power-switch lever and the two status
LEDs. The top and bottom are flat: no nuts, feet or screw heads stick out. The FR4 layers are ordinary bare PCBs
(no copper except the nut pads), so JLC makes them from Gerbers. SolidCraft holds the hardware and the assembly.

![The left half's layers, top to bottom](img/layers-left.png)

## Stack (Z from the PCB's top face)

| Layer | Z (mm) | Thickness | Design |
|---|---|---|---|
| Top plate | 1.0 … 2.2 | 1.2 | `top-plate`: switch plate, also covers the battery strip; countersunk screw holes |
| Spacer | 0 … 1.0 | 1.0 | `spacer` |
| PCB | −1.6 … 0 | 1.6 | the keyboard halves |
| Spacer | −2.8 … −1.6 | **1.2** | `spacer` (the same Gerbers, ordered at 1.2 mm) |
| Spacer | −4.0 … −2.8 | **1.2** | `spacer` (ordered at 1.2 mm) |
| Spacer | −5.0 … −4.0 | 1.0 | `spacer` |
| Bottom plate | −6.0 … −5.0 | 1.0 | `bottom-plate`: solid; the SMT nuts are soldered on its top face |

**Overall: 8.2 mm** (−6.0 … 2.2), flat top and flat bottom. Review 22 round 3: was 7.0 mm with one 1.2 mm spacer
under the PCB, but the E73 is 3.0 mm tall (below), so the user chose a third lower spacer and a closed bottom.

**Sides:** flush on every edge (review 22, the user's request):
- Every layer, the PCB included, has the same outline: 1.3 mm beyond the review-21 key outline on the outer edges,
  r 2 outer corners, and on the half-pitch line on the split edge, so cased halves butt together with the 19.05 mm
  pitch unbroken.
- The split edge's step corners are filleted (review 22 pass B): inside corners r 0.5, outside corners r 1.2. A router
  can't cut a sharp inside corner (JLC leaves r 0.5 to 1.0), and with sharp outside corners opposite them the halves
  would have stood 0.5 to 1.0 mm apart. With the fillets they still butt at either cutter radius.
- The spacers keep a rim of at least 0.8 mm all round; the PCB closes the battery pocket on all sides.
- The switches sit in the top plate as usual; only their housings and keycaps stand above it.

**Openings:**
- **USB-C:** a 12.8 mm notch through every layer, the PCB included, wide enough for a 12.4 mm plug overmold. The overmold reaches
  z +1.6, so the top plate is notched too. Between a half's two receptacles the spacers have no web, so the two
  ports share one opening at spacer level.
- **Power switch:** a 4.9 mm notch in the spacers. The lever ends 0.1 mm inside the outer face; use a fingernail or
  a pin.
- **Status LEDs:** 2.6 mm notches in the spacers.
- **Reset pin hole:** Ø1.5 mm in the bottom plate, under the reset button.

**Spacer clearances:**
- Switch housings: 14.6 mm squares.
- Stabilisers: +1.0 mm round both housings, the wire and the footprint's own PCB cut-outs north of the housings, where
  the wire swings through the board (review 22 pass A: the spacers covered those cut-outs before).
- Every bottom-side part's courtyard, pads and body (its B.Fab outline): +0.3 mm. The bodies were added in review 22
  pass A: the E73 has no courtyard and its pads stop 3.5 mm short of the antenna end, so the spacers lay over
  the module's last 3.2 mm; a few SOT-23, LED and diode corners were nicked by up to 0.2 mm too.
- The battery pocket and the screw holes (Ø6).

Each half is one piece. The rim is at least 0.8 mm; two webs per half are also 0.8 mm (about 6 mm long at the split
step near (206–212, 61), about 2 mm long near (123, 19); the right half mirrors them). JLC routes them, but handle
the spacers flat.

**Under the PCB: 3.4 mm.**

| Part | Height below the PCB (mm) |
|---|---|
| Choc v2 pins | 1.4 ± 0.2 + solder |
| Choc v2 centre posts | 1.70 |
| USB-C | 1.60 |
| SK6812MINI-E | 1.79 |
| Reset button (TS-1088, 2.0 mm) | 2.09 |
| **E73** | **3.0 ± 0.1** (Ebyte's drawing) + the solder joint: ~3.1, 0.3 mm clear |

The E73's height: Ebyte's specification (chapter 3, side view) gives 3.00 ± 0.1 mm, shield and ceramic antenna
included. The KiCad 3D model was a 2 mm box until review 22 round 3 (now scaled to 3.0 mm), and the 7.0 mm stack
was sized from it: with 2.2 mm under the PCB the module would have hit the bottom plate by ~0.9 mm.

Worst case (JLC ±10 %: 1.08 + 1.08 + 0.90 = 3.06 mm against 3.1 + solder) the module could just touch, so
**measure the delivered spacers**: the three lower ones together ≥ 3.25 mm. If they're thinner, order the bottom
1.0 mm spacer at 1.2 mm too (8.4 mm overall).

**Antenna:** the bottom plate is solid FR4 under the E73's antenna (FR4 is RF-transparent). Keep it FR4: an
aluminium bottom plate would sit right under the antenna. The nearest nut pad is 38 mm from the module.

**Battery:** 6.0 mm from the bottom plate to the top plate's underside (−5.0 … 1.0), through all four spacers and
the PCB pocket. A 4.0 mm cell (402080) leaves 2.0 mm; a 5 mm cell would fit too (check its width and length).

**Battery leads (review 22 pass 4):** a 2 mm channel in the spacers runs from the pocket's end, past the H6 nut hole, to
J103's window (left 11 mm, right 26 mm long). The leads lie in it and solder to J103's **back** pads from below,
before the bottom plate goes on. Insulate the cell and the leads with Kapton.

**Solder window at J103 (the user's request):** every spacer clears J103's two pads by 1.5 mm all round (`SOLDER_CLR`
in `plates.py`; before, only the 0.3 mm part margin, ~0.55 mm from the pads). That leaves room for each joint's bulge
and for the BAT+ wire to pass the BAT− joint; the window runs into the channel. The spacers above the PCB have it too,
for the top-side fillet of the plated pads. Keep each joint under 3 mm high: 3.4 mm of spacer sits between the PCB and
the bottom plate.

## Fixings (6 per half)

- **Screw:** M2.5 × 6 countersunk hex socket, 90°, head Ø5.0 (DIN 7991 style; ISO 10642 formally starts at M3),
  driven from the top plate's face. The top plate's Ø3.1 holes are countersunk Ø5.0 × 90° (0.95 mm deep), so the
  head sits flush. Cross-recess heads (ISO 7046 / 14581, Ø5.5 nominal) stand ~0.25 mm proud. The tip ends at z −3.8, 1.2 mm above the bottom plate; don't go longer than M2.5 × 7.
- **Washers:** 2 × DIN 433 M2.5 (0.5 mm, Ø5) in the upper spacer's Ø6 hole, between the top plate and the PCB.
- **Nut:** Sinhoo **SMTSO2530CTJ** (LCSC C2915631; review 22 round 3, was the 2.0 mm SMTSO2520CTJ), M2.5 thread
  through, Ø5.56 × 3.0 mm with a Ø4.09 × 1.53 mm pilot (LCSC: "M2.5 × φ5.56 × 3 + 1.53"; check stock and the drawing).
  It is soldered flat end down on the bottom plate's 5.8 mm pad:
  - the body sits in the three lower spacers' Ø6 holes, 0.4 mm short of the PCB;
  - the pilot locates in the PCB's 4.2 mm hole, 1.13 mm deep (top at z −0.47);
  - the screw tip ends at z −3.8, about 3.3 mm of thread engaged.
- **Load path:** tightening pulls the bottom plate up through the solder joints and clamps the whole stack: top
  plate, washers and upper spacer, PCB, the lower spacers, bottom plate. A 1.0 mm bottom plate keeps the joints from
  peeling under flex. Snug the screws; don't crank them.

## Assembly order

0. Flash the bootloader through each half's SWD pads (TP101–TP104, top face) and test the half over USB-C, before any
   plate goes on. From step 2 the pads are covered for good (the user's decision: they are only a fallback; updates go
   over USB-C).
1. Solder the 12 nuts on the bottom plate (below), then dry-fit: lay the 1.0 mm and the two 1.2 mm spacers on it and
   set the bare PCB on top. All six pilots must drop into the PCB's holes. Fix any nut that doesn't now, while the
   switches are still out.
2. Fit the stabilisers in the top plate. Stack top plate, upper spacer, 2 washers per hole and the PCB; hold the
   stack with temporary M2.5 × 8 screws and hex nuts (or tape).
3. Clip the 90 switches through the top plate into the PCB and solder them from below. From here the switches hold
   the top plate, spacer and PCB together.
4. Turn it over. Lay the two 1.2 mm spacers and the 1.0 mm spacer on, drop the cell into the pocket, run its leads along
   the channel and solder them to J103's back pads.
5. Take all the temporary screws out, lay the bottom plate on (nuts up into their holes) and fit the six M2.5 × 6
   countersunk screws from the top into the nuts. Snug them in a cross pattern.

**Soldering the nuts:** by hand, with paste or a ring of solder on each pad and a hot plate or hot air. The pilots
(Ø4.09) have very little play in the PCB's Ø4.2 holes (plated: finished 4.12 to 4.33), while a nut floats ±0.12 mm on its
pad; the user kept the 4.2 mm holes (review 22), so centring is the job of a jig and the step-1 dry fit:
- Mark the 1.2 mm spacers (a pen dot on one face) when the boards arrive; they go directly under the PCB.
- Use paste, not a ring of wire solder, and don't press the nut down: molten paste pulls the Ø5.56 nut to the centre
  of its Ø5.8 round pad. Place each nut square under a loupe.
- None of the ordered layers can serve as a jig: everything that would sit at the PCB's height either lands on the
  pilots (the top plate's holes are Ø3.1) or is the populated PCB, which can't go on a hot plate. So the gauge is the
  step-1 dry fit into the real PCB. A nut that misses: reheat it and nudge it while the solder is liquid.
- If that proves fiddly: a 1.6 mm FR4 "nut jig" board with only the six Ø4.2 holes (the PCB's outline, no parts) laid
  on the three lower spacers locates every pilot during reflow. It isn't in the order yet.

## Ordering the FR4 layers

Gerbers: `../kicad/split-tkl/case-plates/<layer>/fab/<layer>-panel-gerbers.zip`. Each is one design holding both
halves: the right half is turned 180° under the left, with a 2 mm routed slot and 6 tabs with mouse bites.

| Design | Thickness | Per keyboard | Notes |
|---|---|---|---|
| top-plate | 1.2 mm | 1 | **Countersink option:** 12 holes, Ø3.1 → Ø5.0, 90°, NPTH, from the top (F); upload `top-plate-countersink-drawing.pdf`. Remark: no copper, intentional (mechanical part). Black mask both sides looks best. |
| spacer | 1.0 mm | 2 | Remark: no copper, intentional (mechanical part). |
| spacer | 1.2 mm | 1 | the same zip, ordered at 1.2 mm |
| bottom-plate | 1.0 mm | 1 | copper only on the 12 nut pads (top face); ENIG gives flatter pads than HASL; FR4, not aluminium (antenna) |

**Top plate countersinks:** KiCad 10.0.8 keeps the countersinks on the pads but doesn't write them to the drill file.
JLC's countersink option asks for the sizes above and a picture of the holes: `fab/top-plate-countersink-drawing.pdf`
(kept out of the zip, and the zips carry no drill maps, so JLC can't misread extra layers). JLC needs > 0.2 mm of
board under a countersink; Ø3.1 leaves 0.25 mm. Otherwise countersink the holes by hand with a 90° bit. Either way
the countersink cuts through the mask and shows a ring of bare FR4, and the plate edges show FR4 too.

**Mouse-bite stubs** sit on every layer's edge, a visible face: file them flush on all seven layers. The spacer's 1.3 mm
strip in front of the battery pocket (~90 mm long) is fragile: handle the spacers flat.

**Option:** JLC can place the 12 nuts on the bottom plate (C2915631 should be an Extended part like C2915630: check); that needs a
small BOM / CPL for the plate.

**Cost:** JLC charges about the same from 0.4 to 1.6 mm (2.0 mm costs extra) and makes at least 5 of each design and
thickness. One order of each line gives 5 keyboards' worth of top and bottom plates and 2.5 keyboards' worth of each
spacer thickness (two per keyboard at 1.0 mm and two at 1.2 mm). Order 10 of each spacer for 5 keyboards.

**Main PCB panel:** the rail tabs sit on solid board (the left half's at x 24.5, 146, 157), not on the 1.3 mm strip in
front of the battery pocket. File every stub flush: the PCB edge is a visible face.

## Files

| File | What |
|---|---|
| `split-tkl-assembly.sc` | Full assembly: both PCBs and the five FR4 layers per half as STEP files (`../kicad/step/`, the 1.2 mm spacer as `split-tkl-spacer12-*.step`), plus the hardware (`split-tkl-case.sc`). Exploded view `Exploded stack`. |
| `split-tkl-case.sc` | SMT nuts, washers, dummy batteries, in groups: `SMT nuts`, `Washers`, `Batteries (dummy)` |
| `gen_case.py` → `case.json`, `case_expect.json`, `assembly.json` | Generator: reads `board_facts.json`; writes the SolidCraft steps, the expected volume (13 859.5 mm³, 26 bodies) and the assembly steps |
| `case_geom.py` | Outline offsets used by `tools/tkl/plates/plates.py` |
| `img/layers-left.png` | The left half's layers (KiCad renders, `tools/tkl/plates/layers_img.sh`) |

**Rebuilding:**
1. The FR4 layers come from `tools/tkl/plates/`:
   - `extract.py`: KiCad python, writes `geo.json` from the boards;
   - `plates.py`: shapely (uv venv), writes `plates.json` and previews; it also checks that the spacer rim clears
     every part;
   - `build.py`: KiCad python, writes the boards;
   - `check.sh`: DRC and STEP files;
   - `fab.sh`: Gerbers;
   - `layers_img.sh`: the layer image.

   `plates.py` also writes the PCB outline (`pcb_outline`), which `tools/tkl/eco_flush_edge.py` put on the boards.
2. Run `python3 gen_case.py`, then run `case.json` and `assembly.json` as SolidCraft `batch` steps. If the tab is
   already new, skip `assembly.json`'s first step (`new_design`).

The MCP session can only touch its own folder, so the steps use a mirror of `Hardware/` there (`…/hw/kicad`,
`…/hw/case`): set `SOLIDCRAFT_MIRROR=<that folder>/hw` before `python3 gen_case.py`, so the paths in the steps point
at it. Copy the results back.

Python: `extract.py`, `build.py` and the KiCad checks need KiCad's python (`import pcbnew`); `plates.py` needs shapely
and `layers_img.sh` Pillow, each in a uv venv (`uv venv; uv pip install shapely` / `pillow`).

**No interference check:** on two full PCB STEP files, SolidCraft 0.57's interference check hung the app (review 22).
The clearances are checked in 2D per layer instead: `plates.py` builds the spacers from the parts' keep-outs and
asserts the rim. The heights are checked against the parts' heights above.

## Before ordering

- [ ] Top plate: choose JLC's countersink option (12 NPTH holes, Ø3.1 → Ø5.0, 90°, from the top) and upload
      `top-plate-countersink-drawing.pdf`; JLC needs > 0.2 mm of board under a countersink (0.25 mm here). Or plan
      to countersink by hand with a 90° bit.
- [ ] Order the spacer zip twice: 1.0 mm and 1.2 mm (two of each per keyboard).
- [ ] Order an SWD probe or pogo pins (the bootloader, once, before step 2), a 1.5 mm hex bit, 12 × M2.5 × 6
      countersunk screws and 12 SMTSO2530CTJ nuts per keyboard, and stick-on feet.

## When the boards arrive

- [ ] Measure the spacers (calipers): the three lower ones together ≥ 3.25 mm (see "Under the PCB"). Mark the 1.2 mm ones.
- [ ] Solder one nut on a bottom plate and check it stays square and holds when the screw is tightened.
- [ ] Stack one half dry: the pilots enter the PCB holes; the switch lever, LEDs and USB plugs line up with their notches.
- [ ] Check the cell drops into the pocket and its leads reach the BAT pads.
- [ ] Range test with the case closed (FR4 over the antenna on all sides).
