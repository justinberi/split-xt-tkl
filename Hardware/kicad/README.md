# KiCad designs

| design | what it is | status |
|---|---|---|
| [`split-tkl/`](split-tkl/README.md) | **split-xt-tkl**: wireless split 80 % ANSI (TKL), 90 Choc v2 keys (44 + 46). Each half has its own nRF52840 core bar, and the halves butt together flush into one board. | **current design**, eighteen review passes, fab files ready |
| [`choc-v2-integrated/`](choc-v2-integrated/README.md) | the earlier 66-key split (review 12), with the same core-bar idea | kept for reference |

Shared:

| path | content |
|---|---|
| `step/` | STEP exports for case design and test-fit prints: `split-tkl-*.step` (current) and `zx66-integrated-*.step` (66-key) |
| [`split-tkl/BOM_REVIEW.md`](split-tkl/BOM_REVIEW.md), [`BOM_REVIEW.md`](BOM_REVIEW.md) | each design's BOM checked against live JLCPCB stock |
| [`../layout/`](../layout/) | layout and keycap drawings for the split TKL |

Open any `*.kicad_pro` with KiCad 10. Every project carries its own library tables and 3D models, so nothing needs installing. The libraries are still named `zx66` / `zx66core`, because renaming them would break every footprint link.
