# Switch plates (split-xt-tkl)

One plate per half, built in SolidCraft from the KiCad boards (review 20).

| File | What |
|---|---|
| `split-tkl-plate.sc` | SolidCraft design: both plates in their joined position, parameters `T` (thickness), `Ztop` (plate top above the PCB), `cut` (switch cut-out), `hole_d`, `corner_r` |
| `split-tkl-plate-left.step`, `split-tkl-plate-right.step` | 3D, one plate each |
| `split-tkl-plates-top.dxf` | Flat outlines of both plates (top view, mm, layer `VISIBLE`) for laser cutting |
| `plate_layout.json`, `plate_L.json`, `plate_R.json` | The geometry taken from the boards and the SolidCraft build steps (rebuild: run them as `batch` steps, or `solidcraft-cli run plate_L.json`) |

## Geometry

- **Coordinates:** layout mm (the halves' joined frame): X to the right, Y = −(mm down from the top edge), Z up from the PCB's top surface. The right plate sits at its joined position, 2 mm from the left one across the split.
- **Thickness and height:** 1.2 mm, top face 2.2 mm above the PCB. Kailh's PG1353 (Choc v2) drawing puts the housing flange 2.20 mm above the PCB. It doesn't state the plate thickness the clips are designed for; 1.2 mm is the usual Choc plate, and the 3D-printed test fit checks it.
- **Switch cut-outs:** 14.0 × 14.0 mm. The PG1353 housing is 13.95 ± 0.05 mm. The KiCad footprint's Eco2.User cut-out was Choc v1's 13.8 mm and is now 14.0 mm too.
- **Stabiliser cut-outs:** taken from the boards' `STAB_Choc_LP_2u-3u` footprints (2 per stabiliser, 6.30 × 6.85 mm, ±12 mm).
- **Outline:** the PCB outline (split edge 1 mm inside the half-pitch line, outer corners r 3 mm), cut off at 22.5 mm from the top edge. That is 0.5 mm below the battery zone, which ends at 22.0 mm, and 2.5 mm above the top row's cut-outs. The battery and bar strip above it gets a **separate top cover** that is part of the case, because the 4 mm cell is taller than the 1 mm gap under the plate.
- **Screw holes:** 2.7 mm (M2.5 clearance) at the PCB mounting holes inside the key area: left H2–H5, right H2–H5. The webs from hole to cut-out are at least 2.1 mm.

## Before ordering

- [ ] Print a test plate (or a strip of it) and check that a Choc v2 switch clips in firmly.
- [ ] **Screw heads:** the plate holes sit between keys, under the keycap edges, so a screw head on top of the plate must clear a pressed keycap. Check with a keycap from the set before choosing the screw: a low wafer head, or screwing from below into a spacer.
- [ ] Spacer between PCB and plate: 1.0 mm (2.2 − 1.2) at each screw hole.
- [ ] Aluminium: laser-cut from the DXF (1.2 mm, e.g. 5052).
