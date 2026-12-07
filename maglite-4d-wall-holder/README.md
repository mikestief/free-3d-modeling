# Maglite 4D Wall Holder

A one-piece wall holder for a full-size 4-D-cell Maglite. It sticks up with
Command adhesive strips, so there are no screws and no holes in the wall. The
flashlight hangs head-up. The head rests in a cup at the top, and a 12 mm lip
stops it falling forward. A U cradle lower down the same plate stops it
swinging. To grab it, lift it about 15 mm and pull it out the front.

<img src="images/maglite-4d-wall-holder.png" alt="Maglite 4D wall holder" width="620">

Holds **one 4-D-cell Maglite** (57 mm head, 39.6 mm barrel). The weight only
ever pulls *down* the wall, which is the direction Command strips are rated
for. Lifting the light out takes load off the strips instead of prying the
holder away from the wall. Prints in one piece, flat on its back, with no
supports.

| | |
|---|---|
| Size | 72 × 138 × 59 mm |
| Print time | 1 h 47 m on a Bambu X2D (0.20 mm Standard) |
| Material | ~44 g PETG (14.6 m) |
| Supports | None |
| Bed needed | 150 × 150 mm or larger |
| Mounting | 4 Command **Large** strips (19 × 92 mm) |
| Status | ✅ Printed |

## Print these

- **[`freecad/exports/fit_coupon.3mf`](freecad/exports/fit_coupon.3mf)** —
  print this first. ~30 g. It is the head cup's seat and lip at full size on a
  short plate. Slide your light's barrel in through the front slot and drop
  the head in. If it sits down on the seat and won't pull forward out of the
  lip, the holder will fit, because the lower cradle uses the same bore.
- **[`freecad/exports/maglite_holder_x2d_petg.3mf`](freecad/exports/maglite_holder_x2d_petg.3mf)** —
  the holder, as a Bambu Studio project: Bambu Lab X2D, 0.4 nozzle, PETG
  Basic, 0.20 mm Standard, already oriented on the plate. Open it, check the
  filament slot, and slice. This is the setup the reference print used.
- **[`freecad/exports/maglite_holder.3mf`](freecad/exports/maglite_holder.3mf)** —
  the holder as plain geometry, for any other printer or slicer.

STL and STEP versions are alongside them in
[`freecad/exports/`](freecad/exports/). Print in PETG. The back is the bed
side, so it comes out flat and smooth for the strips.

## Hang it

1. Clean the wall with rubbing alcohol (not a household cleaner) and let it
   dry.
2. Put 4 strips **across** the back, evenly spaced from top to bottom. The
   adhesive just covers the plate's width, and the pull tab sticks out about
   20 mm past the side edge. Alternate the tabs left, right, left, right.
3. Press the holder on the wall, check it's plumb, and hold it firmly for
   30 seconds.
4. **Wait 1 hour** before hanging the light, so the adhesive can set.
5. Turn the light so the switch faces you. Slide the barrel in through both
   front slots, then lower the head into the cup.

To take the holder down, pull each tab slowly **sideways along the wall**,
not out toward you.

## Change it

Everything is driven by a parameter dict at the top of
[`freecad/build_maglite_holder.py`](freecad/build_maglite_holder.py): barrel
and head diameter, clearances, lip height, how far down the cradle sits,
number of strips. Change a number, re-run, and every output file rebuilds.

**[Full documentation, tolerances, and design notes →](freecad/README.md)**

---

Not affiliated with Mag Instrument; "Maglite" just names the flashlight this
fits. Printed parts are not toys. An adhesive-mounted holder can let go;
see the [safety notes](../README.md#safety). Provided as-is, with no warranty.

Part of a collection of free 3D models — [see them all](../README.md).
MIT licensed; free for personal and commercial use.
