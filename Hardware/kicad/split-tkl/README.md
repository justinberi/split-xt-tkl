# Split 80 % (TKL, ANSI) — KiCad hardware

A wireless split tenkeyless keyboard. It has 90 keys: 44 on the left half and 46 on the right. The switches are low-profile Kailh Choc v2, soldered to the board (review 21: no hot-swap sockets). The case (review 23) is printed: two parts per half, 7.4 mm, with the PCB recessed 1.0 mm inside the top part's skirt; see `Hardware/case/`.

Each half carries its own ESP32-S3-MINI-1 module (review 26; an nRF52840 E73 before), charger, battery and two USB-C ports, all on a 22 × 92 mm **core bar** along its top edge. The flat LiPo cell lies beside the bar, in the same top strip, dropped through a pocket cut out of the PCB onto the case's bottom part (review 21; closed along the top edge by a strip of PCB in reviews 22–24; an open notch again since review 25).

The split edge runs along key-cell boundaries. The case's split faces lie **on the half-pitch line** (review 22). Since review 23 each PCB's edge, the split edge included, sits 1.0 mm inside the case's faces so the printed case encloses it (review 22 had it flush; before that it also stopped 1 mm short, for a printed wall). Two cased halves butt case to case into a one-piece TKL with an unbroken 19.05 mm grid; two bare PCBs stand 2 mm apart.

![layout](../../layout/split-tkl.svg)

| folder | content |
|---|---|
| `left/`, `right/` | the two halves: root sheet = `keys.kicad_sch` + `core.kicad_sch`; PCB = keys + core bar |
| `core-bar-left/`, `core-bar-right/` | the two bars on their own (routed masters, mirror images in part order): `core.kicad_sch`, `core-bar-*.kicad_pcb` |
| `lib/` | `zx66` (key parts), `zx66core` (bar parts), 3D models |
| `panel/` | both halves in one JLC panel (`split-tkl-panel.kicad_pcb`) and its fab files in `panel/fab/` |
| `gen/` | local build output (gitignored): the generator's halves before routing, `manifest.json` |
| `../step/split-tkl-*.step` | STEP exports of both halves, both bars and the panel (`kicad-cli pcb export step --subst-models`), made after the last DRC |
| [`../../layout/split-tkl-keycaps.svg`](../../layout/split-tkl-keycaps.svg) | the keycap set: sizes, legends, counts |

Open any `*.kicad_pro` with KiCad 10. The projects carry their own library tables.

## Verification (kicad-cli 10.0.8)

| board | DRC errors | unconnected | sch↔pcb parity | ERC errors |
|---|---|---|---|---|
| core-bar-left, core-bar-right | 0 | 0 | 0 | 0 |
| left, right | 0 | 0 | 0 | 0 |
| panel | 0 | 0 | – (no schematic) | – |

