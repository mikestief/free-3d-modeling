# Yeti Candy Bowl — build and design notes

Two-colour abominable-snowman candy bowl, **~1.3 L**, white body with blue
inlaid face, pupils, mouth, feet and frosted rim tufts.

Generated parametrically by [`build_yeti_bowl.py`](build_yeti_bowl.py) in
FreeCAD. **Printed** — the current 4 mm solid-wall version. Licensed MIT — see
[LICENSE](../../LICENSE); free for personal and commercial use.

The yeti is an original design, not any particular film or TV character.

Size: **154 × 155 × 110 mm**, white 194 cm³ + blue 17 cm³ solid.

### Print history

| Version | Wall | Result |
|---|---|---|
| v1 | 3.0 mm, 2 wall loops | Printed. Colours registered cleanly — face, eyes, teeth, feet and tuft tips all crisp, no bleed. But the wall was mostly 15 % sparse infill between two thin perimeters: it flexed when squeezed and light showed through the white PETG. |
| v2 | **4.0 mm, 5 wall loops** | Current files. Printed great. Wall is 3.65 mm measured normal to the flare. |

---

## Print this first

**[`exports/colour_coupon.3mf`](exports/colour_coupon.3mf) — ~50 g.**

There is nothing in this bowl that has to fit an object you own, so the coupon
tests what actually goes wrong on a two-colour print instead. It is the front
panel of the real bowl at full size, with a slab of floor and the feet so it
stands while printing.

1. The face mask comes out blue and the eyes and teeth white — filament is
   assigned the right way round.
2. No white shows through the blue mask (inlay depth is 1.2 mm, 6 layers).
3. The teeth and pupils are crisp, not blobs.
4. The tuft tips are blue with a clean colour line.

| If… | Change |
|-----|--------|
| White shows through the blue | `inlay_depth` (1.2) — but keep `wall_t − inlay_depth` ≥ 1.4 |
| Teeth blur together | `n_teeth` (6) down, or `mouth_rx` (24) up |
| Pupils too small to read | `pupil_r` (3.8) |
| Too many colour swaps for your patience | `tuft_tip_blue` → `False` removes every swap above the face |

---

## Opening the files

| Job | Import |
|-----|--------|
| Test print, first | `exports/colour_coupon.3mf` |
| The bowl, Bambu X2D + PETG, colours assigned | `exports/yeti_bowl_x2d_petg.3mf` |
| The bowl, any other slicer | `exports/yeti_bowl.3mf` |

Each 3MF holds **one object with two parts**, `*_white` and `*_blue`, in
their printed positions. In Bambu Studio / OrcaSlicer, open the Objects list,
expand the object, and set the filament per part.

FreeCAD's built-in 3MF export would write the two colours as separate objects,
and a slicer then treats the blue body alone as a print — feet at the bottom,
the face mid-height, tuft tips at the top, nothing in between — and refuses it
with *"Object can't be printed for empty layer"*. So the script writes the
3MF itself (`write_3mf_assembly`): one parent object whose components are the
two colour meshes.

Bambu Studio will say **"The 3mf file has invalid config, load geometry data
only"**. That is normal and harmless; click OK. `.step` is exact B-rep, for
taking into other CAD software.

---

## How the colour works

Every blue feature on the wall is an **inlay**, not a raised decal. The face
art is drawn flat, projected through the front wall, and kept only within the
outer 1.2 mm of the wall; that volume is cut out of the white body and becomes
the blue body. The outside stays one smooth surface, nothing overhangs, and the
two bodies share faces exactly with zero overlap (checked every run).

The feet sit on the bed outside the bowl and butt against it. The frosted tuft
tips are simply the top 45 % of each tuft assigned to blue.

---

## Adapting it

| Want | Change |
|---|---|
| Bigger or smaller bowl | `profile` (radius, height points) and `body_h` — keep flare under ~40° |
| Thicker walls | `wall_t` (4.0) — raise `wall_loops` in `BAMBU_SETTINGS` to match |
| More, finer fur tufts | `n_tufts` (18), `tuft_h` (10) |
| Face higher or lower | `face_z`, `eye_z`, `mouth_z` together |
| No feet | `feet` → `False` |
| Smaller printer | `bed_x` / `bed_y` / `bed_z`, then check the bed-fit line |

