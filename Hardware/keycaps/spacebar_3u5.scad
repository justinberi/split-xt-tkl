// split-xt-tkl: 3.5u left spacebar for 3D printing (review 16).  No low-profile MX-stem set has a 3.5u cap.
// MX cross stem in the middle (Kailh Choc v2 has an MX-compatible stem), plus two stabiliser stems 24 mm apart
// (+/- 12 mm): the PCB's STAB_Choc_LP_2u-3u cut-out, i.e. a 2u plate-mount low-profile stabiliser (Keebio Choc v2
// or Gateron low-profile).  The stems run along the cap's length.
//
// Before printing, measure a 2.75u cap from your set and set cap_h, top_t and stem_drop to match it, so the
// spacebar sits level with the rest of the bottom row.  Print upside down (top on the bed) in resin (SLA / MSLA,
// best) or FDM with 0.1 mm layers; test-fit the cross on one switch first and adjust cross_w / cross_l.
//
// openscad -o spacebar_3u5.stl spacebar_3u5.scad

U = 19.05;
units = 3.5;
gap = 1.05;            // cap-to-cap gap (a 1u cap is 18.0 mm at the bottom)
cap_l = units * U - gap;   // 65.625 mm
cap_w = U - gap;           // 18.0 mm
cap_h = 6.0;           // total height, rim to top: MATCH YOUR SET
taper = 0.6;           // the top is this much smaller on each side
r_corner = 1.6;        // plan-view corner radius
top_t = 1.4;           // top thickness
wall = 1.2;            // side wall thickness

stab_dx = 12.0;        // stabiliser stems at +/- 12 mm: the PCB's STAB_Choc_LP_2u-3u footprint (24.0 mm; Cherry's 2u is 23.8)
stem_d = 5.5;          // stem outer diameter
cross_l = 4.15;        // cross slot length (MX nominal 4.0; printed holes shrink)
cross_w = 1.30;        // cross slot width (MX nominal 1.17)
stem_drop = 0.0;       // stem bottom above the rim (positive) or below it (negative): MATCH YOUR SET
cross_depth = 4.0;     // depth of the cross holes from the stem bottom (MX stems need ~3.6-4 mm)
rib_t = 1.2;           // stiffening rib under the top, along the length
rib_h = 1.6;

$fn = 48;

module rounded_rect(l, w, r) {
    offset(r = r) square([l - 2 * r, w - 2 * r], center = true);
}

module shell() {
    difference() {
        hull() {
            linear_extrude(0.01) rounded_rect(cap_l, cap_w, r_corner);
            translate([0, 0, cap_h - 0.01]) linear_extrude(0.01) rounded_rect(cap_l - 2 * taper, cap_w - 2 * taper, r_corner);
        }
        // hollow: the same taper, wall-thick sides, top_t-thick top
        hull() {
            translate([0, 0, -0.01]) linear_extrude(0.01) rounded_rect(cap_l - 2 * wall, cap_w - 2 * wall, max(0.3, r_corner - wall));
            translate([0, 0, cap_h - top_t - 0.01])
                linear_extrude(0.01) rounded_rect(cap_l - 2 * wall - 2 * taper, cap_w - 2 * wall - 2 * taper, max(0.3, r_corner - wall));
        }
    }
}

module stem(x) {
    translate([x, 0, stem_drop]) cylinder(d = stem_d, h = cap_h - top_t - stem_drop + 0.01);
}

module cross(x) {       // cut from everything (ribs included); cross_depth deep, at least 0.4 mm short of the top's underside
    translate([x, 0, stem_drop - 0.01]) linear_extrude(min(cross_depth, cap_h - top_t - stem_drop - 0.4) + 0.01) {
        square([cross_l, cross_w], center = true);
        square([cross_w, cross_l], center = true);
    }
}

module ribs() {
    z = cap_h - top_t - rib_h;
    inner = cap_l - 2 * wall - 2 * taper;
    // along the length, between the stems (they start at the stem walls)
    for (s = [-1, 1]) for (seg = [[stem_d / 2, stab_dx - stem_d / 2], [stab_dx + stem_d / 2, inner / 2]])
        translate([s * (seg[0] + seg[1]) / 2, 0, z + rib_h / 2]) cube([seg[1] - seg[0] + 0.02, rib_t, rib_h], center = true);
    // across, at each stem
    for (x = [-stab_dx, 0, stab_dx])
        translate([x, 0, z + rib_h / 2]) cube([rib_t, cap_w - 2 * wall - 2 * taper, rib_h], center = true);
}

difference() {
    union() {
        shell();
        for (x = [-stab_dx, 0, stab_dx]) stem(x);
        ribs();
    }
    for (x = [-stab_dx, 0, stab_dx]) cross(x);
}