- **Design rules:** 0.15 mm clearance, 0.3 mm copper to edge, 0.3 mm via drill.
- **`tools/tkl/review_tkl.py`:** 0 issues. It checks:
  - the matrix, the LED chain and the module pin map (review 26: the ESP32-S3's, strapping pins unconnected, EN RC, 3V3 and ADC capacitors);
  - the bar circuit net by net, including the P-FET power switch;
  - no tracks or vias under the module's antenna;
  - the part sides.
- **`tools/tkl/seam_check.py`:** every split-edge segment (7 per half; rows 3 and 4 share one since review 16) lies on the half-pitch line, the two PCBs touch all along the split without overlapping, and the key pitch across the join is 19.05 mm in every row. Both it and `split_clear.py` take the inset from `SEAM_INSET` (default 1.0 since review 23's recess; 0 checks a review-22 board) and the key origins from `gen/manifest.json` (committed).
- **`tools/tkl/split_clear.py`:** nothing crowds the split edge (review 22's figures, edge then on the half-pitch line: pads ≥ 2.27 mm from it, tracks ≥ 1.35 mm, pour 0.30 mm, courtyards ≥ 0.93 mm; since review 23 the edge is 1.0 mm further in and the check passes with the 1.0 mm inset).
- **Ground:** each half's GND copper is one connected piece (`gnd_groups.py`), with no fill island 10 mm or longer tied down by fewer than two vias (`slivers.py`).
- **LED supply** (`rgb_drop.py` + `rgb_solve.py`, a resistive model of every VCC_RGB track), run at a conservative **15 mA per LED** (above the ~10 mA of the 25 % cap): the farthest LED sees a 0.14 V (left) / 0.12 V (right) drop. The busiest segments carry 0.60 A (left) / 0.69 A (right) in that model (≤ 0.45 A at the firmware cap); a few of them are 0.254 mm where neighbours leave no room, e.g. a 16 mm left B.Cu run beside COL3 (IPC-2221: ~1 A at 10 °C rise).
- **Bar copies:** the bar inside each half matches its `core-bar-*` master track for track, with these exceptions: one right-bar GND stitching via, left out of the half where a key track crosses its spot; and since review 23 the halves' USB-C receptacles sit 1.3 mm further out (`eco_usb_flush.py`, halves only: the masters keep the review-22 position) with their pad tracks stretched to match. U113 and R124 are in both.

## Keys and matrix

- **Switches:** Kailh **Choc v2** PG1353 (MX-compatible stem, so low-profile MX-stem keycaps fit), **soldered** (review 21): the pins go into 1.2 mm plated holes where the hot-swap socket's holes were (footprint `SW_Kailh_Choc_V2_Solder`). The old socket pads stay on the back as unpasted copper bridged to the pins, so the matrix routing didn't change. The hot-swap sockets (Kailh CPG135001S30) hung 3.1 mm under the board; with them gone the bottom plate sits 2.2 mm under the PCB (review 22). Under the board the pins stick out 1.4 ± 0.2 mm (3.00 mm pins) plus solder, and the centre post 1.70 mm.
- **Diodes:** **1N4148W**, COL2ROW. Each sits at (7.4, 1.0) mm from its switch centre in the key's own frame. Every key that has the split on its east side is turned 180°, so its diode lands on the side away from the split; the 2u-and-wider keys are turned 90° for their stabiliser slots, so their diodes sit above the switch.
- **LEDs:** per-key **SK6812MINI-E** reverse-mount LEDs, each with its own 100 nF capacitor at VDD; 5 × 1 µF along VCC_RGB per half and 10 µF at the bar.
- **Stabilisers:** cut-outs for every key of 2u and wider, plate-mount **Kailh Choc V2** stabilisers (CPG1353G24D01, keeb.io's "Kailh Choc V2 stabilizers").
  - **Footprint (rev10-5, `eco_stab_v2.py`):** it had the Choc V1 (PG1350) stabiliser's cut-outs, coordinate for coordinate Keebio's `Kailh-PG1350-Stab-Cutout`, whose 5.3 × 5.5 mm PCB holes a V2 housing can't pass. Now: PCB cut-outs 6.5 × 9.5 mm per housing (Keebio's `Kailh-Choc-V2-2u-Stabilizer-CPG1353G24D01-Cutout`; review 25: the V1 footprint's two PCB wire slots per stabiliser are gone, `eco_stab_noslot.py`: on the V2 part the wire doesn't reach the PCB); plate cut-out per Keebio's plate generator (kb-plategen `StabilizerCutout.ts`, ChocV2: housing 5.95 × 7.95, tab 4.55 × 6.25, a 1.4 mm wire slot joining the tabs), tabs on the same side as before. The V1 and V2 parts aren't interchangeable (Keebio), and Gateron's LP plate-mount stabiliser needs a 6.5 × 16 mm PCB cut-out, so it doesn't fit these boards. **Where the wire runs (review 25, the user's question):** the crossbar lies in the plate's wire slot, about flush with the plate's top (z −1.4 … −0.2 from it, Ø1.2 mm), and pivots in the housings' tabs, which hang to 0.2 mm above the PCB; only the two housing blocks pass through the PCB (to 1.6 mm below its underside). The plate slot is therefore needed and stays; it sits under the cap's edge. Sources: Keebio's photos of the part in plates and its cut-outs (positions), the P2PPCB project's measured model (heights); no Kailh drawing or STEP exists. The 3D model is now `lib/3d/Stab_Choc_V2_2u.step` from `tools/tkl/stab_choc_v2_model.py` (it was a hand-drawn block model whose wire ran under the PCB, through the old slots), and `tools/tkl/check_stab_fit.py` places it at all six stabilisers against the boards, the plate and the printed parts: no overlap; the housing has 0.075 mm a side in the plate hole and 0.35 mm in the PCB hole, the wire ~0.1 mm a side in the slot, 0.8 mm under the blocks to the bottom part's pocket floor. **Before ordering boards,** fit one V2 stabiliser to the printed top part's test piece (plate cut-out, housing depth through the PCB, wire clearance): Kailh publishes no drawing of it.
  - Stabilisers can't be serviced once the switches are soldered: their plate clips sit outside the PCB cut-out, out of reach from below.
  - Left: Shift 2.25u and Space 3.5u (review 16; a 3D-printed cap).
  - Right: Bksp 2u, Enter 2.25u, Shift 2.75u and Space 2.75u.
  - 2u stem spacing for every one of them (the `STAB_Choc_LP_2u-3u` footprint: 24.0 mm between the stems, Keebio's V2 spacing, 0.2 mm wider than Cherry's 23.8 mm; Keebio sells them for standard MX-spaced caps), 6 stabilisers per keyboard.
  - **Longer low-profile stabilisers don't fit a 3.5u cap.** The only other low-profile plate-mount size on sale is 6.25u (Gateron, stems about 100 mm apart), wider than the 66.7 mm cap. Review 25 (the user asked again): the Choc V2 stabiliser is sold in 2u only (Keebio); Kailh's Choc V1 stabilisers come in 3u (~40 mm between the stems) and 6.25u, but only for V1 switches, and the V1 and V2 parts aren't interchangeable. The user accepted the 2u part for the 3.5u Space, to be tested. So the 3.5u Space uses the same 2u stabiliser as the Shifts. Its stems sit 21 mm in from each end of the cap (14 mm on a 2.75u), so print the cap stiff (resin, or FDM with the model's ribs) so the ends don't flex.
  - All stabilisers now sit the same way round. Review 11 had turned the right Space's 180° because its housing crossed the row-3/row-4 split step; with both rows split between B and N that step is gone. `gen_tkl.py` still flips any stabiliser whose cut-outs would come within 0.3 mm of the outline.
- **Layout:** the F-block's top row is M1, M2, Esc (Esc in the top-right corner of the block, next to `). Review 19 swapped M2 and Esc in the keymap only: the switches, matrix positions and copper are unchanged, so the firmware keymap sets ROW0 COL0 = M2 and ROW5 COL5 = Esc. F1–F12 sit in a 3-wide block left of the main keys on the left half.
  - **Bottom row (review 16, the user's choice):** standard ANSI modifiers on both halves, split between B and N like the Z row (Keebio's Quefrency and Sinc split there too).
    - Left: Ctrl, Win and Alt at 1.25u, then a **3.5u** Space ending at B's right edge.
    - Right: a **2.75u** Space (a stock right-Shift cap) from N's left edge, then Fn, Alt, Menu and Ctrl at 1.25u in their old places, ending where the right Shift does. The arrows don't move.
    - Fn2 is gone; its matrix position (right ROW4 COL1) stays empty, so no other key's references or nets changed.
    - Rows 3 and 4 now share one straight split edge.
  - **3D-printed spacebars (both):** no low-profile MX-stem set has a spacebar longer than 2.75u, so the left 3.5u Space is printed, and the right 2.75u Space is printed to match it. `Hardware/keycaps/solidcraft/spacebars.sc` is the parametric SolidCraft design of both (STEP and STL beside it; `gen_spacebars.py` writes its build steps). Each has an MX cross stem in the middle and stabiliser stems at ±12 mm (both sit on the boards' 2u low-profile stabiliser). They are low profile to match the set's LPF caps: 4.6 mm tall (FKcaps' figure for LPF), 18.3 mm deep (Keebio's footprint), with 0.8 mm rounded top edges. The cross slot is 4.15 × 1.40 mm, 2.15 mm deep (review 25; rev10-2 2.45, before that 3.2), for the PG1353 stem (4.00 × 1.30 mm arms; its top 3.30 mm above the housing, 6.40 above the plate per Kailh's drawing): with the stem home in the socket the rim sits 4.25 mm above the plate. Over the stabilisers the rim's back wall comes down on the housings' 0.6 mm flanges: at 2.45 deep it touched them at 3.35 mm travel, inside the switch's 3.2 ± 0.25; at 2.15 the rim is 0.80 mm above the plate at the longest bottom-out (3.45 mm), 0.20 mm over the flanges (first touch at 3.65 mm; any low-profile MX cap on these stabilisers needs its rim ≥ 4.05 mm above the plate at rest). At 3.2 mm deep the rim reached the case's top face. Before printing, measure a cap from the set (its rim height above the plate at rest) and adjust `cap_h`, `gap`, `cross_depth` and `stem_drop` to match; the ±12 mm posts use the switch's numbers (stem top 6.40 above the plate), unchecked against the stabiliser's slider (no drawing): test-fit a printed cap on a fitted stabiliser too (rev10-6); the ribs are 0.6 mm deep (rev10-5), clear of the stem's Ø6.5 ring and of the housing at bottom-out; test-fit the cross on one switch. Resin (SLA / MSLA, or a print service) gives the cleanest stem.
  - **Keycaps:** 74 × 1u, 7 × 1.25u, 2 × 1.5u, 1 × 1.75u, 1 × 2u, 2 × 2.25u, 1 × 2.75u (right Shift) and the two printed spacebars, 3.5u and 2.75u (90). The set's only 2.75u cap is probably a blank space bar (it is laid out for the Quefrency / Sinc LM's split space; rev10-6), so the right Shift may get a blank cap. An LPF Shine 110 set (93 × 1u, 8 × 1.25u, 2 × 1.5u, 2 × 1.75u, 1 × 2u, 3 × 2.25u, 1 × 2.75u) covers every cap that isn't printed. Use a uniform profile: the F-block stacks five rows of 1u caps, which sculpted rows would turn into a sawtooth.
- **Matrix:** 6 × 8 per half (`ROW5` = IO34). Generated from the netlist by `review_tkl.py`:

| left | COL0 | COL1 | COL2 | COL3 | COL4 | COL5 | COL6 | COL7 |
|---|---|---|---|---|---|---|---|---|
| ROW0 | M2 | ` | 1 | 2 | 3 | 4 | 5 | 6 |
| ROW1 | F5 | F9 | Tab | Q | W | E | R | T |
| ROW2 | F6 | F10 | Caps | A | S | D | F | G |
| ROW3 | F7 | F11 | Shift | Z | X | C | V | B |
| ROW4 | F8 | F12 | Ctrl | Win | Alt | Space | | |
| ROW5 | M1 | F1 | F2 | F3 | F4 | Esc | | |

| right | COL0 | COL1 | COL2 | COL3 | COL4 | COL5 | COL6 | COL7 |
|---|---|---|---|---|---|---|---|---|
| ROW0 | 7 | 8 | 9 | 0 | - | = | Bksp | PrtSc |
| ROW1 | Y | U | I | O | P | [ | ] | \ |
| ROW2 | H | J | K | L | ; | ' | Enter | Del |
| ROW3 | N | M | , | . | / | Shift | ↑ | |
| ROW4 | Space | — | Fn | Alt | Menu | Ctrl | ← | ↓ |
| ROW5 | Ins | ScrLk | Home | End | Pause | PgUp | PgDn | → |

## Core bar

The circuit is review 12's core bar with the split-TKL power changes. Every part is on the back: single-sided assembly.

**Part order, from the half's inside (split) edge outwards, the same on both halves:**
1. link USB-C J102;
2. main USB-C J101;
3. the ESP32-S3-MINI-1 module (review 26), with its antenna on the top edge and a copper keep-out;
4. charger, LDO, LED switch and the LED-rail boost;
5. status LEDs;
6. power switch SW101.

The battery lies outside the bar, towards the outer edge.

**USB-C input protection, on both ports:**
- The chain is TVS (**SMF12A**, rev10-8; was SMF5.0A) → **TPS25200 eFuse** (20 V input, 5.25–5.55 V output clamp; current limit 1.2 A on the main port (R117 82 kΩ), 0.97 A on the link port (R118 100 kΩ)) → diode → VBUS. The main port's diode is a Schottky (D103). The link port's is an **LM66100 ideal diode (U111)**, so a half powered over the link cable can charge.
  - **The input TVS (rev10-8): SMF12A** (Littelfuse, LCSC C207255, the same SOD-123FL footprint; VR 12 V, VBR 13.3–14.7 V, 19.9 V clamp at 10.1 A, under the eFuse's 20 V IN rating). The SMF5.0A (VBR 6.4–7.0 V) would have conducted on any supply above ~7 V (a faulty charger, a fixed 9 / 12 V adapter) and burnt, shorting the port, where the eFuse alone blocks up to 20 V; it also leaked up to 400 µA at 5 V. A TVS on the eFuse's output can't help the fast-step case below: any part with a ≥ 5.55 V standoff clamps at ≥ 6.4 V, above the 6 V maximum of U109 / U111 / U103.
  - **What the clamp covers (rev10-4, restated rev10-11): slow faults only; a fast step while running is an accepted risk.**
    - TI's datasheet (SLVSCJ0F): a step above ~7.6 V passes to VOUT until the switch turns off (Fig. 8-3: ~8.4 V peak with 5–10 µF, still ~6 V at 47 µF). The switch then only stops more current: it can't pull VOUT down, which decays through the load for tens to hundreds of µs (Fig. 8-7); on a fast ramp VOUT follows VIN up to OVLO, 6.8–8.45 V, 0.6 µs turn-off (Fig. 8-9).
    - The capacitance it charges is more than C101: during a rise D103 and D101 conduct, so C101, C102, C103 and C114 make ~13 µF at bias with RGB off (peak ~7–8 V), ~25–30 µF with RGB on (U112 passes through to C115 and the VCC_RGB caps; ~6.5 V). LINK_VBUS has C112 (100 nF).
    - Exposed above their absolute maximum: U109, U111 and U103 TPS2051B (6 V), XC6220 (6.5 V); TPS61023 and TP4054 (7 V) only at the top of the range.
    - Why it is accepted: the boards are Rd-only sinks that never negotiate PD, so a compliant source holds VBUS ≤ 5.5 V, and PD voltage changes are slew-limited (vSrcSlewPos 30 mV/µs). A wrong adapter (up to 20 V DC) plugged in is fully blocked: the eFuse is still in its ms start-up and OVLO acts first. What's left is a supply that jumps to > 7 V within microseconds while the board runs (a faulty charger).
    - No TVS and no capacitance that fits the layout gets the peak under 5.8 V. A real fix is a nanosecond-class OVP switch with OVLO ≤ ~5.8 V ahead of or replacing U107 / U108: new footprints on four ports and re-routed bars, not justified for this residual risk. Unverified: whether the clamp keeps up with a 30 mV/µs ramp (the datasheet shows ~10 V/s clamped, ~1 V/µs not); a bench step on a programmable supply would settle it.
    - U109 sits up to the clamp's 5.55 V, above its 5.5 V recommended (not absolute) maximum. (Since review 26 the module sees VBUS only through the R126 / R127 divider: 3.5 V at 5.55 V.)
- The ESD protection is USBLC6-2SC6 on both data pairs. Both ports have 5.1 kΩ CC pull-downs.
- **The link port is not a USB-C source (review 22 pass 1).** With main USB in, U109 puts 5 V on the link port's VBUS straight away (through D106, up to U109's 0.7–1.3 A limit) without waiting to see a sink, and the port shows Rd like a device. Plug **only the other half** into it: a phone, laptop or charger there gets its own VBUS back-driven. The top plate is labelled `USB` and `LINK` above the ports (debossed 0.3 mm in the printed top face).
- **Receptacles (review 21):** SHOU HAN **TYPE-C 16P CB1.6 073** (LCSC C2906290), a **mid-mount** USB 2.0 part that sinks 1.6 mm into a 9.24 × 6.70 mm cut-out in the top edge (the bar masters; the halves have 9.54 × 6.0 mm slots since review 23's flush ports): the plug's centre is level with the PCB's underside and the part reaches only 1.56 mm below the board (the top-mount part reached 3.4 mm); its other face (1.60 mm below the pads) ends flush with the switch side. **Fit on 1.6 mm FR4 (checked against the maker's drawing):** the drawing's land pattern is labelled "THICKNESS 0.80MM" only because its four shell legs are 0.70 mm long, so on a 0.8 mm board they end flush with the far side. On our 1.6 mm board they reach 0.70 mm into the 1.6 mm plated slots and don't come through. That is fine for JLC's reflow assembly: the paste on the slot rings wets the legs and the barrel from the pad side, and nothing has to be hand-soldered from the switch side. The slots (0.6 × 1.8 and 0.6 × 0.8 mm) and the cut-out are the drawing's own, and the sink depth (1.60 mm, the "CB1.6" in the name) matches the board, so the body neither sticks out of the switch side nor floats. Its SMD pads start 0.3 mm behind the cut-out, the boards' copper-to-edge minimum, so the outline's routing tolerance can't expose them (the maker's land starts at the cut-out; the pin tails still sit on 0.8 mm of pad). Each port has a fixed, locked fan-out (`tools/tkl/eco_usbc_mid.py`): the duplicated D+ pads joined by a U behind the pads, the D− pads by two vias and a top-side bridge, D+ straight down the ESD array's centre channel, the far VBUS pad and the far CC pad crossing on the top layer.
- The TVS diodes (SMF12A) start conducting at 13.3 V (VBR minimum; rev10-8, was 6.4 V with the SMF5.0A). The eFuse input capacitors C110 and C111 are rated 50 V.

**Link port J102:** UART over D+/D−. A half with main USB also feeds 5 V into the link cable through U109 (TPS2051B), so one cable powers and charges both halves. Use any C-to-C cable that has USB 2.0 data wires.
- **Voltage over the link:**
  - Path: host 5 V → U107 eFuse → U109 (on USB_VBUS, before D103) → **D106** Schottky → cable → U108 eFuse → **U111** → VBUS of the far half.
  - With a Schottky in U111's place, the far half saw ~4.1 V. That is below the TP4054's 4.25 V minimum, so it could not charge.
  - The LM66100 drops ~0.05 V at 0.5 A (79 mΩ) instead of ~0.35 V.
  - The far half's VBUS is the host voltage minus about 0.55 V (U107, U109, D106, cable, U108, U111), plus ~50–80 mV of board copper on the two halves' link chains (rev10-3: J101 → U107 → U109 → D106 → J102 on the sending half ~46 mΩ, J102 → U108 → U111 → the charger on the receiving one ~90–125 mΩ). From a 5.0 V port that is ~4.45 V, enough to charge at 300 mA. The TP4054 needs 4.25 V, so the host must supply **about 4.8 V or more** at the receptacle. Most ports and chargers give 5.0–5.1 V; a weak port at the USB 2.0 minimum of 4.75 V leaves the far half at ~4.2 V, where it runs but charges slowly or not at all.
  - **Current:** charging both halves from one cable takes about 2 × 300 mA plus both MCUs (≥ 0.65 A with RGB off), and the far half's RGB also runs through the link. That exceeds a USB 2.0 port's 500 mA, and U109 limits the link at 0.7 A minimum. Use a USB 3 port (900 mA) or a charger for link charging, or charge each half from its own port. Keep RGB off while charging over the link.
  - Its CE pin is tied to VOUT (VBUS), the datasheet's always-on reverse-blocking connection. It conducts when LINK_VBUS is 80–250 mV above VBUS and turns off when VBUS rises to within 0–80 mV of LINK_VBUS or above it, so it blocks reverse current. With USB on both halves and the cable in, the two hosts may share the load through it; D103 and D106 still keep current out of either host.
- **No back-feed into a host:** D103 and D106 stay Schottky, so neither half can push current back into a USB host or into the link cable's source side.

**Power path:**
- **Battery and switch:**
  - J103 (BAT− / BAT+ solder pads, turned 90° in review 9: BAT+ on top, BAT− 3 mm below) connects to **BAT_RAW**. Since review 23 there is no mounting hole between J103 and the battery zone on the left; on the right H2 sits in the strip next to the zone.
  - **SW101** (C&K PCM12SMTR) only switches the gate of **Q103**, an AO3401A P-FET. Q103's source is on BAT_RAW and its drain is on **VBAT**.
  - **ON** pulls the gate to GND (pins 1–2, slider towards pin 1, marked "ON >" on the back silk). **OFF** ties the gate to BAT_RAW (pins 2–3). R121 (10 MΩ) holds the gate high between positions.
  - The switch carries microamps, not the battery current.
- **Charging:**
  - **U102 TP4054** charges BAT_RAW from VBUS at **300 mA** (R104 3.3 kΩ) up to 4.2 V, **with the switch on or off**. LED103 lights while it charges. No charge-temperature cut-off: the TP4054 has no thermistor input; the ≤ 0.7C rate, the charger's thermal regulation and the required protected cell cover it (rev10-11).
  - Use a protected cell of at least **~450 mAh**, so the 300 mA charge stays at or below ~0.7C (review 22 pass 1; the recommended 402070–402080 cells are 450–600 mAh). Review 21: the cell sits in a **91.3 × 20.8 mm pocket** (21.5 until review 23's battery wall) cut out of each half's top edge beside the bar, on the case's bottom plate (the review-20 1 mm raised edge is gone: the top edge is straight). Review 22: the pocket was an internal cut-out, closed on the outer side by a strip of the PCB (1.0 mm in review 23); review 25 (the user's request) opened it to the top edge again: the printed case's 2.0 mm wall holds the cell. Order a cell of the common **20 mm-wide** family (specified up to 20.5 mm wide), **≤ 89 mm long and ≤ 4 mm thick overall, protection board and tabs included**, e.g. a 4.0 × 20 × 70–80 mm pouch (size codes like 402070–402080). That leaves only 0.15 mm each side for a 20.5 mm cell: **20.5 mm is a hard maximum**, so measure the cell (a wider pocket needs the COL1/2/4 runs below it re-routed). Check the listing's maximum dimensions; cells with JST plugs 23–35 mm wide still don't fit.
  - Solder red to **BAT+** (square pad, marked "+") and black to **BAT−**. Check the cell's lead polarity with a meter before soldering the second lead: nothing protects against a reversed cell (U102's BAT pin is rated −0.3 V, and Q103's body diode doesn't block it; rev10-11). The leads run in the case's channel and solder to J103's **back** pads from below, before the bottom part goes on (`Hardware/case/README.md`, Battery leads).
  - Over the link cable a half sees ~4.45 V from a 5.0 V host (U111 ideal diode), so it charges normally. It needs ~4.8 V or more at the host, and more than a USB 2.0 port's 500 mA when both halves charge (see Link port).
- **Regulator supply (LDO_IN):**
  - With USB present, D101 feeds the regulator and Q102 is off. Without USB, Q102 connects VBAT.
  - **U110 XC6220** makes 3.3 V, with 10 µF in and out.
  - USB power cannot reach VBAT or the battery other than through the charger.
- **Battery sense:** divider R106 510 kΩ + R107 510 kΩ / R108 2 MΩ, from **VBAT** into IO1 (ADC1_CH0), with C120 100 nF at the pin (review 26). 2.78 V at 4.20 V, inside the S3's accurate 12 dB range (0–2900 mV; R106 was 300 kΩ, 2.99 V, until design review 1). With the switch off it draws nothing and back-feeds no current into the unpowered module. It reads 0 V while switched off on USB.
- **Battery drain with the switch OFF:** ~6–10 µA (TP4054 sleep current), about 0.1 Ah per year.

**Key LEDs, VCC_RGB:**
- **Supply (review 9): U112 TPS61023 boost** turns LDO_IN (USB through the eFuse, D103 and D101, ~3.9–4.6 V depending on load, or the battery through Q102) into **VBOOST = 4.30 V**.
  - Set by R122 510 kΩ / R123 82 kΩ (VREF 0.595 V): 4.12–4.48 V over the reference's ±2.5 % and 1 % resistors. Either end keeps the LEDs in spec, and the level shifter U113 runs anywhere from 1.6 to 5.5 V.
  - Above ~4.34 V in it stops switching and passes its input straight through (high-side FET fully on). On USB, LDO_IN sits two Schottky drops below VBUS: ~4.6 V at light load, ~3.9–4.4 V under LED and charge current (the Schottkys are 0.6 V max at 1 A; rev10-4). So VBOOST is ~4.3–4.6 V on USB (passed through at light load, regulated at 4.3 V under load; review 22 pass 1).
  - Parts: L101 1 µH (1008, Sunlord WPN252012E1R0MT, C370610 since review 26: the H-series C98348 was out of stock at LCSC and JLC; 3.5 A rms, 4.5 A saturation typical, 5 A max (was 3 A / 4.2 A): above the ~3.2 A worst-case peak at U103's 1.3 A limit from a 3.0 V cell), C114 10 µF in, C115 22 µF 25 V out, C116 330 pF feed-forward across R122 (~1 kHz zero; the LED rail adds ~20 µF behind U103).
  - Layout: C115 sits on U112's VOUT/GND pins; the switch node runs under the part into L101. The cell is on the bar's back, at bar (16.5, 19.5) left / (78.5, 19.5) right, ≥ 20 mm from the module.
- **Switching:** **U103 TPS2051B** (current limit 0.7–1.3 A) switches **VBOOST** onto VCC_RGB. U112 and U103 share EN = IO4 (POWER_PIN) with R109 100 kΩ pull-down, so the LEDs stay off until firmware enables them. Off, U112 disconnects its output from its input (0.1 µA), so the divider draws nothing.
- **Hardware requirement met:** every LED stays inside the SK6812MINI-E's 3.7–5.5 V **down to the cell's protection cut-off** (~2.75–3.0 V on many cells; the common DW01A-type protection trips at 2.4 ± 0.1 V, where L101's peak is ~3.6–3.8 A at U103's 1.3 A limit, still under its 4.5 A typical saturation, 4.2 A for the review-25 part; rev10-4). The boost holds 4.12 V minimum; U103 (~0.1 V at 0.5 A) and the worst track drop (see Verification) leave the farthest LED above 3.9 V.
- **Cost of the boost:** for the same light the battery supplies ~1.23× the LED current, averaged over a discharge (4.30 V out, ~92 % efficiency, pass-through near full charge). With RGB off it costs ~0.1 µA.
- **Battery life, first order** (a conservative 350 mAh cell, 315 mAh usable per half; the recommended 450–600 mAh cells run proportionally longer; 46 LEDs at ~1 mA idle + 35 mA full white each):

  | RGB | without a boost | with the 4.3 V boost |
  |---|---|---|
  | off, the module idling in modem-sleep (review 26, below) | ~15–30 mA: ~10–20 h on 315 mAh | the same |
  | off, with automatic light-sleep between BLE events (if the firmware does it) | ~1–3 mA: ~4–13 days | the same |
  | on, all dark (46 mA) | 6.8 h | 5.6 h |
  | 5 % white | 2.5 h | 2.0 h |
  | 10 % white | 1.5 h | 1.2 h |
  | 25 % white (the firmware cap) | 0.7 h | 0.6 h |

  - **RGB-off figures (review 26, the ESP32-S3):** Espressif's datasheet (v1.7 §6.4): modem-sleep with the CPUs idle 13–22 mA at 40–80 MHz (27–33 mA at 160–240 MHz), light-sleep 0.24 mA, deep-sleep 8 µA; Bluetooth LE RX 93 mA and TX ~100–130 mA while the radio is on. RMK's low-power matrix scan is documented for nRF and RP2040 only, so until the firmware puts the S3 into light-sleep between BLE events, plan on **~15–30 mA per half, about a day on the recommended 450–600 mAh cells** (the nRF52840 design ran ~1 month central / ~6 months peripheral). Measure a half's battery current (USB power meter on the cell leads, switch on) before relying on any figure. The static floor with the switch on and the module in deep-sleep is ~30–60 µA (TP4054 sleep, XC6220, D101 leakage, the divider, the S3's 8 µA).

  The "off" rows leave out D101's reverse leakage: on battery it sits ~3.7 V reverse-biased (LDO_IN → VBUS → R103), and a 1 A Schottky leaks ~5–20 µA at room to warm temperature, up to ~10–15 % of a peripheral's idle budget (review 14).

- **On USB:** the LEDs run from USB through D101 and U112, at ~4.3–4.6 V. USB has to share its 500 mA between the LEDs and the 300 mA charge, so cap RGB brightness in firmware (~135 mA total on a USB 2.0 port; see Firmware notes). **While charging from any port, keep RGB at ~10 % or below:** at the 25 % cap D103 carries ~0.5 A for the boost plus ~0.3 A for the charger, within its 1 A rating but ~0.35–0.4 W in a SOD-123 (review 14).
- **Power-path copper (review 10):** VBAT, LDO_IN and VBOOST run at 0.6–0.8 mm, with 0.32–0.45 mm necks only where the bar is full (the longest: left VBAT 15.6 mm at 0.32 mm on F.Cu beside the module, LDO_IN ~6 mm, a 4.3 mm VBOOST run at 0.45 mm under U103 where a key-side VCC_RGB via passes, and two left-bar VBOOST runs into U103 of 2.3 and 1.8 mm at 0.32 mm between GND vias). The LDO_IN vias sit beside L101 / C114, not in their pads. At the firmware cap (U103 ≤ 0.5 A) the boost draws ≤ 0.8 A from a near-empty cell, well inside those necks. Full white with no cap (~1.3 A out, ~2 A in at 3.0 V) would warm the necks ~20–30 °C.
  - **VBUS and LINK_SRC necks (rev10-3, `eco_widen_power.py`):** the left bar's VBUS from D103 / U111 to D101 ran 23 mm at 0.25 mm; widened where the clearance allows, 6.5 mm stays at 0.25 and 9.1 mm is 0.3 mm (the right bar: 0.9 mm at 0.25). LINK_SRC (U109 → D106, up to U109's 0.7–1.3 A limit) keeps 2.3 mm (left) / 5.5 mm (right) at 0.25 mm. At the firmware cap (~0.8 A through D103) that is ~+8 °C; the main power hops each use one 0.3 mm via (good for ~1–1.5 A).
  - The VBUS TVS diodes' GND pads (D104.2, D105.2) join the pour solidly (rev10-3, `eco_tvs_gnd.py`; they had thermal spokes only).
- **Why not straight from VBAT:** the charger would never finish with RGB on, because the TP4054 ends the charge at C/10 of its *own* output current, LED load included. And with the switch off on USB, the LEDs would be dead while the module still drove their data line.
- **Level shifter (review 23):** the key LEDs (SK6812MINI-E) want a data high of 0.7 × VDD, 2.9–3.1 V on the 4.12–4.48 V rail, more than 3.3 V logic reliably gives. U113, a TI **SN74LV1T34DBVR** single-supply translating buffer (SOT-23-5, LCSC C100024) on VCC_RGB, takes RGB_DIN (IO5; P0.20 on the nRF) (its input switches at about 2.0 V even with a 5 V supply, and tolerates 5.5 V) and drives the chain at VCC_RGB level through R116 330 Ω. C109 decouples it. Until review 23 a WS2812B-B-V6 pixel (LED102, input threshold 0.55 × VDD) did that job: a common hobby shortcut, but it cost ~1 mA dark, a 1.57 mm tall 5050 under the board and a pixel the firmware had to skip. U113 keeps LED102's schematic place and pin roles (`eco_led102_sch.py`, `eco_led102_buffer.py`); the net that leaves it is still called LED102_DOUT.

**Status LEDs:** two red side-view **LTST-S270KRKT** LEDs shining out of the top edge. LED101 is the status LED (IO6); LED103 is the charging LED. Their light shows through the clear printed case (no edge windows).

**Antenna:** the ESP32-S3-MINI-1's PCB antenna fills the module's top 5.05 mm (Espressif datasheet v1.7, fig. 11-1), at the board's top edge: the module's top end sits 0.15 mm inside the half's edge (bar y 19.85 against the half's 19.7; in the bar master, a routing board only, it stands 0.15 mm past the bar's own edge at 20.0; module 15.4 × 20.5 mm, x centred where the E73 was). The ANTENNA rule area keeps tracks, vias and pour off both layers over the antenna plus 0.5 mm either side, from past the board edge down to y 25.2, 0.25 mm past the antenna's boundary and 0.05 mm short of the top row of GND pads; the footprint's own keep-out (Espressif's library) covers the antenna outline. ANTENNA_SIDE (design review 1, `eco_ant_side.py`) keeps the ground pour a further 2 mm back on the outer side (left half east, right half west); on the inner side the pour beside the antenna is the only link between the two halves of the bar's ground, so it stays, behind the UART RX track (left, 1.9 mm out) and the battery divider (right, R106 / R107 about 1 mm out, high-impedance and quiet). Espressif prefers the antenna overhanging the board edge or a cut-out under it; here the board continues 0.15 mm past it and the printed case (plastic, RF-transparent) closes over it. Keep metal away: Espressif asks for ~15 mm of clearance round the antenna. The main USB-C receptacle J101 is 3.5 mm from the module's side on both halves (it was 4.9 mm from the E73's), the magnets ~34 mm (the module's edge to the magnet's inner face), the nearest steel screw ~41 mm (left H2; right ~60 mm): check each half's RSSI or range with and without a cable plugged in.

**Under the module (review 26):** B.Cu inside the module's pad ring is ground only (rule area S3_UNDER: no tracks), with eight stitching vias; the two bottom corner GND pads, boxed in by signal pads, join it with a short diagonal stub. Signals leave the side pads straight outwards (0.4 mm pads at 0.85 mm pitch leave no room for a track between them) and cross under the module on F.Cu where they must.

**Test pads:** four pads on the **top** side, labelled 3V3 / TX / RX / GND (TP101–TP104, 2.8 mm grid; the SWD pads of the nRF design): the S3's UART0 (IO43 / IO44) for logs and a fallback ROM-bootloader download. On the right half they lie within the module's outline, on the other face, 1.8 mm lower since review 26 (clear of the antenna). Firmware goes on over the main USB-C port (see Firmware notes); the pads are covered by the upper spacer and the top plate once the case is closed.

**Reset and boot:** SW102 (RESET, the module's EN, with the R125 10 kΩ / C117 1 µF delay) and SW103 (BOOT, IO0 to GND; review 26) sit side by side on the back of the bar, 2.9 mm apart. The case's bottom part has a 1.5 mm pin hole under each (positions in the bar table below).

**Interface:** one via per net on a line 0.8 mm above the bar's bottom edge, at y = 21.2 mm from the bar's top edge. x is measured from the bar's left edge. GND joins through the pours. P0.08 is a spare GPIO (the S3's IO47; the net keeps its nRF name, as the root sheets do); VCC33 is the 3.3 V rail.

| left bar x | 31.1 | 32.2 | 33.4 | 41.0 | 42.0 | 43.0 | 44.0 | 45.0 | 48.0 | 49.0 | 50.0 | 51.0 | 58.7 | 59.5 | 60.3 | 61.1 | 61.9 | 62.7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| net | VCC33 | RGB_OUT | VCC_RGB | ROW0 | ROW1 | ROW2 | ROW3 | COL1 | ROW5 | COL7 | P0.08 | COL6 | COL5 | COL4 | COL3 | ROW4 | COL0 | COL2 |

| right bar x | 32.0 | 33.0 | 34.0 | 35.0 | 36.0 | 39.0 | 40.0 | 41.0 | 42.0 | 53.5 | 54.5 | 55.5 | 56.5 | 57.5 | 58.5 | 59.6 | 60.7 | 61.9 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| net | ROW0 | ROW1 | ROW2 | ROW3 | COL1 | ROW5 | COL7 | P0.08 | COL6 | COL5 | COL4 | COL3 | ROW4 | COL0 | COL2 | VCC33 | RGB_OUT | VCC_RGB |

**Part positions on the bar** (centre, mm from the bar's top-left corner):

| bar | J102 link | J101 main | U101 ESP32-S3 (y 12.65: the footprint origin, 12.8 below the module's top) | test pads | LED101 / LED103 | SW101 | J103 battery pads | SW102 reset / SW103 boot |
|---|---|---|---|---|---|---|---|---|
| left | 84.0 | 68.0 | 50.5 | x 35.6–38.4, y 3.0–5.8 | 13.0 / 16.8 | 5.7 | 7.6 (y 11.0–14.0, vertical) | 37.5 (y 17.4 / 20.3) |
| right | 8.0 | 24.0 | 41.5 | x 43.2–46.0, y 7.6–10.4 | 79.0 / 75.2 | 86.3 | 88.5 (y 11.0–14.0, vertical) | 66.0 (y 17.4 / 20.3) |

## Halves

- **Size:** left 200.43 × 119.75 mm, right 224.24 × 119.75 mm, 1.6 mm FR-4, 2 layers. Review 23 (the user's request): the edge sits **1.0 mm inside the case's faces** all round (0.7 mm along the USB-C ports, so the receptacles' front leg pads keep 0.3 mm to the edge), so the printed case's skirt encloses it and no PCB edge shows (`plates.py` PCB_RECESS); each USB-C receptacle's face is flush with the case's outer face, in a 9.54 mm slot (`eco_usb_flush.py`); the battery pocket's outer side moved 0.7 mm in (`eco_battery_wall.py`), leaving a 1.0 mm strip over it; review 25 removed that strip (the user's request): the pocket is a notch open to the top edge, 91.3 mm wide and 21.8 mm deep from the recessed edge (the case's pocket is 20.8 mm: its 2.0 mm wall in front), r 1 inner corners, and the case holds the cell (`plates.py` POCKET_R, `eco_flush_edge.py`). The rest of this item describes review 22 (sizes then 202.33 / 226.14 × 121.35 mm). Review 22: the outline is the case plates' outline, so the edge is flush with every layer: 1.3 mm beyond the review-21 key outline (200.03 / 223.84 × 118.75 mm) on the outer edges, on the half-pitch line along the split, r 2 outer corners (`eco_flush_edge.py`). The battery pocket (left x 8.0–99.3, right x 124.5–215.8 from the review-21 left edge, 21.5 mm deep, r 1 corners) is an internal cut-out. Each USB-C receptacle sits in a 9.24 × 6.70 mm cut-out behind a 12.8 mm wide, 1.3 mm deep mouth in the edge, the width of the plates' USB notches. Review 16 moved only the bottom-row split, so the widths are those of the two halves' widest rows.
- **Split edge:** follows the key-cell boundaries, on the half-pitch line (9.525 mm from the key centres), 1.0 mm inside the case's split face since review 23 (flush in review 22, 1 mm inside before). Cased halves butt case to case with the grid unbroken (bare PCBs stand 2 mm apart), and the steps stop the halves sliding.
- **Mounting holes:** **5 per half** (review 23; 6 before, 7 before review 21), plated 4.2 mm holes on GND (`MountingHole_M2.5_SMTSO`, the footprint's name from review 22): an M2.5 countersunk screw comes down through each from the case's top part into a hex nut in the bottom part. Positions below are in mm from the review-21 outline's left and top edges; add (0.3, 0.3) on the left half and (0.0, 0.3) on the right for the current board edges (review 23; the top edge runs 0.3 mm further out along the USB-C lobes).
  - **Symmetric pattern (review 23, the user's request; `eco_fasteners_sym.py`):** the two outer key blocks (the left F-block, the right nav cluster), their 0.25u gaps and the battery pockets mirror each other about the keyboard's centre line, so every hole but H4 has an exact mirror partner about that line on the other half, and the same role and name on both halves (picture: `Hardware/case/print/preview-fasteners.png`):

    | Hole | Role | Left | Right | Seen with keycaps on |
    |---|---|---|---|---|
    | H1 | top outer corner, in the top strip | (4.0, 11.0) | (219.8, 11.0) | yes |
    | H2 | top strip, at the battery pocket's inner end | (103.1, 11.0) | (120.7, 11.0) | yes |
    | H5 | 0.25u gap beside the outer block, upper | (61.0, 51.6) | (162.8, 51.6) | yes (between keycaps) |
    | H3 | 0.25u gap beside the outer block, lower | (61.0, 97.0) | (162.8, 97.0) | yes (between keycaps) |
    | H4 | bottom split corner | (195.0, 116.0) | (21.7, 116.0), not mirrored (review 25) | partly: 1.1 mm of the head shows in front of the space bar (rev10-5) |

    H1 and H2 sit on one line, 12.3 mm below the top face; H1 is 5.3 mm and H4 4.05 mm from their nearest faces; H3 and H5 form a column in each gap, 0.5 mm toward the main block from the gap's centre line (the gap's centre is blocked by the F-block keys' parts at those heights on the left).
  - **Where a screw can go:** the rows are staggered, so most key junctions have a switch cut-out's flat side 2.5 mm away: no room for a Ø5.0 countersunk head. What's left: the top strip (where the bar's parts allow), the two 0.25u gaps, the empty cells and the space under long keycaps, each also clear of the parts under the board (the nut recess) and of the copper (the keep-out). Maps: `tools/tkl/plates/hole_sites.py` (green: clear today; yellow: clear only if tracks move). The halves' top split corners (the USB power path on both bars) have no site on the right, so neither half has a hole there (left H5 was there until the symmetric pattern).
  - Every site keeps: no track or via within 3.0 mm (the keep-out is 2.75); the countersunk head ≥ 2.8 mm of top plate to the next switch cut-out (right H4 2.47 mm, to the space bar's stabiliser cut-out);
  - **H4 (rev10-5):** both 1.25 mm lower than in review 23, so the right one clears the Choc V2 stabiliser's 6.5 × 9.5 mm PCB cut-out (pad 0.6 mm from it at the mirror site; ~1.5 mm at review 25's site, below). No mirror pair fits wholly under both space bars (`hole_sites.py` with the new cut-outs, tracks moved or not): under the right one the stabiliser cut-out and the switch leave no room, so the head now reaches 1.1 mm past the space bar's front edge; the nut recess ≥ 0.86 mm from the parts under the board and ≥ 0.8 mm inside the case face.
  - **Right H4 off the pattern (review 25):** at its mirror site (28.8, 116.0) the head sat 0.68 mm under the flange of the right Space stabiliser's left housing (the Choc V2 model: the flange reaches 5.96 mm in front of the stem line), so the screw, fitted last, could not go in. No mirror pair clears both halves (the left half's sites mirrored never meet the right ones), so only the right H4 moved, 7.05 mm toward the split on the same line, to (21.7, 116.0) (KiCad (42.76, 136.0)): head 0.85 mm from the flange (`check_stab_fit.py … board_facts.json` checks every screw head against the stabilisers), 2.47 mm of plate to the cut-out, the same 1.1 mm showing in front of the space bar. `eco_fasteners_sym.py` sets it; `preview_fasteners.py` draws both H4 mirror sites hollow.
  - **Every hole has a copper keep-out** (no tracks or vias; GND pour allowed): 2.75 mm radius (review 11, `hole_keepouts.py`; `eco_holes_pulldown.py BOARD L|R keepouts` moves them with the holes). So no signal runs under the case's bosses round the screw.
  - **Review 21:** the hole between the USB-C ports (left (177.3, 4.5), right (27.8, 4.5), new in review 9) is gone: the mid-mount receptacles' shell legs, 5.62 mm either side of each port centre, leave no room for a screw head.
  - The strip holes take the USB-C plug force and hold the battery's two ends (H1 at the outer end, H2 at the inner end). No hole sits under a stabiliser.
- **Bar parts,** x from the half's review-21 left edge (since review 23 the board edge sits 0.3 mm further out on the outer side, on it on the split side, and 0.3 mm further up; 0.6 along the USB-C lobes):

  | half | J102 link | J101 main | U101 ESP32-S3 | LED101 / LED103 | SW101 | J103 (y 12.5) |
  |---|---|---|---|---|---|---|
  | left | 185.3 | 169.3 | 151.8 | 114.3 / 118.1 | 107.0 | 108.9 |
  | right | 19.5 | 35.5 | 53.0 | 90.5 / 86.7 | 97.8 | 100.0 |

- **Case (review 23):** a 7.4 mm printed case in two parts per half, the PCB recessed inside the top part's skirt, built from these boards (`Hardware/case/README.md`). For another case, the constraints are:
  - **Split edge:** the PCB edge is 1.0 mm inside the half-pitch line (review 23); nothing on the split side may go past it.
  - **Edge openings (review 23):** the mid-mount USB-C receptacles stand 0.7 mm past the recessed PCB edge, their faces flush with the case's outer face, each in a 9.54 mm slot (plug centre 1.58 mm below the PCB's top face; the overmold stays outside the case); SW101's lever ends 0.35–0.48 mm inside the case face, past the PCB edge; the two side LEDs face the top edge.
  - **Under the board:** the **ESP32-S3-MINI-1 reaches 2.4 ± 0.15 mm** plus solder (review 26; the E73 was 3.0 ± 0.1 and needed a window in the case floor), SW102 / SW103 0.74 mm (TS2306A), the SK6812MINI-E 1.79 mm, the Choc pins 1.4 ± 0.2 mm plus solder, the centre posts 1.70 mm. SW102 and SW103 each need a pin hole.
  - **Plate:** 1.2 mm (Choc clip thickness), top face 2.2 mm above the PCB; cut-outs on `Eco2.User`.
  - **Joining (rev10-12):** three 10 × 2 × 2 mm magnets per half in the bottom part's split face hold joined halves together (`Hardware/case/README.md`, Magnets).
  - Keep other magnets and metal away from the antenna, at the top edge above the module (see the bar's antenna note).

## Firmware notes (RMK, ESP32-S3)

**Not written yet.** There is no RMK project (`keyboard.toml`, `vial.json`, keymap) for this hardware in the repo; `Firmware/` holds the original zx66's configurations (submodules) for reference only. The notes below are the hardware facts a port needs, checked against the netlists (review 26). Review 26 (the user's choice) replaced the E73 (nRF52840) with an **ESP32-S3-MINI-1-N8** for RMK: the nRF modules low enough for the 7.4 mm case were out of stock, and the S3 has native USB (wired HID) and Bluetooth LE, both of which RMK supports on the ESP32-S3, BLE split included (RMK's wired serial split is a separate build whose central reaches the computer over USB only).

**Pin map**, the same on both halves (U101 ESP32-S3-MINI-1-N8; pad = module pad number):

| signal | GPIO (pad) | | signal | GPIO (pad) |
|---|---|---|---|---|
| COL0 | IO13 (17) | | ROW0 | IO38 (34) |
| COL1 | IO48 (30) | | ROW1 | IO37 (33) |
| COL2 | IO12 (16) | | ROW2 | IO36 (32) |
| COL3 | IO15 (19) | | ROW3 | IO35 (31) |
| COL4 | IO16 (20) | | ROW4 | IO14 (18) |
| COL5 | IO17 (21) | | ROW5 | IO34 (29) |
| COL6 | IO26 (26) | | RGB data (U113) | IO5 (9) |
| COL7 | IO33 (28) | | RGB power enable (U103 + U112 EN) | IO4 (8) |
| status LED101 (active high) | IO6 (10) | | link UART TX / RX | IO7 (11) / IO8 (12) |
| battery sense | IO1 (5), ADC1_CH0 | | USB detect (main port) | IO2 (6) |
| USB D− / D+ | IO19 (23) / IO20 (24) | | BOOT button SW103 | IO0 (4) |
| UART0 TX / RX (test pads TP102 / TP103) | IO43 (39) / IO44 (40) | | spare (interface via "P0.08") | IO47 (27) |

Unconnected: IO3, IO45, IO46 (strapping pins, left to their defaults: IO45's pull-down gives the 3.3 V flash supply, IO46's sets the boot messages and download mode with IO0; IO3, floating, only picks the JTAG source if that eFuse is burned), IO9, IO10, IO11, IO18, IO21, IO39–IO42.

The matrix GPIOs look scattered because they follow the bar's interface vias (review 26, `eco_s3_pins.py`): going round the module's pads from the left column's bottom along the bottom row, the nets come in the order of the vias below them, so no two escapes cross under the module. EN (pad 45) is the RESET net.

**Settings and hardware facts:**
- **Module variant:** the **N8** (8 MB flash, no PSRAM). On the N4R2, IO26 (COL6) is wired to the in-package PSRAM. IO33–IO37 are free on every MINI-1 (only the octal-PSRAM chips use them).
- **Matrix:** `col2row`, 6 rows × 8 columns per half; offset the right half's columns by 8 in the layout.
  - The left half uses 44 of its 48 positions: ROW4 and ROW5 have no COL6/COL7.
  - The right half uses 46: ROW3 has no COL7, and ROW4 COL1 (Fn2, retired in review 16) is empty.
- **Flashing:** over the main USB-C port (the S3's own USB, IO19/IO20): hold **BOOT** (SW103), press **RESET** (SW102), release BOOT: the ROM bootloader enumerates as a USB serial/JTAG device; flash with `espflash` (`cargo run` in an RMK esp project). Both buttons sit side by side on the back, 2.9 mm apart, each under a 1.5 mm pin hole in the case's bottom part. The ROM bootloader can't be erased, so the board can't be bricked from USB; the UART0 pads (TP101 3V3, TP102 TX, TP103 RX, TP104 GND, on the top side) are for logs and a fallback only. Once RMK owns the USB port for HID, the USB-Serial-JTAG auto-download is gone: use BOOT + RESET.
- **Reset:** EN has the datasheet's RC (R125 10 kΩ to 3V3, C117 1 µF to GND); SW102 pulls EN low.
- **USB detect:** IO2 reads the main port's VBUS through R126 300 kΩ / R127 510 kΩ: 3.15 V at 5.0 V (3.46 V at 5.5 V, inside the pin's VDD + 0.3 V; 2.99 V at 4.75 V, above VIH 2.48 V). Power on the link port never makes a half look USB-powered: on a half fed over the link, D103's reverse leakage into R115 10 kΩ lifts USB_VBUS by under 0.5 V, ~0.3 V at IO2, a clean low.
- **Battery:** IO1 = ADC1_CH0 (ADC2 is shared with the radio: don't move it there). Divider R106 510 kΩ + R107 510 kΩ / R108 2 MΩ on VBAT: ratio 0.662, 2.78 V at 4.20 V, 1.99 V at 3.0 V. Read with 12 dB attenuation (accurate to 2900 mV, ±50 mV) and Espressif's eFuse calibration; C120 100 nF at the pin supplies the sampling charge (the divider's source impedance is ~675 kΩ, time constant ~68 ms: sample at most every few hundred ms). It reads 0 V with the power switch off. Check what RMK's ESP32 port offers for battery reading; a custom read is a few lines with esp-hal's ADC.
- **Wireless options (the user's question):** Bluetooth LE, Wi-Fi and ESP-NOW all use the module's one 2.4 GHz radio; the link is a firmware choice, no board change.
  - **Bluetooth LE to the host** is the plan: RMK supports it on the ESP32-S3, with no extra hardware. Latency follows the connection interval the host picks (7.5 ms minimum in the Bluetooth spec); a shorter interval costs power.
  - **A receiver dongle** (Logi Bolt style) is a USB stick plus firmware: RMK's `dongle` feature (its examples use Nordic dongles; e.g. Nordic's nRF52840 Dongle PCA10059, USB-A) keeps Bluetooth LE over the air, but the keyboard and dongle set their own interval and the host sees a USB keyboard (BIOS, no host pairing). Untested with ESP32-S3 halves. A proprietary link (ESP-NOW, like the old Unifying receivers) needs an ESP32 stick and custom firmware: RMK doesn't support it.
  - Not available on the S3: Bluetooth Classic, Thread / Zigbee. The E73 design also used Bluetooth LE (ZMK never used Nordic's proprietary 2.4 GHz protocol).
  - Battery life depends more on the firmware's sleep than on the link (see Power below).
- **Split:** BLE split (RMK supports it on the ESP32-S3), or serial split over the link cable: in RMK that is a separate build, and the central then talks to the computer over USB only.
  - **Wired link:** UART on IO7 (TX) / IO8 (RX) through 4.7 kΩ (R113/R114). A straight C-to-C cable joins D+ to D+, so the **central is TX = IO7 / RX = IO8 and the peripheral is swapped** (or swap the pins in the peripheral's config). The S3's GPIO matrix can put UART TX / RX on either pin.
  - Use **115200 baud**, no pull-down on RX (the S3's ~45 kΩ internal pull-down is harmless here, but a pull-up or none is safer). **Back-feed:** a UART TX idles high, so into a peer that is switched off ~0.3 mA flows through the two halves' R113 (or R114) into the peer's 3.3 V rail; disable the UART when no peer answers.
  - No hardware line detects the cable.
- **RGB (not built into RMK today; a custom task):**
  - **Chain:** IO5 → U113 (buffer, not a pixel) → the key LEDs: **44 pixels on the left half, 46 on the right**, serpentine (left: layout row 0 right → left starting at the split, row 1 left → right, and so on; right: row 0 left → right starting at the split, then alternating). The S3's RMT peripheral drives SK6812 timing (esp-hal `SmartLedsAdapter`).
  - **Power:** IO4 high turns on the boost U112 and the switch U103 (R109 pulls it low at reset). Keep IO5 low while the rail is off.
  - **Brightness cap (required):** at full white 46 key LEDs draw ~1.6 A, ~1 mA each even dark. U103 is rated 0.5 A continuous; a USB 2.0 port's 500 mA less the 300 mA charge leaves ~135 mA, about 8 % of full white. **Cap brightness at ~8–10 % on USB 2.0 ports and never above ~25 %** (it is also what keeps D101 / D103 inside their rating, review 25). Turn IO4 off whenever RGB is off: the ~46 mA dark draw empties a cell in hours.
- **Clock:** no 32.768 kHz crystal (the S3's XTAL_32K pins IO15/IO16 carry COL3/COL4); the RTC runs from the internal RC oscillator (ESP-IDF's default; light-sleep timing is less precise than with a crystal).
- **Low battery (review 26, design review 1):** the S3 needs 3.0–3.6 V (the nRF ran to 1.7 V). On battery the XC6220 is fed from VBAT through Q102 and drops ~0.1–0.2 V at the radio's peaks, so the 3.3 V rail falls below 3.0 V with the cell around 3.1–3.2 V, long before the cell's own protection (2.4–3.0 V): brown-out resets. The firmware should warn at ~3.5 V and put the half into deep-sleep (or stop the radio) at ~3.4 V under load (IO1 reads 2.25 V there); the power switch is the real off.
- **Power (the S3's main cost against the nRF52840):** Espressif's figures (datasheet v1.7 §6.4): modem-sleep with the CPU idle 13–22 mA at 40–80 MHz, light-sleep 0.24 mA, deep-sleep 8 µA; BLE RX 93 mA, TX ~100–130 mA while the radio is on. RMK's low-power matrix is documented for nRF and RP2040 only; if the S3 sits in modem-sleep between radio events, a half draws **~15–30 mA: roughly 15–40 hours on a 450–600 mAh cell**, against ~1 month (central) to ~6 months (peripheral) with the nRF52840. Automatic light-sleep between BLE events (ESP-IDF reaches ~1–3 mA on a connected peripheral) needs firmware support; measure a half's battery current before relying on any figure. Wake on a key press: light-sleep (0.24 mA, ~3 months on 600 mAh with the ~30–60 µA floor) wakes from any GPIO: drive the columns high, pull the rows down and wake on any row going high (the COL2ROW diodes conduct column → row). Deep-sleep (8 µA) can't wake from the matrix with this pin map: ext1 needs all the wake inputs on RTC GPIOs (IO0–IO21), and of the rows only ROW4 (IO14) is one (nor are COL1, COL6 and COL7; the interface-via order took priority, review 26), so at most row 4 could wake it; use the power switch for "off".

## PCB order checklist

- **Switches (review 21):** soldered by hand, not by JLC: fit the switch plate, push the 90 switches in (their hooks don't latch: hold the stack together and tack the corner switches first), then solder the 180 pins from the underside (1.2 mm plated holes). Solder before fitting the battery. A soldered switch is hard to replace, so test each half (with a tweezer across the old socket pads, which are still copper) before the switches go in. The hot-swap sockets, the review-15 CPL offset note and their stock problem are gone.
- **Assembly preview:** JLC rotates each part to its own library footprint, so check pin 1 and polarity of:
  - U107, U108 (TPS25200: pin 1 and thermal pad);
  - U103, U109 (TPS2051B);
  - U105, U106 (USBLC6-2SC6);
  - D104, D105 (SMF12A; fitted backwards, it shorts 5 V);
  - D101, D103, D106 (B5819W SL, cathode = pad 1);
  - U111 (LM66100, pin 1 = VIN on the LINK side);
  - U112 (TPS61023, SOT-563: pin 1 = FB dot); L101 is unpolarised;
  - Q102, Q103 (AO3401A);
  - LED101, LED103 (lens to the board edge, anode = pad 1);
  - SW101 (lever towards the top edge; since review 23 it stands past the recessed PCB edge, 0.35–0.48 mm inside the case face);
  - U113 (SOT-23-5, pin 1 = NC corner);
  - U102 (TP4054, SOT-23-5: pin 1 = CHRG) and U110 (XC6220, SOT-25: pin 1 = VIN);
  - every key LED (chamfer on the marked GND corner);
  - the key diodes (cathode to the row);
  - U101, the ESP32-S3 module (LGA: a wrong turn can't be seen after reflow). Its antenna end faces the panel's outer rail (the top rail for the left half, the bottom rail for the right), and pin 1 is the pad at the antenna end's corner: seen from the top, east on the left module, west on the right. The CPL gives the footprint origin, the centre of the pad ring, which is 2.55 mm from the body's centre towards the far end (the body runs 12.8 mm towards the antenna and 7.7 mm away). Rotations are KiCad's (left 180°, right 0°). JLC may move the part onto its own centroid in the preview: check it against the pads and the antenna end, not the numbers.
- **Order:** 2 layers, 1.6 mm, assembly on the **bottom** side only. Only the battery leads are hand-soldered.
- **Panel:** order `panel/split-tkl-panel.kicad_pcb` (Gerbers, BOM and CPL are in `panel/fab/`). It is 224.2 × 259.3 mm (the job file says 224.3 × 259.4: line widths included; review 23: the halves are 1.0 mm smaller all round than review 22's flush outline): the left half, with the right half turned 180° below it, across a 2 mm routed slot, and an assembly rail along each half's outer (top) edge: the panel's two 224 mm edges.
  - **Order remark (rev10-1):** "USB-C slot inner corners (J101/J102): mill with a 1.0 mm tool (corner radius ≤ 0.5 mm)". The receptacle shell's rear corners sit 0.3 mm inside each slot's side and 0.2 mm before its end: a 1.0 mm tool clears them by 0.2 mm, a 2.0 mm tool (r 1.0) would leave 0.1 mm of board in the way. JLC support has said internal cut-outs use 0.5 mm radius; confirm on the order.
  - **Tabs:** 6 breakaway tabs with 0.5 mm mouse bites set just inside each edge. Tab x positions 33 / 52 / 72 / 102 / 144 / 176 mm (review 16) keep every tab at least 3 mm from the parts near either facing edge (the LED caps, C6, FID3, the right Space switch).
  - **Rails (review 15):** JLC needs straight conveyor edges on a customer panel (the outer edges have the USB slots, and since review 23 SW101 and J101/J102 stand past the recessed edge). Each rail is 6 mm wide, 3 mm out from the board edge's outermost run. The bar keeps VBUS and a row of GND vias 1.0 mm inside the top edge (0.7 mm inside the review-21 edge), so the tabs sit where no copper runs. Right half: 3 tabs, at x 19.24 (19.74 until review 25), 119.5 and 131. Left half (review 22: the review-21 tongue in the pocket is gone with the open pocket): 3 tabs, x 24.0 (beside the pocket; 24.5 until review 25) and x 146 / 157 between LED103 and the antenna keep-out, on solid board (review 22 pass 2: not on the strip in front of the pocket; review 25: the pocket is an open notch again, and the tabs beside its mouth moved 0.5 mm outward, to x 24.0 (left) and 19.24 (right), 1.5 mm from its corners (`panelize.py` asserts ≥ 1.5 mm from any notch or slot side): cut the tabs with flush cutters). 1.152 mm NPTH tooling holes 5 mm from each rail end, and three 1 mm fiducials (2 mm mask opening, both sides) 3.85 mm from the outer edge, offset for orientation; the six board fiducials stay.
  - The GND pour is pulled back 1.2 mm behind every tab (no-fill rule areas), so sanding a tab stub flush exposes no copper. The panel is refilled after the tabs are cut (`panelize.py`), so the pour really stays out of those areas.
  - **What you get:** one assembled panel makes one keyboard. Extended-part loading fees are paid once per order; the setup fee once per design (×2: two outlines on the panel; rev10-10).
  - **Panel size (rev10-10):** 259.4 mm is over JLC's 250 × 250 mm for panelised assembly (both stacked halves plus the two rails along the 224 mm edges; no rail width gets that layout under 250). Design review 2: rails on the two 241 mm side edges instead (tabs on the halves' outer ends and split edges) would make it about 242 × 242 mm, inside the limit, with the USB-C receptacles and SW101 on free edges rather than beside the rails; `panelize.py` only lays rails along the 224 mm edges today. JLC's capabilities page (checked 11 Dec 2026) asks customers to weigh the manufacturing risks of oversized panels and says one slightly over may still be feasible: upload it to the quote and confirm with JLC before paying. If they refuse, order the halves as two single-board assembly jobs (each 224 × 120 mm, rails added by JLC): one more setup fee, and the loading fees per job.
  - **Before you pay:** set "different designs" to 2 if JLC asks (two outlines on one panel). JLC assembles at least 2 panels, so the smallest order is 2 keyboards.
  - **Bottom-side rotations:** `jlc_fab.py` writes KiCad's angles unchanged. JLC has changed its bottom-side convention more than once (KiBot and Bouni's plugin use 180° − θ). If every polarised bottom part shows flipped in the preview, regenerate the CPL with (180 − θ) mod 360 on the Bottom rows; otherwise fix single parts.
  - **After depanelling** (snap or cut the tabs): sand every tab stub flush. The edge sits 1.0 mm inside the case's skirt (review 23), but a stub can still bind there, and the split edges must butt together.
- **Part count (cost):** **41 unique parts** per keyboard on the JLC order: 25 Basic and **16 Extended** (review 26: the ESP32-S3-MINI-1-N8 C2913206 replaces the E73, both Extended; the crystal Y101 and its 20 pF caps are gone; the eight new parts per half reuse parts already on the BOM; L101 is C370610, Extended like C98348), 426 placements (review 26: −8 + 2 + 16; review 23: U113 replaced LED102, R124 added) (review 21: the 90 hot-swap sockets are gone; the switches are hand-soldered and off the order; the USB-C is the mid-mount C2906290, still Extended). Each Extended part pays one loading fee per order, so one panel order pays 16. Off the JLC order: switches, keycaps, stabilisers, 2 batteries, the printed case, screws, nuts and the link cable (see the Ordering checklist).
- **Cost estimate (rev10-10, 2026-12-10, USD; JLC parts API prices with attrition and minimum buys, JLC's PCBA price page, keeb.io listings; unverified items marked ~):** two keyboards per order (5 bare panels, 2 assembled, bottom side). **Review 26: the table still assumes Economic PCBA, but JLC lists the ESP32-S3-MINI-1-N8 as "Standard" PCBA only (an LGA part that needs X-ray inspection), so the order goes Standard: its higher setup and per-joint fees are not in the table yet; get the quote.**

  | per keyboard | cost |
  |---|---|
  | components on the panel (review 26: two ESP32-S3-MINI-1-N8 at LCSC's $4.76 instead of two E73 at $7.78; was $42.85) | ~$37 |
  | Extended loading fees, 16 × $3.07 ÷ 2 | $24.56 |
  | setup (2 designs) and stencil ÷ 2 | $8.95 |
  | SMT joints (~1,330 per panel) | ~$2 |
  | PCB fab (5 panels, 2-layer, HASL) | ~$15–25 |
  | shipping (boards) | ~$12–20 |
  | **JLC subtotal** (Economic rates; review 26: the Standard-PCBA difference not included) | **~$100–118** |
  | 100 Choc V2 switches (90 + spares) | ~$70 |
  | LPF Shine 110 keycaps | $64.99 |
  | 6 Kailh Choc V2 stabilisers | $11.94 |
  | 2 LiPo cells (402070–402080), 10 screws and nuts, link cable | ~$20–40 |
  | printed case (~180 cm³): own PETG / resin service | ~$5 / ~$40–90 |
  | resin spacebars and switch caps | ~$3–8 |
  | **total** | **~$275 (own PETG) to ~$405 (resin case)**, before the Standard-PCBA difference, tax, duty and retail shipping (review 26; ~$290–415 with the E73) |

  The biggest items are the switches and keycaps (generic uniform-profile LP MX-stem sets and bulk switches cost less), the resin case (print it in PETG and only the spacebars and switch caps in resin), the loading fees (spread over a bigger order) and the radio modules. U105/U106 (ST USBLC6-2SC6 C7519) has a 67-piece minimum buy at JLC (~$9 an order); a UMW clone (C2687116, no minimum) would cut that once its pin-out is checked. The ESP32-S3-MINI-1-N8 had 18,206 in JLC's assembly stock and 8,944 at LCSC on 2026-12-11 (review 26; 1,771 / 9,034 the day before): check before ordering.
- **Switch plate:** the 14.0 mm plate cut-outs and the stab cut-outs are on `Eco2.User`; the printed case's top part is built from them (`tools/tkl/plates/plates.py`).

## Ordering checklist (everything not on the JLC panel)

Quantities per keyboard (both halves). Stock was not confirmed on the links marked *check stock* when the list was compiled (6–10 Dec 2026). The 41 JLC assembly parts were all in stock at JLC on 11 Dec 2026 (review 26; the lowest, USBLC6-2SC6, 2,360).

- [ ] **Switches:** 90 Kailh Choc **v2** (MX stem, PG1353 with metal pins for soldering), plus ~10 spares. Choc v1 doesn't fit (smaller centre post). [keeb.io](https://keeb.io/products/kailh-choc-v2-low-profile-switches-mx-stem), [MaxGaming US](https://us.maxgaming.com/us/switches/choc-v2-low-profile-red) — *check stock*.
- [ ] **Keycaps:** low-profile MX-stem, uniform profile: 74 × 1u, 7 × 1.25u, 2 × 1.5u, 1 × 1.75u, 1 × 2u, 2 × 2.25u, 1 × 2.75u (right Shift), plus **both spacebars 3D-printed** (3.5u left, 2.75u right: `Hardware/keycaps/solidcraft/`). [LPF Shine 110](https://keeb.io/products/lpf-shine-110-key-keycap-set) covers all the rest; no extra caps needed. *Check stock.*
- [ ] **Stabilisers:** 6 × 2u plate-mount low-profile, 24.0 mm wire spacing (left Shift, Space; right Bksp, Enter, Shift, Space). **Kailh Choc V2 stabilisers** only (CPG1353G24D01: [keeb.io](https://keeb.io/products/kailh-choc-v2-stabilizers)); not Choc V1 ones, not Gateron's LP (another footprint) — *check stock*.
- [ ] **Printed case (review 23):** per half a top and a bottom part (`Hardware/case/print/split-tkl-print-{top,bottom}-{left,right}.stl`, clear PETG or JLC3DP resin) and a switch cap (`split-tkl-print-switch-cap.stl`, resin; print the cap and the test pieces in `Hardware/case/README.md` first). Hardware per keyboard: **10 × M2.5 × 7 countersunk** (ISO 10642 / DIN 7991 style, head Ø5.0) and **10 × DIN 934 M2.5 hex nuts** (CA glue for resin parts); or, with `FASTENER=insert` (FDM only), 10 × M2.5 × 3 heat-set inserts (Ø3.5 OD) and 10 × M2.5 × 6 countersunk.
- [ ] **Batteries:** 2 protected 1S LiPo pouch cells, 20 mm wide (≤ 20.5 mm), ≤ 89 mm long, ≤ 4 mm thick overall (e.g. 402070–402080; see Charging). Leads solder to J103.
- [ ] **Assembly supplies:** a 1.5 mm hex bit (M2.5 countersunk hex socket), Kapton tape (cell and leads), spare nuts, CA glue (resin parts), stick-on feet at least 1 mm high (a USB-C plug's overmold reaches the case's bottom face), a USB power meter (charge and battery current checks); a 3.3 V USB-UART adapter and pogo pins for the UART0 test pads only if USB flashing ever fails.
- [ ] **Link cable:** short USB-C to USB-C with USB 2.0 data lines (not charge-only).
- [ ] **ESP32-S3-MINI-1-N8:** on the JLC BOM (C2913206; JLC 18,206, LCSC 8,944 on 2026-12-11). Use the **N8** (no PSRAM): on the N4R2 a matrix column (IO26) goes to the PSRAM. JLC flags it X-ray inspection and "Standard" PCBA only (MSL 3, LGA).
- [ ] **Magnets:** 6 × 10 × 2 × 2 mm N52 block magnets, magnetised through the 2 mm (3 per half, in the case's split face), and a 0.5–1 mm foam pad per cell.

## Review history (split TKL)

Twenty-six reviews after the layout was first routed (plus five review passes on review 22 and three design reviews on review 23, below). Passes 7–9 came with the 1 mm split wall and link charging; pass 10 checked the boost, J103, the 2.25u spacebars and the new holes, pass 11 was an independent review of that, pass 12 checked pass 11's fixes, passes 13–15 covered the gap-free left bottom row, the schematics in full and a final layout and fab check, and passes 16–18 covered the B/N bottom-row split (layout, schematics and docs, then a final fab check).
- **Kept by a rebuild:** fixes to the schematics, placement and build steps live in the generators and build scripts.
- **Applied with the finishing tools listed under "Rebuilding":** the hand finishing of the routed copper in passes 5 and 6.
  - The bars are kept as routed masters, so their finishing is kept.
  - After rebuilding a half, rerun its pass-6 finishing: widen the LED trunk (`rgb_drop` → `widen_region SEGS=`), then `stitch_strips` / `kill_strips` until `slivers.py` is clean, then `fix_acute` / `trim_stubs`.

1. **Datasheets and power path:**
   - The LED switch U103 and its capacitor C108 moved from VBAT to LDO_IN, so the LEDs run from USB when it's present.
   - The battery divider R106 moved to VBAT, so it doesn't drain the battery with the switch off.
   - R121 became 10 MΩ. The eFuse input capacitors C110/C111 are 50 V parts.
   - The SW101 "ON" arrow and the BAT+/BAT− labels were corrected (back-side text reads mirrored).
2. **Layout:**
   - Weak track joints fixed; overlapping drills removed.
   - Power nets widened.
   - Vias moved out of small pads (dog-bones).
   - The track simplifier now also clears the switches' unplated holes.
3. **Docs, mechanics, firmware:**
   - A mounting hole at the outer end of each top strip, and holes kept clear of the stabilisers.
   - The battery zone set at 91 × 20 mm.
   - Firmware notes added: wired-split TX/RX swap, RGB chain and current budget, board definition, REG1.
   - The assembly polarity checklist restored.
4. **Schematics:**
   - A 100 nF capacitor at every key LED (the SK6812MINI-E datasheet calls it essential).
   - RGB current budget recalculated (each dark LED still draws 1 mA).
   - Pin-to-pad mapping checked for every part type. All ERC warnings classified (none hides a real connection).
5. **Bar layout:**
   - Power necks widened. The right bar's LED-switch feed now takes a direct path; the left LDO output capacitor gets a direct link.
   - The LED102 decoupling capacitor moved beside LED102.
   - Thin ground strips stitched. Unstitchable slivers near the module removed from the pour (a 17 mm strip grounded at one end is a 2.4 GHz quarter-wave stub).
   - Ground vias at the crystal and its load capacitors; COL6 moved off the load-capacitor pads.
   - Hairpins, duplicate segments and dangling stubs cleaned up.
6. **Halves:**
   - Two ground pockets after the rebuild: left C14's GND pad was boxed in by matrix tracks on both layers, so C14 moved (fixed in `gen_tkl.py`). A right COL4 link cut off the charger's ground island and was rerouted.
   - LED supply trunk: the whole LED current ran through 0.25 mm track; 76 (left) and 30 (right) hot segments widened to 0.32–0.6 mm.
   - Long ground islands held by one via (many fed only through an LED or cap GND pad) stitched at 6 mm pitch. Two strips at the left bar/key boundary that no via fits are excluded from the pour.
   - About 50 vias per half sat inside small SMD pads (key diodes, LEDs, LED caps), because the halves' build skipped the via-in-pad step. They now sit at dog-bone positions, and the build runs that step. On the right bar, the U103.5, C108.1 and J101.11 vias moved out of their pads the same way.
   - Per-LED cap references hidden: they landed on the LED pads and the switch centre holes.
   - Fixes in the finishing tools found on the way: `fix_acute.py` (left track ends dangling), `bar_polish.py` (vias that moved dropped tracks ending off their centre), `widen_region.py` (no real edge-clearance check).
   - Panel: tabs kept clear of the fiducials; the right half's labels read correctly once it is snapped off.

7. **Split wall and link charging (self-review against the datasheets):**
   - U111 (LM66100) N/C pin moved from VBUS to GND. The datasheet allows GND or floating, not a supply.
   - C112 / C113 100 nF added on U111's input and output (datasheet layout section: "place close to the device").
   - The rebuilt left half ran the LED data line (RGB_OUT, 800 kHz edges) over the 32 kHz crystal. It now goes around, and the router has a no-go box over Y101 on both layers.
   - The right Space stabiliser's housing crossed the inset split step, which made the outline invalid. `gen_tkl.py` now turns any stabiliser 180° when its cut-outs would come within 0.3 mm of the edge.
8. **Independent review (a second reviewer working from the boards and datasheets only):**
   - U111 pinout, footprint, nets and the four power cases (USB here, link only, both, battery only) were confirmed. No back-feed into a host.
   - R115 changed from 100 kΩ to 10 kΩ. On a half fed over the link, D103's reverse leakage into 100 kΩ could have faked USB-present on the nRF's detect pin. The same risk existed before with D102.
   - README corrections:
     - link charging needs ~4.8 V or more at the host, and more than 500 mA when both halves charge from one cable;
     - U111's on/off thresholds, and load sharing when both halves have USB;
     - split wall 0.8 mm with ~0.2 mm clearance to the PCB, which the standoffs locate;
     - consistent RGB current figures;
     - diode position given in the key's own frame.
9. **Right half, panel and fab:**
   - Right half finished as the left one was (`finish_half.sh`).
   - Hand fixes:
     - a VCC_RGB bend 0.13 mm from COL0;
     - ROW3 and ROW2 0.19 mm from the SW37 / SW28 unplated holes;
     - a COL0 break re-routed.
   - `fix_sliver_joints.py`: near-collinear same-net joints (0.5° and 4.6°) that `fix_acute.py` missed.
   - Panel tabs moved. The tab at x = 190 overlapped the rotated right Space stabiliser, 1.5 mm from the break edge. The tab at x = 96 sat 1.7 mm from C6 on both halves, where snapping can crack an MLCC.
   - BOM: LM66100 (C2869734, in stock) is the 17th Extended part. C112 / C113 share C108's Basic 0402 line.
10. **Boost, battery pads, spacebars and holes (review 10):**
    - The battery feed into the boost had 0.32 mm runs: VBAT, LDO_IN, VBOOST and BAT_RAW widened to 0.6–0.8 mm where there is room (`clear_neck_vias.py` removes the free GND stitching vias that pinched them). The remaining necks are listed under Power-path copper.
    - Vias moved off the boost's pads: the LDO_IN vias at L101.1 / C114.1 (right C114 moved 0.45 mm), right C116.1, and the R123 GND via. Right U103.5 / C108.1 keep theirs: every dog-bone spot cut off a ground island.
    - The VBOOST tolerance was stated as 4.19–4.40 V; with VREF ±2.5 % it is **4.12–4.48 V**, still inside the LEDs' 3.7–5.5 V. A reviewer's concern that LED102 needs 0.7 × VDD at its input was checked against the WS2812B-B-V6 datasheet: it is 0.55 × VDD (2.4–2.5 V), so 3.3 V logic drives it.
    - The left battery-end hole moved 1 mm outboard (bar x 2.2), leaving 2.1 mm from J103's BAT+ pad to the screw head.
    - Halves after swapping in the new bars: a key-side VCC_RGB via sat on the widened VBOOST (that run is 0.45 mm), a COL5 route through the right bar boxed in a ground pocket (re-routed with a no-go box), ROW3 0.198 mm from SW37's hole, a duplicate GND via and a COL5 spur.
11. **Independent review of round 10 (a second reviewer, boards and datasheets only):** nothing must-fix; the boost cell, holes and bottom row confirmed against the TPS61023 datasheet and the layout.
    - The right half had no hole on its split side (the nearest was 117 mm from the bottom split corner): **H7** added at (37.0, 101.0) from the half's corner, above the rotated Space stabiliser. The corner itself leaves the head 0.7 mm from the stab cut-out.
    - Signal tracks ran 1.74 mm from three older hole centres (left H2 VCC_RGB, left H3 COL4, right H2 COL2), under the 4.7 mm screw head with only solder mask between. Every hole now has a 2.75 mm copper keep-out (`hole_keepouts.py`, also in `gen_tkl.py`), and those nets were re-routed (`clip_rip.py` cuts out just the stretch near the hole).
    - A board-level "BAT- BAT+" label, left over from the side-by-side J103, sat under the now-stacked pads. Removed; `bar_pcb.py` / `fix_bar_silk.py` drop it when J103 is vertical. The footprint's own "+" / "BAT" marks remain.
    - README: L101 is 3 A rms / 4.2 A saturation; VBOOST on USB is ~4.3–4.4 V (two Schottky drops before the boost), not 4.6 V; two more short VBOOST necks listed; J103-to-head 2.1 mm; round standoffs ≤ 5 mm.
12. **Independent check of review 11:** nothing must-fix or should-fix. H7, the keep-outs (nearest signal copper now 2.96 mm from a hole centre), the re-routed nets and J103's marks confirmed; DRC / parity / ERC / review_tkl clean. Nits fixed: a dead duplicate VCC_RGB stub on the right (board 198.6, 58.5), router staircases on right COL2 and a 0.04 mm ROW5 leg (`simplify_tracks`), and this section's LED-trunk current figures.
13. **Left bottom row without a gap (review 13, the user's choice):** Ctrl 1.25u, Win 1.5u, Alt 1.25u and a 2.75u Space (the right Shift's size, 2u-spaced stabiliser), applied to the routed left half as an ECO (`eco_regen.py`): the Win / Alt / Space key groups and the stabiliser moved to the regenerated placement, H5 and H4 re-placed by the generator with new keep-outs, and only the bottom-row copper re-routed. An independent review found nothing must-fix; fixed: the README's stabiliser text, 13 new vias in small SMD pads moved out to dog-bones (and a hairpin that left at LED44 straightened), Net-(D44-A) made a direct 3 mm B.Cu link (it had two vias and one in SW44.2's socket pad), leftover COL5 stubs.
14. **Full schematic review (review 14):** nothing must-fix or should-fix. ERC 0 on all four schematics; the four bar sheets identical; the matrix (COL2ROW, no duplicates), LED chain (45 / 48 pixels), pin map, TPS25200 / TPS61023 / LM66100 pin-outs and values, crystal and divider all confirmed. Nits fixed: keys-sheet power symbols renumbered (#PWR301+, they clashed with the core sheet's), D101's battery leakage and D103's heat while charging with RGB on noted under Key LEDs.
15. **Full pre-fab layout check (review 15):** nothing must-fix. DRC / parity clean on both halves and both bars, JLC capability, BOM ↔ CPL ↔ boards (43 lines, 508 placements), antenna keep-out, USB pairs, boost loop, holes and the new bottom row confirmed. Should-fix items done: **assembly rails** on the panel's two long outer edges (6 mm, tooling holes, fiducials; `panelize.py RAIL_TOP / RAIL_BOT`); vias in small pads: R109.2 (dead centre in a 0603 pad, in the right bar master and half) and left C29.1 / LED3.4 moved to dog-bones, the rest listed under Accepted; STEP files re-exported. Nits: GND pour pulled back 1.2 mm behind every tab, the socket CPL origin noted, the rebuild tab positions corrected.
16. **Bottom row split between B and N (review 16):** full ANSI modifiers on both halves. Left: Ctrl, Win, Alt 1.25u and a **3.5u Space** (no low-profile set has one: 3D-printed, now `Hardware/keycaps/solidcraft/spacebars.sc`, on a 2u stabiliser, since only 2u and 6.25u low-profile stabilisers exist). Right: a 2.75u Space (a right-Shift cap), then Fn, Alt, Menu, Ctrl 1.25u; arrows unchanged. Fn2 retired as a "ghost" key (`LY.GHOSTS`): references, matrix columns and LED chain order of every other key are unchanged, and right ROW4 COL1 is empty. 91 → 90 keys. Rows 3 and 4 now split at the same x (one straight split edge). Applied as an ECO to the routed boards (`eco_regen.py`), only the bottom-row copper re-routed; holes left H4 / H5 and right H7 (now H4) moved; panel tabs re-placed. Independent layout review: nothing must-fix; a left COL4 two-via hop around a redundant router GND track fixed, box-edge joints snapped, a hairpin and a dead stub removed, router staircases straightened board-wide where DRC accepts it (`destair.py`: 43 left, 86 right), right holes renumbered to the generator's order.
17. **Schematics, generators and docs (review 17):** nothing wrong in the hardware (ERC 0, parity 0, matrix and both LED chains confirmed from the netlists). Fixed: the README's firmware figures (right chain 47 pixels, right matrix 46 positions), stale counts in the top-level and `kicad/` READMEs, the right corner-hole position, seam / split_clear / tab / via-count text; keys-sheet notes (VBOOST via U103, a 100 nF per LED, an "empty: Fn2 retired" marker at right R4 C1); `gen_tkl.py` hardened (RGB_OUT always goes to the first placed key, an explicit ghost flag); the layout drawing's battery label (~300–400 mAh); the spacebar model's cross depth parameter.
18. **Final layout and fab check (review 18):** nothing must-fix. The straightened staircases were checked one by one (same endpoints, clearance ≥ 0.186 mm except one GND run equal to its old staircase at 0.154 mm, no keep-out crossed, same GND fill); DRC / parity / ERC clean on both halves, both bars and the panel; JLC limits; BOM ↔ CPL ↔ boards (43 lines, 504 placements, an exact rigid transform per half); gerber zip contents. Should-fix items done: a redundant GND via that review 16's re-route left in C5.2's pad removed, three vias it pushed into small pads (C39.1, D33.1, LED33.2) moved out; STEP files re-exported. Nits: the Accepted vias-in-pads list completed (right R115.1, E73 39 / 42, second vias at left D7.1 and right D24.1), acute-joint counts corrected, `destair.py` added to Rebuilding.
19. **M2 and Esc swapped (review 19, the user's choice):** keymap and labels only. The F-block's top row reads M1, M2, Esc. The matrix list in `gen_tkl.py` follows the labels, so the key at Esc's old spot keeps ROW0 COL0 (now M2) and the one at M2's old spot keeps ROW5 COL5 (now Esc). A regenerate gives the same copper, outline, references and nets; only the keycap-outline values, the sockets' Key fields, two drawing-layer texts and the keys-sheet notes changed. The panel BOM and CPL are byte-identical and the gerbers are unchanged.
20. **Battery zone widened (review 20, the user's suggestion):** the 20 mm zone with a ≤ 19.5 mm cell ruled out the common 20 mm-wide pouch family, whose datasheets allow up to 20.5 mm; it was noted as a sourcing problem instead of being fixed in the layout. The top edge now sits 1 mm higher from each half's outer edge to 1 mm short of its bar, giving a 91 × 22.5 mm zone (1 mm clear of the case on both sides of a 20.5 mm cell). Only the outline and the battery silkscreen changed: copper, parts, nets and the fiducials are untouched (compared item by item), DRC / parity / ERC clean, the panel BOM and CPL byte-identical; the panel is 2 mm taller (224.0 × 259.6 mm) with its rail tabs on the extended edges. The switch plates (`Hardware/plate/`, built in SolidCraft) followed; Kailh's PG1353 drawing gives a 13.95 ± 0.05 mm housing, so the footprints' Eco2.User plate cut-out went from Choc v1's 13.8 mm to 14.0 mm (no fab output changes). Both spacebars then moved to SolidCraft (`Hardware/keycaps/solidcraft/`), and the right 2.75u Space is now printed too, matching the left one. Last, the case (`Hardware/case/`): a 3D-printed wall per half with the battery-strip cover, an FR4 (or aluminium) bottom plate on 3.6 mm standoffs, and a full SolidCraft assembly of both boards, plates and case parts with an exploded view. Part-to-part interference check over 1 662 bodies: none. Open: screw engagement at the strip holes (see that README).
21. **Lower case: 6.6 mm (review 21, the user's request for ~5 mm and a flat top):**
   - **Soldered switches:** the hot-swap sockets (3.1 mm under the board) are replaced by the soldered Choc v2 footprint (`eco_solder_switch.py`); the socket pads stay as unpasted copper, so no matrix track moved.
   - **Mid-mount USB-C** (C2906290) in 9.24 × 6.70 mm cut-outs: 1.6 mm under the board instead of 3.4. The ports got a fixed, locked fan-out (`eco_usbc_mid.py`) after the router failed around them; both bars were re-routed around it, the left one finished by hand (ROW4, COL0 and the D+/D− crossing, which the router had sent on a 25 mm detour).
   - **Battery pocket:** a 91.3 × 21.5 mm notch in each half's top edge, so the 4 mm cell sits on the bottom plate and nothing stands above the switch plate. The review-20 raised edge is gone: the top edge is straight.
   - **Case:** bottom plate 2.0 mm under the PCB, through-bolted with thin nuts; flat 6.6 mm from the plate's underside to the switch plate's top (`Hardware/case/`). What sets it: the switch plate's top 2.2 mm above the PCB (Choc v2), the 1.6 mm PCB, 2.0 mm under it (SK6812MINI-E 1.79 mm, switch pins and solder, USB-C 1.6 mm) and the 0.8 mm plate. The cell isn't the limit: in the pocket it ends 0.6 mm under the strip cover.
   - **Holes:** the one between the USB-C ports is gone (the receptacles' shell legs leave no room), 6 per half.
22. **Flush edge (review 22):** an FR4 plate case was designed for this review and dropped after review 23 for the printed case; what it left on the boards:
   - **Holes:** the M2.5 holes became plated 4.2 mm holes on GND (`eco_smt_nut_holes.py`).
   - **Battery rim:** the pocket was open to the top edge; `eco_battery_rim.py` moved the top edge out 1.3 mm over it, so the pocket is an internal cut-out. Only Edge.Cuts changed.
   - **Flush edge (the user's request):** the PCB's outline became the case outline (`eco_flush_edge.py`, from `plates.py`'s `pcb_outline`): 1.3 mm out on the outer edges, the split edge on the half-pitch line. Since review 23 it is recessed 1.0 mm inside that outline.
   - **Panel:** the top rail's pocket tongue is gone; its tabs sit on the rim. `panelize.py` refills the zones after cutting the tabs.
   - **Checks:** both halves DRC 0 / unconnected 0 / parity 0, seam OK; panel DRC 0, PCBWay check clean, review_tkl 0 issues, BOM / CPL unchanged.

23. **Printed case and board fixes (review 23, the user's requests):**
   - **Printed case** (`Hardware/case/README.md`, `print_parts.py`): two printed parts per half as a prototype case; the SolidCraft assembly `Hardware/case/split-tkl-print-assembly.sc` holds both boards and the parts.
   - **Exact part models** (`eco_models.py`): LCSC/EasyEDA models for the USB-C receptacle, E73, PCM12, LTST-S270, TS2306A (the BOM's 0.65 mm reset button; the docs had the 2.0 mm TS-1088) and the then WS2812B.
   - **Flush USB-C** (`eco_usb_flush.py`): J101/J102 1.3 mm out, faces flush with the case's outer face; the board keeps a 9.54 mm slot per port. The case opening is the shell's stadium + 0.2 mm.
   - **Recessed PCB** (`plates.py` PCB_RECESS): the edge 1.0 mm inside the case faces (0.7 mm along the ports); the printed top part's skirt encloses it and locates the board, so the corner locating slot LOC2 is gone (`eco_drop_loc2.py`; LOC1 stays for the one pin).
   - **Battery wall** (`eco_battery_wall.py`): the pocket's outer side 0.7 mm in, matching the case's pocket; with the recess the board keeps a 1.0 mm strip there (0.3 mm without the move).
   - **5 fasteners per half** (`eco_fasteners.py`): see Mounting holes. The schematic lost H5/H6 (left H6 became H5).
   - **Symmetric fasteners** (`eco_fasteners_sym.py`, the user's request): the five holes per half moved to exact mirror pairs about the keyboard's centre line, the same roles on both halves (see Mounting holes); no copper changed.
   - **Level shifter** (`eco_led102_sch.py`, `eco_led102_buffer.py`): LED102 (WS2812B used as a level shifter) became U113 SN74LV1T34DBVR; the chain is one pixel shorter (see Firmware notes).
   - **Design review 1 (electrical):** R124 100k pulls U113's input low while P0.20 is undriven (TI: never leave the input floating; `eco_u113_pulldown_sch.py`, `eco_holes_pulldown.py`). The holes' copper keep-outs hadn't moved with the holes: `eco_holes_pulldown.py ... keepouts` removed the 7 stale ones and added the 5 new ones; right LED_D27 moved 0.1 mm off H5 and a left GND stitching via inside H5's keep-out went. Left H5 sits 3.0 mm from the edge (0.9 mm of FR4 outside the hole): the case clamps the board there, so it was kept.
   - **Design review 2 (mechanical, printed case):** skirt clearance 0.3 mm (0.15 at the USB lobes); walls and bosses under the board 0.15 mm below the rim so the skirt always closes; the top part's pin hole Ø2.9; each nut recess turned for the most wall; the switch cap's fork takes either source's lever (C&K drawing unavailable: measure one). Not changed, documented: the battery pocket's 20.5 mm cell maximum (a deeper pocket needs COL1/2/4 re-routed), left H5's 0.5 mm countersink web, the FR4 stack's unsupported, grooved PCB edge.
   - **Design review 3 (docs, fab, ordering):** the printed case is now described as the case everywhere (root README, both READMEs), with its own assembly order and ordering checklist; part counts (43 / 25 Basic / 416 placements), panel size, rail tabs, pocket size, edge geometry, hole offsets and the SEAM_INSET default corrected; `USB` / `LINK` debossed on the printed top part (the LINK port back-drives what is plugged in).
   - **Checks:** both halves, both bars and the panel DRC 0 / unconnected 0 / parity 0, ERC 0; seam and split-clearance checks (inset 1.0 mm) OK; BOM review regenerated (U113 Extended, 12k in stock).
24. **Twelve-review round (rev10, the user's request: fitment, traces, datasheets, supports, keycap spacing, slide switch, electrical, BOM and cost, high-level electrical and mechanical sign-off), plus a regression pass:**
   - **Mechanical:** stabilisers changed to the Kailh Choc V2 footprint (PCB and plate cut-outs; 5 left / 17 right nets re-routed; rev10-5/6); plate cut-outs grown 0.05 mm in the print and spacebar cross depth 2.45 / ribs 0.6 (rev10-2/5); switch cap redone against C&K's PCM12 lever data (rev10-7); magnets in the split faces, a 1.0 mm battery floor, `Z_RELIEF` settable (rev10-12).
   - **Electrical:** VBUS / LINK_SRC necks widened and the TVS GND pads solid (rev10-3); input TVS SMF12A (rev10-8); D101/D103/D106 and Y101 moved to Basic parts (rev10-10); README corrections for the UART RX pull, ZMK's one-transport rule, battery life and the accepted fast-step overshoot (rev10-4/8/9/11).
   - **Ordering:** cost estimate, the panel's 259.4 mm against JLC's 250 mm panel limit (confirm before paying), setup fee per design (rev10-10).
   - **Checks:** DRC / unconnected / parity 0 and ERC 0 on every board, seam and split checks OK, BOM review regenerated, assembly refreshed.
25. **Battery notch and stabiliser model (review 25, the user's requests):**
   - **Battery pocket open to the top edge:** the 1.0 mm PCB strip in front of the cell (a thin, 91 mm routed strip that held nothing) is gone; the printed case's 2.0 mm wall holds the cell (`plates.py` POCKET_R; `eco_flush_edge.py` drops the internal pocket loop; `eco_rim_nofill.py` drops its rule area). The top parts grew by that wall (the skirt +189 mm³ per half); the bottom parts changed by < 20 mm³.
   - **Stabiliser:** the hand-drawn model ran the wire under the PCB through the Choc V1 footprint's wire slots, while the plate also had the V2 wire slot. On the real part the crossbar lies in the plate's slot; the PCB slots are gone (`eco_stab_noslot.py`), the plate slot stays. New model `lib/3d/Stab_Choc_V2_2u.step` (`stab_choc_v2_model.py`: Keebio's positions, P2PPCB's measured heights) and a fit check (`check_stab_fit.py`): no overlap with the boards, plate or printed parts.
   - **Review 2 fixes:** the right H4 screw head sat 0.68 mm under the right Space stabiliser's flange: moved 7.05 mm toward the split, off the mirror pattern (see Mounting holes; `check_stab_fit.py` now checks every screw head). The model's stem is a male MX cross (was a square with a socket), shown bottomed out, the hook's bottom at P2PPCB's −2.0 mm. The printed spacebars' sockets 2.15 mm deep (were 2.45; review 3 caught a 2.30 that left only 0.05 mm), so the rims keep 0.20 mm over the stabiliser flanges at the longest bottom-out.
   - **Checks:** DRC identical to before on both halves and the panel (no new item; 0 unconnected, parity 0); panel BOM / CPL byte-identical, drill files and paste unchanged; panel tabs clear of the notch mouths (review 1: the two beside them moved to 1.5 mm from the corners); STEP files re-exported; assembly refreshed.
26. **ESP32-S3-MINI-1 for RMK (review 26, the user's choice):** the nRF52840 modules low enough for the 7.4 mm case were out of stock, so each half now carries an ESP32-S3-MINI-1-N8 (C2913206: native USB, Bluetooth LE, RMK BLE split) on the main board, placed by JLC.
   - **Schematics:** the module in, the E73, its crystal Y101 and C106 / C107 out (`eco_s3_sch.py`); the matrix pins follow the interface vias' order round the module (`eco_s3_pins.py`, see Firmware notes); EN gets the R125 10 kΩ / C117 1 µF delay, IO0 a BOOT button (SW103) beside RESET, 3V3 C118 / C119, the battery-sense pin C120, and USB-present comes in through the R126 300 kΩ / R127 510 kΩ divider (the S3's pins aren't 5 V tolerant). The eight new parts per half reuse BOM parts.
   - **Boards:** both bar masters rerouted round the module (`eco_s3_board.py`, `incroute.py`, `bar_reroute.sh`); B.Cu under the module ground only with eight stitching vias; the antenna keep-out on the top edge; the halves rebuilt from their pre-S3 copies (`s3_halves.sh`), right ROW4 joined explicitly. L101 is Sunlord C370610 (the C98348 was out of stock). Vias left in small pads by the reroute moved to dog-bones (`bar_polish.py` step 4 on the bars and, with `NOT_IN`, on the key area; four by hand with `via_dogbone.py`); what remains is under Accepted.
   - **Case:** the module is 2.4 ± 0.15 mm tall, so the bottom part's window (the E73's) became a full-depth pocket with a 0.4 mm floor: the case closes at 7.4 mm with 0.39 mm worst-case clearance (0.7 mm nominal). BOOT got its own pin hole, 2.9 mm from RESET's.
   - **Stock (11 Dec 2026, JLC and LCSC part pages):** all 41 BOM lines in stock (25 Basic, 16 Extended); the module 18,206 at JLC; the lowest line USBLC6-2SC6 at 2,360 (rechecked the same day for the review page).
   - **Trade-off:** battery life. Until RMK puts the S3 into light-sleep between BLE events a half draws ~15–30 mA (about a day on a 450–600 mAh cell, against weeks on the nRF52840); deep-sleep can't wake from the matrix with this pin map (see Firmware notes). The LGA module wants JLC's X-ray inspection.
   - **Design review 1:** R106 300 kΩ → 510 kΩ (the battery reading was above the ADC's accurate 2900 mV); test-pad silk 3V3 / TX / RX (they read the nRF's VDD / SWDIO / SWCLK); stale nRF notes in the sheets, the cached E73 symbol dropped (`eco_s3_review1.py`); the ground pour 2 mm further from the antenna's outer side (`eco_ant_side.py`); the left bar's overlapping D+ chain and a knot of short D- segments by U106 replaced by one run (`eco_usb_tidy.py`); README: low-battery cut-off for the S3's 3.0 V minimum, the antenna's real 0.15 mm inset, pin and stock corrections. Accepted: the right C118's distance, no USB series resistors, the inner antenna side.
   - **Design review 2 (fab, assembly, case):** 47 duplicate track segments on the left half and 1 on the right removed (`dedupe_tracks.py`); the D+ run by U106 joined exactly to its locked end and ended on the pad's centre (`eco_usb_tidy.py`); U101's placement check written into the checklist (CPL origin is the pad-ring centre); the panel-size note corrected (side rails would fit 250 mm). Land pattern, paste, BOM / CPL codes, drills, fiducials, the module pocket and both pin holes checked clean.
   - **Design review 3 (final consistency):** nothing above should-fix. The schematics' remaining nRF-era notes rewritten for the S3 (link UART IO7 / IO8, EN = IO4, ROW5 = IO34, UART0 test pads, the VBUS OR-ing and SMF12A) and the crystal caps' note dropped (`eco_s3_review1.py`, keys sheets too); README wording on the strapping pins, the RTC-GPIO wake and the nRF battery life made consistent. ERC 0 errors on all four projects; fab files reproduce exactly.
   - **Checks:** DRC 0 errors / 0 unconnected / parity 0 on both bars, both halves and the panel (panel cut with the design's tab positions); `bar_match.py` OK; `review_tkl.py` clean; BOM / CPL 41 lines, 426 placements, all on the bottom; STEP files re-exported; case parts rebuilt.

**Accepted, with reasons:**
- **D101 / D103 stay 1 A Schottkys (B5819W; the user's choice, review 25):** the main port's eFuse lets 1.07–1.30 A through, so uncapped full-white RGB on USB would overload them. The firmware brightness cap (the RGB code's maximum brightness, 8–10 % on USB 2.0, never above 25 %; RMK has no RGB driver yet, so it goes in the custom LED code; see Firmware notes) is the guard: set it before the first flash. No 2 A part.
- **USB D+/D−:** not length-matched or impedance-controlled. Full-speed USB (12 Mb/s) doesn't need it.
- **USBLC6:** pin 5 (VBUS) is open, which the datasheet allows. Its GND pad has one via under the chip, straight into the top-side plane; there is room for only one.
- **Remaining 0.25 mm power runs:** a few mm long (the longest: left VBUS 6.5 mm, right LINK_SRC 5.5 mm; see Power-path copper), ≤ 0.5–1 A. IPC-2221 gives ~1 A at 10 °C rise for 0.25 mm outer copper.
- **Left C103 (LDO input):** 6.4 mm of track from U110. A direct link would cross RGB_DIN (IO5).
- **Antenna surroundings (review 26):** Espressif asks for the board cut away beside and under the antenna and ~15 mm to metal; here the antenna lies over the ANTENNA keep-out (no copper on either layer, module width + 0.5 mm a side), with the pour 2 mm further back on the outer side (ANTENNA_SIDE). On the inner side the pour, the left UART RX track (1.9 mm out) and the right battery divider R106 / R107 (~1 mm out) stay: moving them means re-routing the bar, and the pour there joins the bar's two ground halves. Check each half's RSSI / range before relying on it (see Antenna).
- **Module 3V3 decoupling on the right bar (review 26):** C119 100 nF sits at pad 3 on both bars, but the right C118 22 µF is ~11 mm of 0.254 mm track and two vias away (the left one is 2.6 mm away), and the right LDO-to-module run is ~50 mm (about 0.1 Ω, 50 mV at a 0.5 A burst). The module carries its own 10 µF, 1 µF and three 100 nF on VDD33 (Espressif datasheet, module schematic), and C104 10 µF sits at the LDO; moving C118 means re-routing the battery divider and BOOT beside the module.
- **No USB series resistors, no external IO0 pull-up (review 26):** Espressif suggests reserving 22–33 Ω in D+/D- and a pull-up on IO0. Full-speed USB (12 Mb/s) over ~38 mm doesn't need the resistors; IO0 has the chip's internal pull-up and only SW103 on it, no capacitance.
- **Assembly marking:** reference designators are hidden on the dense bar, and the diode polarity marks sit under the bodies. JLC places by the CPL file; check polarity in the assembly preview (see the PCB order checklist).
- **SK6812MINI-E land pattern:** 1.65 mm pad pitch against the datasheet's 1.5 mm. The leads still land on the pads.
- **Vias still in pads:**
  - **The old socket pads under each switch** (2.5 × 2.5 mm, 8–9 per half): since review 21 they are unpasted copper bridged to the switch pins, so nothing reflows on them and the via can't starve a joint.
  - **Review 26 bar list** (the bars were rerouted for the ESP32-S3; `bar_polish.py` step 4 finds no clear dog-bone spot without re-routing; figures are how far the 0.3 mm hole reaches past the pad edge; left U111.6, right U106.2 and the halves' left C104.2 / right U101.61 were moved or joined to a dog-bone by hand):
    - **ESP32-S3 corner ground pad 64** (0.8 mm, under the module): the hole 0.12 mm in, on both bars. Moving it 0.2 mm out hits ROW3 on the halves;
    - **right U103.5 and C108.1** (review 10): the VBOOST vias have no dog-bone spot that doesn't cut off a ground island; **right R125.1** (0.11): its via is a ground island's only way out (`bar_reroute.sh` SKIP);
    - **right C103.1**, centre 0.06 mm inside an 0805 pad's end;
    - hole 0.01–0.15 mm into the pad edge: left R115.1, LED103.1, R121.2, U110.1, U111.3; right C105.1, C117.1, R126.1, SW102.2, U111.4.
  - **Key area** (unchanged since review 15; the halves carry the bars' list too):
    - centre ≤ 0.06 mm inside the pad edge: left C12.1, C13.1, D7.1 (its second via 0.10 mm in); right C41.1, D24.1 (a second via, 0.12 mm in);
    - hole ≤ 0.12 mm into the pad edge: left C13.2, LED5.4, C15.1; right LED12.4, C8.1, C10.2, C19.1, C20.1, C21.1, C32.1.
  - Thermal-pad and test-pad vias are intended.
  - To remove the solder-wicking risk entirely, order with JLC's "epoxy filled & capped" vias.
  - **Is via-in-pad poor practice?** An open via in a *small* SMD pad is: solder wicks down the barrel during reflow, which starves the joint, traps voids and can tombstone a 0402/0603 part. That is why the small-pad vias were moved to dog-bones. In *large* pads (the 2.5 mm socket pads, thermal pads) a via takes only a small share of the solder and is common practice. Filled-and-capped vias (VIPPO) make any via-in-pad safe and are the industry fix.
- **Acute joints of 25–30°:** 3 on the left, 6 on the right, above the clean-up threshold. Not acid traps at today's etch.
- **Key-side routing through the bar area:** some matrix lines of the halves (e.g. right COL4 and ROW4) pass through free space in the bar region. They stay outside the antenna keep-out.
- **DRC warnings left on purpose:**
  - the interface vias joined on one layer only by design (dangling-via warnings, all on the interface line: left bar 18, right bar 17, left half 12, right half 8; the others carry key-side tracks on both layers; checked 11 Dec 2026, review 26);
  - 5 silk-at-edge warnings on every bar and half since review 26: the module's outline (U101, 3) at the top edge and SW101's (2) at the recessed edge. JLC clips silk at pads and edges;
  - the Choc v2 footprint's outline crossing its own centre hole and pad 2, and the USB-C outline over its shell legs (library footprints).

## Rebuilding

Everything is scripted in `tools/tkl/`; run the scripts with KiCad's python.

The first build started from the 66-key `choc-v2-integrated` design: `projects.py`, `mklib.py` and `core_sch.py` read its projects, library and bar sheet, `bar_build.sh` its routed bar, and `gen_tkl.py` / `build_halves.sh` take one of its halves as `PROTO_BOARD`. That design was removed after review 21, so to rebuild from scratch, check it out of the history first (`git worktree add ../old 968ac79`), set `SRC_KICAD=../old/Hardware/kicad/choc-v2-integrated` for `projects.py` / `mklib.py`, and pass its files to the scripts that take paths. Later passes are ECO scripts that edit the split-tkl boards in place and don't need it.

- `projects.py` writes the projects and `core_sch.py` the bar sheet.
- `bar_pcb.py` places the bars and `bar_build.sh` routes them. The router is not deterministic: run variants and keep the best.
- `gen_tkl.py` generates the halves and `build_halves.sh` routes them.
- Finishing steps:
  - `simplify_tracks.py` pulls the router's staircases straight, checked against DRC; `destair.py BOARD CLI` (review 16) then replaces any remaining runs of ≥ 3 segments < 0.2 mm by one straight segment and undoes those DRC rejects;
  - `island_join.py` and `gnd_groups.py` fix ground islands;
  - `eco_power.py` applied the review's power-path net changes to the routed bars;
  - pass 5 tools for hand-finishing a routed bar: `rip_region.py`, `add_track.py`, `widen_region.py`, `move_fp.py`,
    `stitch_strips.py`, `kill_strips.py`, `fix_acute.py`, `trim_stubs.py`, `drop_dangling_safe.py`, `acute.py`,
    `net_tracks.py`;
  - pass 6 tools: `slivers.py` (long weakly-tied GND islands), `rgb_drop.py` / `rgb_solve.py` (LED supply drop),
    `hide_cap_refs.py`, `move_via.py`, `via_spot.py`, `gnd_via_near.py`; `bar_polish.py` `ONLY=` redoes a bar fix
    in a half; `widen_region.py` `SEGS=` widens a list of segments.
- **Review 22 change orders,** in this order, on the finished halves (`gen_tkl.py` still writes the review-21 outline):
  1. `eco_smt_nut_holes.py BOARD lib/zx66.pretty` turns the M2.5 holes into plated 4.2 mm GND holes;
  2. `eco_battery_rim.py BOARD side` closes the battery pocket with a 1.3 mm rim;
  3. the case outline: `plates/extract.py split-tkl .work/plates/geo.json` (KiCad python), then `plates/plates.py GEO.json ../../case/board_facts.json PLATES.json PREVIEW_DIR` (shapely in a uv venv);
  4. `eco_flush_edge.py PLATES.json ../../case/board_facts.json BOARD side` puts the case outline on the PCB (it replaces the outline step 2 left, keeping the pocket), then `eco_rim_nofill.py ../../case/board_facts.json BOARD side` keeps the pour off the 1.3 mm battery rim and refills the zones (review 22 pass B);
  `board_facts.json`'s `outline` is the frozen review-21 key outline the case is offset from: never refresh it from the current boards.
- **Review 23 change orders** (each idempotent; `BOARD side` = the half's board and left/right):
  1. `eco_stab_pins.py BOARD side LOCATE.json` (LOCATE.json is `print_parts.py`'s `locate.json`: run the plates and `print_parts.py` once first), `eco_models.py` (exact-part 3D models), `eco_usb_flush.py`, `eco_battery_wall.py ../../case/board_facts.json BOARD side`;
  2. the case outline again (`extract.py`, `plates.py`: now with PCB_RECESS), `eco_flush_edge.py` and `eco_rim_nofill.py` as in review 22 step 4: the PCB outline becomes the recessed one;
  3. `eco_drop_loc2.py`, `eco_fasteners.py ../../case/board_facts.json BOARD side/keys.kicad_sch side`, then `eco_fasteners_sym.py ../../case/board_facts.json BOARD side` and `eco_holes_pulldown.py BOARD L|R keepouts`;
  4. `eco_led102_sch.py side/core.kicad_sch` on each of the four core sheets (plus `lib/zx66core.kicad_sym` once), and `eco_led102_buffer.py BOARD L|R` on the halves (L for left and core-bar-left, R for the right ones);
     then `eco_u113_pulldown_sch.py` on the four core sheets and `eco_holes_pulldown.py BOARD L|R` (add `keepouts` on the halves: it moves the hole keep-outs after `eco_fasteners.py`);
  5. the plates, `plates/print_parts.py GEO.json PLATES.json OUT_DIR` (the printed case), panel and fab; `seam_check.py` / `split_clear.py` take the 1.0 mm inset by default.
- **Ten-review change orders (rev10), after review 23's:** `eco_widen_power.py HALF MASTER DX` (left DX 101.2625, right 12.525) and `eco_tvs_gnd.py BOARD` (halves and bars); `eco_stab_v2.py BOARD` on each half (one board per run; `--lib` for `lib/zx66.pretty`): it deletes the copper the new stabiliser cut-outs reach, so then trim the stubs (`drop_dangling_safe.py` until it removes nothing), join each broken net's pieces with `incroute.py` (a `route` plan through `add_nogo.py`), `dedupe_vias.py`, refill; `eco_fasteners_sym.py` (H4 at y -116.0) and `eco_holes_pulldown.py BOARD L|R keepouts`. `tools/tkl/plates/preview_fasteners.py` draws `Hardware/case/print/preview-fasteners.png`. `eco_rev10_parts.py` on the four core sheets (plain python) and the four boards (KiCad's python): the SMF12A TVS and the Basic Schottky / crystal swaps (idempotent). Don't run the whole-board clean-ups (`simplify_tracks.py`, `eco_finish.sh`) on a finished half: they also change the bar copy and nets far from the change. KiCad's python must run without the 3 GB memory cap for `incroute.py` (under it `LoadBoard` returns an empty object).
- **Review 25 change orders, after rev10's:** the plates (`extract.py`, `plates.py`: the battery notch), then `eco_flush_edge.py` and `eco_rim_nofill.py` as in review 23 step 2 (the notch replaces the strip); `eco_stab_noslot.py BOARD` on each half and `--lib` on `lib/zx66.pretty/STAB_Choc_LP_2u-3u_Cutout.kicad_mod`; the right H4 (review 2): `eco_fasteners_sym.py ../../case/board_facts.json right/right.kicad_pcb right` (it rewrites board_facts.json's holes) and `eco_holes_pulldown.py right/right.kicad_pcb R keepouts`; the stabiliser model with `stab_choc_v2_model.py OUT_DIR` (cadquery, `.work/venv-cq`; copy the STEP to `lib/3d/`); then `extract.py`, `plates.py`, `print_parts.py`, `plates/preview_fasteners.py PLATES.json ../../case/print/preview-fasteners.png` and `check_stab_fit.py MODEL_DIR GEO.json OUT_DIR ../../case/board_facts.json` (manifold3d + shapely, `.work/venv-geo`; its screw-head check passes only after the H4 move); `gen_spacebars.py` and the spacebars' SolidCraft rebuild; panel, fab and STEP exports.
- **Review 26 change orders (the ESP32-S3), after review 25's:**
  1. schematics: `eco_s3_sch.py CORE.kicad_sch` on the four core sheets (`lib/zx66core.kicad_sym` once), then `eco_s3_pins.py` (the matrix pins in the interface vias' order), plain python;
  2. each bar master, from its pre-S3 board: `kicad-cli sch export netlist`, `eco_s3_board.py BOARD left|right NETLIST` (the module in, the E73 / crystal out, the pins' locked pre-routes and ground ties; `eco_s3_prune.py` runs from it), `incroute.py BOARD BOARD.s3plan.json BOARD` (the change order's own plan), `bar_reroute.sh SIDE SPLIT_TKL_DIR PY CLI` (now with `merge_vias.py` and `bar_polish.py` step 4: on the right U103.5, C108.1 and R125.1 keep their in-pad vias), then `eco_l101_part.py` on the sheets and boards;
  3. the halves: `s3_halves.sh SPLIT_TKL_DIR left right`. It puts the pre-S3 halves (git 57c6fac) in place and runs `refresh_half.sh` (`OLD=` the pre-S3 bar: `swap_bar.py --old` also removes that bar's copper outside the core-bar group; J101 / J102 flushed by `eco_usb_flush.py`), `eco_s3_halves.py` (right: ROW4's pre-S3 run, a locked stub from its interface via, then `--join`), `reroute_half.sh` (`clear_bar_conflicts.py`, ratsnest pairs with the bar box as no-go, `bar_nogo.py`; trim, ground rescue, checks) twice, `bar_polish.py` step 4 with `NOT_IN=` the bar (the key area's vias in small pads; the bar's copper stays the master's) and `reroute_half.sh` once more. L101's new part comes over with the bar. Then by hand, on the bar master and the half alike (DRC and `bar_match.py` after): `via_dogbone.py` for left U111.6's VBUS via (bar 103.575, 37.325 → 103.85, a B.Cu stub back to the pad), the left half's C104.2 GND via (159.65 → 159.85, 34.225) and the right half's GND via in the module's centre pad (71.888, 33.138 → 73.2, 33.475, the gap between its ground pads); right U106.2's in-pad GND via removed, its F.Cu run ending at the pad's dog-bone via (42.45, 31.5 on the bar);
  4. `review_tkl.py`; the plates (`extract.py`, `plates.py`: BOOT's pin hole, the module pocket), `print_parts.py` (a floor under the module); panel, fab and STEP exports.
  5. design review 1: `eco_s3_review1.py` on the four core sheets (plain python) and the four boards (KiCad's python); `eco_ant_side.py BOARD WEST EAST` (left bar and half `0 2`, right `2 0`: a wider inner side splits the bar's ground); `eco_usb_tidy.py` on the left bar (`0`) and half (`101.263`); design review 2: `dedupe_tracks.py` on both halves; refill, DRC, `bar_match.py`; panel, fab and STEP exports.
- Panel and fab: `tools/panelize.py` (`TABS=6 TABX=33,52,72,102,144,176 RAIL_TOP=24.0,146,157 RAIL_BOT=19.2375,119.5,131` for this design (review 22; facing tabs review 16): facing tabs at least 3 mm from every part near either bottom edge (the LED caps, C6, FID3, the right Space switch); rail tabs beside the battery notches, never in their mouths: `panelize.py` asserts each tab sits on an edge run), `tools/jlc_fab.py`,
  `tools/bom_review.py ... split-tkl`.
- Checks:
  - `review_tkl.py`, `seam_check.py LEFT RIGHT gen/manifest.json`, `split_clear.py BOARD SIDE gen/manifest.json`;
  - `keycaps_svg.py` writes the keycap sheet.
