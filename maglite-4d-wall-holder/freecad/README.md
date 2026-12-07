# Maglite 4D Wall Holder — build and design notes

One-piece, adhesive-mounted wall holder for a **4-D-cell Maglite**. A head cup
at the top carries the weight, and a U cradle 110 mm lower on the same plate
stops the light swinging.

Generated parametrically by
[`build_maglite_holder.py`](build_maglite_holder.py) in FreeCAD. **Printed.** Licensed MIT — see [LICENSE](../../LICENSE);
free for personal and commercial use.

| Part | Print size (X × Y × Z) | Mass |
|---|---|---|
| `maglite_holder` | 72 × 138 × 59 mm | ~44 g PETG as sliced (~94 g if solid) |
| `fit_coupon` | 72 × 22 × 59 mm | ~31 g PETG |

---

## Print this first

**[`exports/fit_coupon.3mf`](exports/fit_coupon.3mf)**, about 31 g.

The coupon is the head cup's seat and lip at full size on a short plate. The
fit depends on the light *you* own: listings give the 4D barrel as 39.6 mm and
the head as 57 mm, but knurling and older or newer heads vary.

1. The barrel slides in through the front slot without forcing.
2. The head drops into the lip and sits down on the seat.
3. With the head seated, it will not pull forward out of the lip.
4. Lifted about 12 mm, the head comes out the front freely.

| If… | Change |
|-----|--------|
| Barrel binds in the slot | `barrel_clear` (1.5) up, or measure `barrel_d` |
| Head won't drop into the lip | `head_clear` (1.5) up, or measure `head_d` |
| Light rattles | `barrel_clear` / `head_clear` down to 1.0 |
| Head hops out when the light is bumped | `lip_h` (12) up |

The cradle uses the same bore and slot as the cup's seat, so the coupon
proves both.

---

## How it holds

```
         wall
          |   ___ lip (12 mm)          head rests on the seat;
          |  |   |   head  |           lip is open at the front, but
          |__|___|_________|__ seat    the gap (42.6 mm) is narrower than
          |      |  barrel |           the head (57 mm), so the head
          |      |         |           can only leave by lifting first
          |      |  110 mm |
          |______|_________|__ cradle: open-front U, no load
          |      |         |
```

- **Pure shear on the strips.** The light hangs from its head, so its weight
  pulls straight down the wall. Command strips are rated in shear. They are
  weak in peel, so nothing in the design pulls the plate away from the wall:
  you take the light out by lifting it, which unloads the holder.
- **Load.** A 4D with alkaline cells is about 1.25 kg. On 4 Large strips
  that is 0.31 kg per strip against a 1.8 kg rating (3M rates 4 pairs of
  Large picture strips at 16 lb), about 6× margin. The head sits 34 mm off
  the wall, which also puts about 4.5 N of peel on the top of the plate.
  The top strip sits right at the top edge to take it.
- **Strips run across.** One piece is 138 mm tall, taller than a strip, so
  the tabs can't hang off the bottom as they would on a short plate. Instead
  each strip runs across the back. The plate is 72 mm wide, just over the
  70 mm of adhesive, so each pull tab sticks out 20 mm past the side edge,
  where you can reach it with the light still hanging. Strip centres are 12,
  50, 88 and 126 mm below the top.
- **Cradle position.** The cradle is 110 mm below the seat, low enough that
  the light can't rock and short enough that the part fits small beds. Hang
  the light switch-forward so the switch sits in the open front of the slot.

## Printing

The holder prints **on its back**: the wall side is on the bed, so the strip
face comes out flat and smooth. Every feature (seat, lip, U, gussets) is a fin
that rises straight up from the plate. The seat and lip are "D" shapes, a
rectangle back to the wall plus a half disc, so nothing has a curved underside
near the plate.

These are the settings saved in
[`exports/maglite_holder_x2d_petg.3mf`](exports/maglite_holder_x2d_petg.3mf),
which printed the reference holder:

| Setting | Value |
|---------|-------|
| Printer | Bambu Lab X2D, 0.4 mm nozzle |
| Process | 0.20mm Standard @BBL X2D |
| Material | Bambu PETG Basic (PLA creeps under constant load and softens in a hot garage) |
| Wall loops | 2 |
| Top / bottom layers | 5 / 3 |
| Infill | 15 % grid |
| Supports | None |

### Reference slice

Bambu Studio 2.09, Bambu Lab X2D, PETG Basic, 0.4 mm nozzle, 0.20 mm
Standard, main nozzle only:

| | |
|---|---|
| Filament | **43.89 g**, 14.60 m |
| Total time | **1 h 47 m** |

The script's "~94 g" is the solid volume; the slice is lighter because of
sparse infill.

`maglite_holder_x2d_petg.3mf` was saved once by hand in Bambu Studio, and from
then on the generator keeps it current (`refresh_bambu_project`): every run
swaps the fresh mesh into it and applies anything in `BAMBU_SETTINGS`
(currently nothing), leaving printer, filament and print settings as saved.
It also blanks the Bambu account ID that every Bambu Studio save stamps into
the file. Only the plate thumbnails go stale.

---

## Adapting it

| Want | Change |
|---|---|
| A different D-cell Maglite (2D, 3D, 5D, 6D) | `light_len`, `light_mass`; barrel and head are the same size |
| A C-cell Maglite | `barrel_d`, `head_d`, `light_len`, `light_mass`; measure yours |
| Steadier light, taller part | `cradle_drop` (110) up |
| More strips / heavier light | `strips` (4); they spread evenly down the plate |
| Medium strips instead of Large | `strip_w`, `strip_len`, `strip_tab`, `strip_rating` |

The script warns if the load goes over half the strip rating, if the strips
no longer fit down the plate, or if less than `tab_reach` (12 mm) of tab
clears the plate edge.

---

## Re-running the generator

Headless, from this folder, with no GUI:

```bash
freecadcmd build_maglite_holder.py
```

On macOS, `freecadcmd` is inside the app bundle:

```bash
/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd build_maglite_holder.py
```

Requires FreeCAD 1.0 or newer and nothing else. A full rebuild takes a couple
of seconds and rewrites everything in `exports/`. Exports are in print
orientation (back on the bed).

The `Params` spreadsheet inside the `.FCStd` is a **record** of the values
used, not a live driver. Edit `PARAMS` in the script and re-run.

---

## Automated checks

`run()` reports on every rebuild. All currently pass:

- **Fit:** a full flashlight probe (57 mm head on the seat, 39.6 mm barrel
  through the cradle) hangs in the holder with no contact. The barrel slides
  out through both front slots. The seated head is blocked by the lip, and a
  head lifted 12 mm comes free. The four strips fit down the plate without
  overlapping, and each tab clears the edge by 20 mm.
- **Structural:** 4 mm plate, 6 mm seat, 3 mm lip, 3.5 mm cradle arms,
  8.7 mm cradle back wall, plus the load-per-strip and peel estimate above.
- **Printability:** no flat ceilings and no curved overhang in print
  orientation.
- **Mesh health:** holder and coupon are each one watertight solid: no B-rep
  self-intersection, closed shell, manifold tessellation.
