# Yeti Candy Bowl

A two-colour abominable-snowman candy bowl in white and blue. The bowl is the
yeti: a crown of shaggy fur tufts with frosted blue tips runs around the rim,
a blue face mask with a fur hairline, white eyes and a toothy white grin is
inlaid flush into the front, and two blue three-toed feet poke out at the base.

<img src="images/yeti-candy-bowl.png" alt="Yeti candy bowl" width="560">

Holds **about 1.3 litres of wrapped candy** — an adult hand reaches in easily,
and a candy bar up to 95 × 40 mm lies flat on the floor. Prints in one piece,
upright, no supports. Needs a multi-material printer (AMS, MMU or tool
changer) for the two colours.

| | |
|---|---|
| Size | 154 × 155 × 110 mm |
| Print time | v1 sliced at 10 h 46 m on a Bambu X2D (0.20 mm Standard); the current 4 mm wall takes longer |
| Material | v1: ~182 g PETG (154 g white, 28 g blue, incl. 43 g prime tower). The current 4 mm solid wall adds roughly 120 g of white, ~300 g total (estimate from geometry) |
| Supports | None |
| Bed needed | 160 × 160 mm or larger, multi-material |
| Status | ✅ Printed — current 4 mm solid-wall version |

## Print these

- **[`freecad/exports/colour_coupon.3mf`](freecad/exports/colour_coupon.3mf)** —
  print this first. ~50 g. It is the bowl's front panel cut out at full size —
  face, eyes, teeth, feet and three rim tufts — so you can check filament
  assignment, colour bleed and the smallest details before a long two-colour
  print.
- **[`freecad/exports/yeti_bowl_x2d_petg.3mf`](freecad/exports/yeti_bowl_x2d_petg.3mf)** —
  the bowl, as a Bambu Studio project: Bambu Lab X2D, 0.4 nozzle, PETG Basic,
  white and blue filament already assigned to the right parts. Open, check
  your AMS slots match, slice.
- **[`freecad/exports/yeti_bowl.3mf`](freecad/exports/yeti_bowl.3mf)** —
  the bowl as plain geometry, for any other printer or slicer. One object with
  two parts, `yeti_white` and `yeti_blue`: assign white filament to the first
  and blue to the second.

Per-colour STLs (`yeti_bowl_white.stl`, `yeti_bowl_blue.stl`) and STEP are
alongside them in [`freecad/exports/`](freecad/exports/). If you import the
STLs, select both and load them as **one object with two parts** so they stay
registered. Loaded as two separate objects, the slicer sees the blue feet,
face and tuft tips as floating islands and refuses with "empty layer" errors.

## Change it

Everything is driven by a parameter dict at the top of
[`freecad/build_yeti_bowl.py`](freecad/build_yeti_bowl.py) — bowl profile and
height, wall thickness, number of rim tufts, inlay depth, and the size and
position of every face feature. Change a number, re-run, and every output file
rebuilds.

**[Full documentation and design notes →](freecad/README.md)**

---

Printed parts are not toys and are not food-safe — **wrapped candy only**; see
the [safety notes](../README.md#safety). Provided as-is, with no warranty.

Part of a collection of free 3D models — [see them all](../README.md).
MIT licensed; free for personal and commercial use.
