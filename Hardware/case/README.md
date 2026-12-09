# Case and full assembly (split-xt-tkl)

**The case is printed (review 23):** two parts per half, 7.4 mm, the PCB recessed inside the top part's skirt, five M2.5
screws per half into hex nuts. See [Printed case](#printed-case-the-current-case-review-23) below, with its own assembly
order and checklists.

**FR4 alternative (review 22, the user's design):** a **7-layer FR4 "layer cake"** (6 before review 22 round 3), bolted through from the top into SMT nuts
soldered on the bottom plate, no printed parts. The layers close the sides themselves and enclose
everything, battery included; the only side openings are the USB-C ports, the power-switch lever and the two status
LEDs. The top and bottom are flat: no nuts, feet or screw heads stick out. The FR4 layers are ordinary bare PCBs
(no copper except the nut pads), so JLC makes them from Gerbers. SolidCraft holds the hardware and the assembly.

**Review 23** reworked the PCB for the printed case (below): its edge sits 1.0 mm inside the case's faces (0.7 mm along the
USB-C ports) so the printed top part's skirt can enclose it, the USB-C receptacles' faces are flush with the outer face,
the battery pocket's outer wall is 0.7 mm thicker and there are **5 fixings per half** instead of 6. The FR4 layers are
rebuilt from the same boards and order as before, but in the FR4 stack the recessed PCB leaves a 1.6 mm tall, 1.0 mm
deep groove round every side face: close it with a 1.6 mm FR4 frame layer (not designed yet) or use the printed case.

![The left half's layers, top to bottom](img/layers-left.png)

## FR4 alternative

Everything from here to [Printed case](#printed-case-the-current-case-review-23) describes the FR4 layer-cake
alternative (review 22).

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
- Every layer has the same outline (since review 23 the PCB is 1.0 mm inside it: see above): 1.3 mm beyond the review-21 key outline on the outer edges,
  r 2 outer corners, and on the half-pitch line on the split edge, so cased halves butt together with the 19.05 mm
  pitch unbroken.
- The split edge's step corners are filleted (review 22 pass B): inside corners r 0.5, outside corners r 1.2. A router
  can't cut a sharp inside corner (JLC leaves r 0.5 to 1.0), and with sharp outside corners opposite them the halves
  would have stood 0.5 to 1.0 mm apart. With the fillets they still butt at either cutter radius.
- The spacers keep a rim of at least 0.8 mm all round; the PCB closes the battery pocket on all sides.
- The switches sit in the top plate as usual; only their housings and keycaps stand above it.

**Openings:**
- **USB-C (review 23):** the receptacle's face is flush with the outer face, so a plug's overmold stays outside the case.
  The spacers have a 9.34 mm notch per port (the shell + 0.2 mm each side), the PCB a 9.54 mm slot; the top and bottom
  plates have none (the shell's top is level with the PCB's top face). Until review 23: a 12.8 mm notch through every layer.
- **Power switch:** a 4.9 mm notch in the spacers. The lever ends 0.35–0.48 mm inside the outer face (the footprint's drawing / LCSC's model; 0.1 before review 23's recess); use a fingernail or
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
| Reset button (TS2306A, 0.65 mm; the BOM part C5363482) | 0.74 |
| Power switch (PCM12SMTR) | 1.42 |
| Level shifter U113 (SOT-23-5; review 23, was the 1.57 mm WS2812B 5050) | 1.45 max |
| **E73** | **3.0 ± 0.1** (Ebyte's drawing) + the solder joint: ~3.1, 0.3 mm clear |

The E73's height: Ebyte's specification (chapter 3, side view) gives 3.00 ± 0.1 mm, shield and ceramic antenna
included. The KiCad 3D model was a 2 mm box until review 22 round 3 (then scaled to 3.0 mm; since review 23 it is LCSC's model
of the module, 3.0 mm), and the 7.0 mm stack was sized from it: with 2.2 mm under the PCB the module would have hit the bottom plate by ~0.9 mm.

Worst case (JLC ±10 %: 1.08 + 1.08 + 0.90 = 3.06 mm against 3.1 + solder) the module could just touch, so
**measure the delivered spacers**: the three lower ones together ≥ 3.25 mm. If they're thinner, order the bottom
1.0 mm spacer at 1.2 mm too (8.4 mm overall).

**Antenna:** the bottom plate is solid FR4 under the E73's antenna (FR4 is RF-transparent). Keep it FR4: an
aluminium bottom plate would sit right under the antenna. The nearest nut pad is about 30 mm from the module (left H5, since review 23).

**Battery:** 6.0 mm from the bottom plate to the top plate's underside (−5.0 … 1.0), through all four spacers and
the PCB pocket. A 4.0 mm cell (402080) leaves 2.0 mm; a 5 mm cell would fit too (check its width and length).

**Battery leads (review 22 pass 4):** a 2 mm channel in the spacers runs from the pocket's end, past the H6 nut hole (review 22; since review 23 the right channel passes H2, and the left half has no hole there), to
J103's window (left 11 mm, right 26 mm long). The leads lie in it and solder to J103's **back** pads from below,
before the bottom plate goes on. Insulate the cell and the leads with Kapton.

**Solder window at J103 (the user's request):** every spacer clears J103's two pads by 1.5 mm all round (`SOLDER_CLR`
in `plates.py`; before, only the 0.3 mm part margin, ~0.55 mm from the pads). That leaves room for each joint's bulge
and for the BAT+ wire to pass the BAT− joint; the window runs into the channel. The spacers above the PCB have it too,
for the top-side fillet of the plated pads. Keep each joint under 3 mm high: 3.4 mm of spacer sits between the PCB and
the bottom plate.

## Fixings (5 per half; 6 before review 23)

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

## Assembly order (FR4 alternative)

0. Flash the bootloader through each half's SWD pads (TP101–TP104, top face) and test the half over USB-C, before any
   plate goes on. From step 2 the pads are covered for good (the user's decision: they are only a fallback; updates go
   over USB-C).
1. Solder the 10 nuts on the bottom plate (below), then dry-fit: lay the 1.0 mm and the two 1.2 mm spacers on it and
   set the bare PCB on top. All five pilots must drop into the PCB's holes. Fix any nut that doesn't now, while the
   switches are still out.
2. Fit the stabilisers in the top plate. Stack top plate, upper spacer, 2 washers per hole and the PCB; hold the
   stack with temporary M2.5 × 8 screws and hex nuts (or tape).
3. Clip the 90 switches through the top plate into the PCB and solder them from below. From here the switches hold
   the top plate, spacer and PCB together.
4. Turn it over. Lay the two 1.2 mm spacers and the 1.0 mm spacer on, drop the cell into the pocket, run its leads along
   the channel and solder them to J103's back pads.
5. Take all the temporary screws out, lay the bottom plate on (nuts up into their holes) and fit the five M2.5 × 6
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
- If that proves fiddly: a 1.6 mm FR4 "nut jig" board with only the five Ø4.2 holes (the PCB's outline, no parts) laid
  on the three lower spacers locates every pilot during reflow. It isn't in the order yet.

## Ordering the FR4 layers

Gerbers: `../kicad/split-tkl/case-plates/<layer>/fab/<layer>-panel-gerbers.zip`. Each is one design holding both
halves: the right half is turned 180° under the left, with a 2 mm routed slot and 6 tabs with mouse bites.

| Design | Thickness | Per keyboard | Notes |
|---|---|---|---|
| top-plate | 1.2 mm | 1 | **Countersink option:** 10 holes, Ø3.1 → Ø5.0, 90°, NPTH, from the top (F); upload `top-plate-countersink-drawing.pdf`. Remark: no copper, intentional (mechanical part). Black mask both sides looks best. |
| spacer | 1.0 mm | 2 | Remark: no copper, intentional (mechanical part). |
| spacer | 1.2 mm | 2 | the same zip, ordered at 1.2 mm |
| bottom-plate | 1.0 mm | 1 | copper only on the 10 nut pads (top face); ENIG gives flatter pads than HASL; FR4, not aluminium (antenna) |

**Top plate countersinks:** KiCad 10.0.8 keeps the countersinks on the pads but doesn't write them to the drill file.
JLC's countersink option asks for the sizes above and a picture of the holes: `fab/top-plate-countersink-drawing.pdf`
(kept out of the zip, and the zips carry no drill maps, so JLC can't misread extra layers). JLC needs > 0.2 mm of
board under a countersink; Ø3.1 leaves 0.25 mm. Otherwise countersink the holes by hand with a 90° bit. Either way
the countersink cuts through the mask and shows a ring of bare FR4, and the plate edges show FR4 too.

**Mouse-bite stubs** sit on every layer's edge, a visible face: file them flush on all six FR4 layers. The spacer's 2.0 mm
strip in front of the battery pocket (1.3 mm before review 23) (~90 mm long) is fragile: handle the spacers flat.

**PCB edge in the FR4 stack (review 23):** the spacers' 0.8 mm rim stops short of the recessed PCB (1.0 mm in), so along
rim-only stretches the board's edge rests on nothing but the spacers' inner keep-out walls; with the groove (above) this
is another reason the FR4 stack needs a frame layer before it is ordered again.

**Option:** JLC can place the 10 nuts on the bottom plate (C2915631 should be an Extended part like C2915630: check); that needs a
small BOM / CPL for the plate.

**Cost:** JLC charges about the same from 0.4 to 1.6 mm (2.0 mm costs extra) and makes at least 5 of each design and
thickness. One order of each line gives 5 keyboards' worth of top and bottom plates and 2.5 keyboards' worth of each
spacer thickness (two per keyboard at 1.0 mm and two at 1.2 mm). Order 10 of each spacer for 5 keyboards.

**Main PCB panel:** the rail tabs (the left half's at x 24.5, 146, 157) sit on solid board, not on the strip in front of
the battery pocket, which is 1.0 mm since review 23: cut the tabs with flush cutters rather than snapping them, and
handle the boards by their key area. The PCB edge is hidden inside the printed case's skirt.

## Files

| File | What |
|---|---|
| `split-tkl-assembly.sc` | **Review 22 state (not regenerated since):** full assembly: both PCBs and the six FR4 layers per half as STEP files (`../kicad/step/`, the 1.2 mm spacer as `split-tkl-spacer12-*.step`), plus the hardware (`split-tkl-case.sc`). Exploded view `Exploded stack`. |
| `split-tkl-case.sc` | Review 22 state: SMT nuts (6 per half at the review-22 sites), washers, dummy batteries, in groups: `SMT nuts`, `Washers`, `Batteries (dummy)` |
| `gen_case.py` → `case.json`, `case_expect.json`, `assembly.json` | Generator: reads `board_facts.json`; writes the SolidCraft steps, the expected volume and the assembly steps. The committed `case.json` / `case_expect.json` / `assembly.json` are review 22's; re-run with today's `board_facts.json` (5 holes per half) it gives 13 925.8 mm³, 22 bodies |
| `board_facts.json` | The boards' facts the case is built from: the frozen review-21 key outline, holes, battery pocket, parts (read by `plates.py`, `print_parts.py`, `gen_case.py`) |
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

## Printed case (the current case, review 23)

Two printed parts per half, FDM in clear PETG (or resin at JLC3DP:
8001 transparent, ±0.3 % over 100 mm, so mind the screw holes and the flush edge). Generated by
`tools/tkl/plates/print_parts.py` from the same keep-outs as the FR4 layers (`plates.py`'s `print` block). Not yet
ordered or printed: print the test pieces first (below).

| Part | Z (mm) | What |
|---|---|---|
| Top part | 0 .. 2.2 | top plate 1.2 (the Choc clip needs exactly 1.2) with the upper spacer 1.0 on it |
| PCB | −1.6 .. 0 | |
| Bottom part | −5.2 .. −1.6 | floor and walls in one piece: **7.4 mm overall** (FR4 stack 8.2) |

- **No supports inside:** each part prints visible face down, a plate with its spacer standing on it. The generator
  checks every downward face of the meshes. The only overhangs are the five nut-recess ceilings per half (5 mm
  bridges, which print without supports), the ceilings of the debossed port labels (~0.4 mm bridges on the top part's
  bed face) and the switch cap's fork slot.
- **Depths:** printing sets each pocket's depth freely, so only the E73 (3.0 ± 0.1 mm) gets the full 3.2 mm, over a 0.4 mm
  floor. The battery, its lead channel and J103's window are full depth too. Every other pocket is 2.4 mm over a
  1.2 mm floor. The tallest other parts are the centre posts (1.7 mm), the SOT-23 parts (≤ 1.45 mm; the 1.57 mm 5050 LED is gone
  since review 23) and the power switch (1.42 mm); the reset button is 0.65 mm (until review 23 the docs and the 3D model had a 2.0 mm TS-1088, not the BOM's TS2306A). Under the PCB a switch needs room only round its pins and post (0.8 mm), not its whole courtyard.
- **Battery pocket:** stops 2.0 mm short of the outer face in both parts. Since review 23 the PCB's pocket stops on the
  same line (`eco_battery_wall.py`; it reached to 1.3 mm, which you judged fragile), so with the recess the board keeps
  a 1.0 mm strip there. That leaves 20.8 mm across for the 20 mm 402080 cell: **20.5 mm is a hard maximum** for the
  cell (0.15 mm a side; FDM pockets print undersize and pouch cells swell, so measure the cell and the pocket). A deeper
  pocket needs the COL1 / COL2 / COL4 runs just below it re-routed (design review 2).
- **Port labels (design review 3):** `USB` and `LINK` debossed 0.3 mm into the top face, 2.0 mm tall, over each port,
  as on the FR4 top plate. The LINK port back-drives what is plugged in: plug only the other half into it.
- **No edge windows for the status LEDs:** their light shows through the clear case. The power switch's lever and
  the USB-C ports keep their openings.
- **PCB recess and skirt (review 23):** the PCB's edge is 1.0 mm inside the case's faces (0.7 mm along the USB-C ports).
  The top part carries a skirt down to the bottom part (z −1.6 .. 0) that closes the gap: 0.3 mm clear of the PCB edge
  (0.15 mm along the ports; 0.2 / 0.1 until design review 2: JLC's outline is ±0.2 mm and the print's scale adds
  ~0.4 mm over a half), at least 0.7 mm wide (0.55 mm along the ports). No PCB edge shows, and the skirt locates the
  board.
- **One datum (design review 2):** the bottom part's rim under the skirt tops out at z −1.6 and the skirt closes on it;
  the walls and bosses under the board stop 0.15 mm lower, so a board up to 1.75 mm thick (JLC ±10 %) can't hold the
  seam open. The switches hang the PCB from the top plate; the screws clamp the two parts through the skirt and rim.
- **USB-C opening (review 23):** the shell's stadium (8.94 × 3.16 mm, r 1.58) + 0.2 mm all round: 9.34 × 3.56 mm, with
  the receptacle's face flush with the outer face. A printed cradle under each shell takes the plug's push into the
  bottom part.
- **Power switch cap (review 23):** a printed slider on the PCM12's lever, one per half (`split-tkl-print-switch-cap.stl`).
  The 3.6 × 2.0 mm knob, with six Ø1.0 mm dimples 0.2 mm deep for the thumb, stands 0.3 mm proud of the outer face
  through a window in the bottom part; a flange behind the face (0.6 mm lip) keeps it in. Fit it on the lever (slide it
  on from outside, under the skirt) before the bottom part goes on.
  - **The lever's size is unconfirmed** (design review 2): C&K's drawing couldn't be downloaded, and LCSC's model
    (0.76 mm lever at ±0.89 mm) disagrees with the KiCad footprint's drawing (1.3 mm at ±0.75 mm; 1.5 mm travel, as
    DigiKey lists). So the slot takes the wider lever (1.42 × 0.98 mm, 1.35 mm deep) and the window allows ±1.25 mm,
    enough to push the narrower one to its stops (with ~0.3 mm of free play each way if it is the narrow one). Measure a
    PCM12SMTR, set `LEVER_X`, `LEVER_W` and the `_ALT` pair in `print_parts.py` to it and regenerate for a snug fork.
  - It is 13 mm³ with a sub-millimetre fork: print it in resin (or FDM with a 0.2 mm nozzle), a few at a time.
- **Space for the parts** (the 3D models in SolidCraft):
  - E73: 0.115 mm to the floor;
  - reset button: 1.66 mm (0.3 mm with the 2.0 mm TS-1088 model used until review 23);
  - battery: 5.8 mm, from the top plate's underside to the floor.
- **Switch grip:** the upper spacer leaves 0.1 mm round the 14.0 mm cut-out (0.125 mm to the 13.95 mm housing).
  Reliefs 6.0 × 0.6 mm at the middle of each side give the latch clips room under the plate. Our drawing doesn't show
  which sides the clips are on, so all four sides have one. Check on a two-key test piece.
- **Fixings:** 5 per half, M2.5 × 7 countersunk screws (ISO 10642) from the top into DIN 934 M2.5 hex nuts, pressed into
  recesses (5.15 AF, 2.3 deep) in the bottom part's underside. Each recess is turned 0° or 30°, whichever leaves more
  wall (`print.json` `nut_rot_deg`). 5.15 AF grips a DIN 934 nut (4.82–5.00 AF) only because FDM prints it undersize:
  in a resin print the nuts are loose, so fix them with a drop of CA glue.
  - **Left H5** (top split corner): the countersink comes to 0.5 mm from the next switch cut-out, and no site near that
    corner leaves more (design review 2 searched with a 1.0 mm web). Snug that screw lightly; check it on a test piece.
  - The nut sits 0.3 mm inside the face (z −4.9 .. −2.9); the screw tip is at −4.8, with 1.9 mm of thread engaged.
  - No washers and no SMT nuts: the upper spacer is solid round the screw.
  - `FASTENER=insert` makes heat-set insert holes instead: 3.2 × 3.2 mm from the top face, for M2.5 × 3 inserts with
    a 3.5 mm OD, and M2.5 × 6 screws. That's FDM only: resin doesn't melt.
- **Locating pin (review 23: one per half):** a Ø2.5 mm pin on the bottom part goes through the PCB's LOC1 hole (Ø2.6
  NPTH) into the top part's Ø2.9 hole (design review 2: the switches already locate the top part, so the tight fit is in
  the PCB only), 0.8 mm deep with a 0.3 mm chamfer. The skirt locates the board's edge, so the corner slot
  (LOC2) is gone. LOC1 is at KiCad (123.2, 108.55) on the left and (115.5, 78.05) on the right (`print/locate.json`;
  candidate map `print/preview-pins-*.png`).
- **Test pieces before the full parts:**
  - two keys with the plate thickness (the clip);
  - a nut recess (press fit);
  - a pin;
  - the switch cap on a PCM12 (the fork's fit, the knob's travel): **print this first**, the lever's size is unconfirmed;
  - a PCB corner and a USB-C lobe dropping into the skirt (tune the print's XY scale on the hole-to-hole test first);
  - hole-to-hole spacing over the full length against the PCB.

| File (`print/`) | What |
|---|---|
| `split-tkl-print-{top,bottom}-{left,right}.stl` | For the slicer: in print orientation, bed at z 0 |
| `split-tkl-case-{top,bottom}-{left,right}.stl` | As assembled (case frame), for SolidCraft |
| `split-tkl-print-switch-cap.stl`, `split-tkl-case-switch-cap-{left,right}.stl` | The power-switch cap: print orientation (knob up), and as assembled |
| `locate.json`, `print.json` | Pin sites; volumes, checks, parameters |
| `preview-{top,bottom,pins}-*.png` | The layers of each part, and the pin candidate map |
| `shots/*.png` | Review renders from before design reviews 2–3 (skirt clearance, nut turn, labels not shown) (`solidcraft-cli snapshot`): overview, underside, the bar, each part drawn solid, the battery edge, a stabiliser, sections through a screw, the E73 and the battery |
| `../split-tkl-print-assembly.sc` | Both PCBs with the four printed parts, drawn clear (30 % opacity), and the two switch caps (orange) |

Rebuild: `extract.py` → `plates.py` (as for the FR4 layers), then run
`print_parts.py GEO.json PLATES.json OUT_DIR` (shapely, manifold3d, Pillow in the uv venv). Insert the PCB STEPs and
the assembled STLs into SolidCraft with `file.insert_step` / `file.insert_mesh`, then
`appearance.assign {color: "#e4f1f6", opacity: 0.3}`.

### Printed case: assembly order

0. Flash the bootloader through each half's SWD pads (TP101–TP104) and test the half over USB-C before casing it.
1. Fit the stabilisers in the top part. Lay the PCB into the top part (it drops inside the skirt), clip the 90 switches
   through the top part into the PCB and solder them from below: the switches now hang the PCB from the top part.
2. Slide the switch cap onto SW101's lever from outside, under the skirt.
3. Press the 5 nuts into the bottom part's recesses (a drop of CA glue in a resin print).
4. Drop the cell into the pocket, run its leads along the channel and solder them to J103's back pads.
5. Lay the bottom part on (its pin enters LOC1, the cap's flange drops behind the lip) and fit the five M2.5 × 7
   countersunk screws from the top. Snug them; left H5 lightly (0.5 mm countersink web).

### Printed case: before ordering

- [ ] Print the test pieces (above), the switch cap first; set the print's XY scale from the hole-to-hole test.
- [ ] Measure a PCM12SMTR's lever and the cells (≤ 20.5 mm wide); regenerate if either differs.
- [ ] Per keyboard: 10 × M2.5 × 7 countersunk (head Ø5.0), 10 × DIN 934 M2.5 nuts, a 1.5 mm hex bit, stick-on feet
      ≥ 1 mm, an SWD probe or pogo pins (bootloader, once).

## Before ordering (FR4 alternative: first design the frame layer)

- [ ] Top plate: choose JLC's countersink option (10 NPTH holes, Ø3.1 → Ø5.0, 90°, from the top) and upload
      `top-plate-countersink-drawing.pdf`; JLC needs > 0.2 mm of board under a countersink (0.25 mm here). Or plan
      to countersink by hand with a 90° bit.
- [ ] Order the spacer zip twice: 1.0 mm and 1.2 mm (two of each per keyboard).
- [ ] Order an SWD probe or pogo pins (the bootloader, once, before step 2), a 1.5 mm hex bit, 10 × M2.5 × 6
      countersunk screws and 10 SMTSO2530CTJ nuts per keyboard, and stick-on feet.

## When the boards arrive (FR4 alternative)

- [ ] Measure the spacers (calipers): the three lower ones together ≥ 3.25 mm (see "Under the PCB"). Mark the 1.2 mm ones.
- [ ] Solder one nut on a bottom plate and check it stays square and holds when the screw is tightened.
- [ ] Stack one half dry: the pilots enter the PCB holes; the switch lever, LEDs and USB plugs line up with their notches.
- [ ] Check the cell drops into the pocket and its leads reach the BAT pads.
- [ ] Range test with the case closed (FR4 over the antenna on all sides).
