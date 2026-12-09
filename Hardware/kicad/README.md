# KiCad designs

| design | what it is | status |
|---|---|---|
| [`split-tkl/`](split-tkl/README.md) | **split-xt-tkl**: wireless split 80 % ANSI (TKL), 90 Choc v2 keys (44 + 46). Each half has its own nRF52840 core bar, and the halves butt together flush into one board. | **current design**, 23 reviews (printed case since review 23; FR4 layer-cake alternative from review 22), fab files ready |

The 66-key `choc-v2-integrated` split was removed after review 21; `git worktree add ../old 968ac79` checks it out. The older modular boards (`choc-v2`, `core-nrf52-usbc`) and the original zx66 sources were removed earlier, in c3b7c43.

Shared:

| path | content |
|---|---|
| `step/` | STEP exports for case design and test-fit prints: `split-tkl-*.step` |
| [`split-tkl/BOM_REVIEW.md`](split-tkl/BOM_REVIEW.md) | the BOM checked against live JLCPCB stock |
| [`../layout/`](../layout/) | layout and keycap drawings for the split TKL |

Open any `*.kicad_pro` with KiCad 10. Every project carries its own library tables and 3D models, so nothing needs installing. The libraries are still named `zx66` / `zx66core`, because renaming them would break every footprint link.