---

## Re-running the generator

Headless, from this folder — no GUI required:

```bash
freecadcmd build_yeti_bowl.py
```

On macOS, `freecadcmd` is inside the app bundle:

```bash
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_yeti_bowl.py
```

Requires FreeCAD 1.0 or newer; no other dependencies. A full rebuild takes
about 30 seconds and rewrites everything in `exports/`.

The `Params` spreadsheet inside the `.FCStd` is a **record** of the values
used, not a live driver — edit `PARAMS` in the script and re-run.

---

## Slicer settings (PETG, 0.4 nozzle)

These are the settings saved in
[`exports/yeti_bowl_x2d_petg.3mf`](exports/yeti_bowl_x2d_petg.3mf):

| Setting | Value |
|---------|-------|
| Printer | Bambu Lab X2D, 0.4 mm nozzle |
| Process | 0.20mm Standard @BBL X2D |
| Filament | Bambu PETG Basic — white on the bowl, blue (#001489) on the inlays |
| Wall loops | **5** — fills the 4 mm wall solid. v1 used 2, which left the wall mostly sparse infill: flimsy and see-through |
| Top / bottom layers | 5 / 3 |
| Infill | 15 % grid |
| Supports | **None** — print upright as oriented |
| Prime tower | On, 35 mm wide |
| Brim | Auto |

`yeti_bowl_x2d_petg.3mf` was saved once by hand in Bambu Studio, and from
then on the generator keeps it current (`refresh_bambu_project`): every run
swaps the fresh white and blue meshes into it and applies `BAMBU_SETTINGS`
(currently `wall_loops = 5`), leaving filament assignment and every other
setting as saved. Only the plate thumbnails go stale.

### Reference slice

**v2 — 4 mm wall, 5 wall loops (current).** Bambu Studio, Bambu Lab X2D, PETG
Basic, 0.4 mm nozzle, 0.20 mm Standard, standard flow. Filament grouping puts
white (slot 2) on the main nozzle and blue (slot 4) on the auxiliary nozzle:

| | |
|---|---|
| Filament | **188.58 g** — 62.72 m |
| Total time | **7 h 26 m** |
| Filament changes | 0 — each colour has its own nozzle |
| Cost estimate | 2.64, at the price set in the filament profile |

Bambu Studio reports that the two-nozzle grouping saves 169 g of filament and
351 filament changes against a single-nozzle printer. On a single-nozzle
multi-material printer (AMS on one nozzle, MMU) expect roughly double the
filament, most of it purge and prime tower, and a much longer print. Setting
`tuft_tip_blue` to `False` removes every colour change above the face
(z 93–110 mm), the easiest way to cut that.

**v1 — 3 mm wall, 2 wall loops** (the flimsy first print), for comparison:

| | |
|---|---|
| Filament | 182.07 g — 60.56 m (154.03 g white, 28.04 g blue, incl. 43.44 g prime tower) |
| Total time | 10 h 46 m |
| Filament changes | 351 |

The v2 wall is solid where v1 was mostly sparse infill, yet v2 weighs about
the same and prints over 3 hours faster: v1 was sliced with both colours on
one nozzle, so its 351 changes cost 43 g of prime tower and the swap time.

---

## Automated checks

`run()` reports on every rebuild. All currently pass:

- **Fit** — a 95 mm hand probe passes through the rim, a 95 × 40 × 12 mm candy
  bar lies flat on the floor, and the white and blue bodies share no volume.
- **Structural** — wall 3.65 mm measured normal to the 24° flare; 2.55 mm of
  white skin behind every inlay; 3 mm floor.
- **Printability** — no flat ceilings and no curved overhang, measured on
  both bodies fused together (what the printer actually builds).
- **Mesh health** — white, blue and both coupon bodies watertight: no B-rep
  self-intersection, closed shell, manifold tessellation.
