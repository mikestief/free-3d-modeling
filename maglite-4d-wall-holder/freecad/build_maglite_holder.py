# -*- coding: utf-8 -*-
"""
Maglite 4D wall holder - parametric generator for FreeCAD.

Builds a one-piece wall holder for a 4-D-cell Maglite (the full-size
flashlight, ~375 mm long, 57 mm head, 39.6 mm barrel) that mounts with
Command Large adhesive strips (19 x 92 mm) - no screws, no wall damage.

One back plate, 72 x 138 mm, carries two features:

  - head cup:  at the top. The flashlight hangs head-up; the head's bottom
               edge rests on a ring seat and a 12 mm lip around the head
               stops it moving forward. Carries the full weight in shear,
               which is the only direction Command strips are rated for.
  - cradle:    110 mm lower. An open-front U around the barrel that stops
               the light swinging. Carries no weight.

Four strips run ACROSS the back (horizontally), their pull tabs sticking out
past the side edges, alternating left and right, so every tab can be reached
with the light hanging. One piece means one thing to level and stick, and
the cup and cradle are always lined up.

To take the light down: lift it ~15 mm so the head clears the lip, then
pull it straight out the front. To hang it: slide the barrel in through the
front slots, then lower the head into the lip. Lifting off *reduces* the
load on the strips - nothing ever pulls the plate away from the wall.

Prints flat on its back, so the strip face is the smooth bed side. No
supports: every feature is a fin standing straight up off the back plate.

Not affiliated with Mag Instrument; "Maglite" names the flashlight it fits.

Everything is driven by the PARAMS dict below. Change a number, re-run, and
the whole model rebuilds. The values are also written into a FreeCAD
Spreadsheet named "Params" inside each document as a record of what was
used.

Running it
----------
Headless (no GUI needed)::

    freecadcmd build_maglite_holder.py

Outputs land in ./exports as STEP, STL and 3MF. The Bambu Studio project
(exports/maglite_holder_x2d_petg.3mf) is refreshed in place with the new
mesh, keeping its printer, filament and print settings.

What it checks
--------------
  * fit          - a full flashlight probe (barrel + head) hangs in the
                   holder without touching; the barrel can slide out of the
                   front slots; the head can NOT slide out of the lip
                   (that is what holds it); the strips fit on the plate
                   with their tabs clear of its edges
  * structural   - plate, seat, lip, cradle-arm and gusset thickness, and
                   the load per strip against its rating
  * printability - downward-facing surfaces in print orientation, split into
                   true flat bridges and harmless progressive overhang
  * mesh health  - B-rep self-intersection, closed shell, and non-manifold
                   tessellation for every part

Print the fit coupon before the full holder.

Copyright (c) 2026 Oxidized Apps, LLC
SPDX-License-Identifier: MIT
"""

import os
import sys
import math
import time
import FreeCAD as App
import Part

# --------------------------------------------------------------------------
# Parameters
# --------------------------------------------------------------------------

PARAMS = {
    # --- the flashlight (Maglite 4-D-cell, measure yours) ------------------
    # Retail listings give barrel 39.6 mm and head 57 mm. Knurling makes a
    # caliper read slightly high; measure across the smooth band if you can.
    "barrel_d":       39.6,
    "head_d":         57.0,
    "light_len":      375.0,   # overall length, for the probe and spacing
    "head_len":       90.0,    # head from its bottom edge to the lens
    "light_mass":     1.25,    # kg with four alkaline D cells

    # --- clearances --------------------------------------------------------
    "barrel_clear":   1.5,     # radial, barrel in seat bore / cradle
    "head_clear":     1.5,     # radial, head inside the lip

    # --- head cup (upper piece) -------------------------------------------
    "plate_t":        4.0,     # back plate thickness
    "seat_t":         6.0,     # ring the head sits on
    "csink":          3.5,     # 45 deg countersink on the seat so the head's
                               # rounded bottom edge self-centres
    "lip_h":          12.0,    # lip height above the seat. The head must be
                               # lifted this far to come out the front
    "lip_t":          3.0,

    # --- cradle (lower U) -------------------------------------------------
    "cradle_drop":    110.0,   # seat top down to the top of the U. Longer
                               # steadies the light more but makes a taller
                               # part; 110 keeps it under 140 mm for small
                               # beds. Below the switch on a 4D either way:
                               # hang the light switch-forward, in the slot
    "cradle_h":       12.0,    # height of the U
    "cradle_wall":    3.5,     # U wall / arm thickness
    "cradle_arm":     12.0,    # how far the arms reach past the barrel axis
    "plate_tail":     4.0,     # plate below the U

    # --- gussets under the seat / cradle ----------------------------------
    "gusset_t":       4.0,
    "gusset_drop":    30.0,    # how far down the plate the gusset runs

    # --- Command strips ---------------------------------------------------
    # Command Large strips (refill or picture-hanging): 3/4 x 3-5/8 in.
    # The last ~22 mm is the non-stick pull tab, which must stick out past
    # the plate edge so you can pull it along the wall to remove the strip.
    # Strips run across the plate, tabs alternating left and right.
    "strips":         4,
    "strip_w":        19.0,
    "strip_len":      92.0,
    "strip_tab":      22.0,
    "strip_margin":   3.0,     # top/bottom strip to plate edge
    "tab_reach":      12.0,    # least tab that must stick out to grip
    "strip_rating":   1.8,     # kg in shear per strip - 3M rates 4 pairs of
                               # Large picture strips at 16 lb, i.e. ~1.8 kg
                               # per strip. Ratings assume smooth painted wall

    "corner_r":       5.0,     # plate corner radius

    # --- printer ----------------------------------------------------------
    "bed_x":          256.0,
    "bed_y":          256.0,
    "bed_z":          256.0,
    "printer_name":   "256mm bed",
    "density":        1.27,    # g/cm3, PETG
}


def _script_dir():
    """Folder this file lives in, whichever way it was invoked."""
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.path.abspath(os.getcwd())


HERE = _script_dir()
EXPORTS = os.path.join(HERE, "exports")
MESH_LOG = []


# --------------------------------------------------------------------------
# Derived geometry
#
# Built in USE orientation: Z is up the wall, Y points out of the wall, the
# back of the plate is the plane y = 0, the flashlight axis is x = 0,
# y = axis_y. export/print orientation is the same part laid on its back.
# --------------------------------------------------------------------------

def derive(p):
    d = dict(p)
    d["bore_r"] = p["barrel_d"] / 2.0 + p["barrel_clear"]
    d["lip_in_r"] = p["head_d"] / 2.0 + p["head_clear"]
    d["lip_out_r"] = d["lip_in_r"] + p["lip_t"]
    # The head's back sits against the plate front with only the clearance
    # between them, so the lip's back wall is the plate itself.
    d["axis_y"] = p["plate_t"] + d["lip_in_r"]
    d["slot_w"] = 2.0 * d["bore_r"]

    # z = 0 is the top of the lip, the top of the part.
    d["cup_top"] = 0.0
    d["seat_top"] = -p["lip_h"]
    d["seat_bot"] = d["seat_top"] - p["seat_t"]

    # Cradle: an open-front U further down the same plate.
    d["cradle_top"] = d["seat_top"] - p["cradle_drop"]
    d["cradle_bot"] = d["cradle_top"] - p["cradle_h"]
    d["cradle_out_r"] = d["bore_r"] + p["cradle_wall"]
    d["cradle_front"] = d["axis_y"] + p["cradle_arm"]
    d["cradle_back_wall"] = d["axis_y"] - d["bore_r"] - p["plate_t"]

    d["plate_h"] = -(d["cradle_bot"] - p["plate_tail"])
    d["strip_adh"] = p["strip_len"] - p["strip_tab"]
    # Strips run across: the plate must cover the adhesive but leave the
    # tab sticking out past the edge.
    d["plate_w"] = max(2.0 * d["lip_out_r"], 2.0 * d["cradle_out_r"],
                       d["strip_adh"] + 2.0)
    d["tab_out"] = p["strip_len"] - d["plate_w"]
    # Spread the strips evenly, top and bottom ones at the margins - the
    # top strip matters most, it takes the peel.
    n = p["strips"]
    span = d["plate_h"] - 2 * p["strip_margin"] - p["strip_w"]
    d["strip_pitch"] = span / (n - 1) if n > 1 else 0.0
    d["strip_gap"] = d["strip_pitch"] - p["strip_w"]
    d["strip_z"] = [-p["strip_margin"] - p["strip_w"] / 2.0 - i * d["strip_pitch"]
                    for i in range(n)]
    d["head_over_lip"] = p["head_d"] / 2.0 - d["slot_w"] / 2.0

    # Load: whole light on the strips in shear. The head sits axis_y out
    # from the wall, so it also tries to peel the top of the plate; estimate
    # that tension assuming the plate pivots on its bottom edge and the
    # strips resist over the top two-thirds.
    w = p["light_mass"] * 9.81
    d["shear_per_strip"] = p["light_mass"] / n
    d["peel_n"] = w * d["axis_y"] / (d["plate_h"] * 2.0 / 3.0)

    warn = []
    if p["plate_t"] < 3.0:
        warn.append("plate only %.1f mm" % p["plate_t"])
    if p["seat_t"] < 5.0:
        warn.append("seat only %.1f mm" % p["seat_t"])
    if p["lip_t"] < 2.5:
        warn.append("lip only %.1f mm" % p["lip_t"])
    if p["lip_h"] < 8.0:
        warn.append("lip %.0f mm - head may hop out if bumped" % p["lip_h"])
    if p["cradle_wall"] < 3.0:
        warn.append("cradle arms only %.1f mm" % p["cradle_wall"])
    if d["head_over_lip"] < 5.0:
        warn.append("head overhangs slot by only %.1f mm" % d["head_over_lip"])
    if d["cradle_back_wall"] < 3.0:
        warn.append("cradle back wall only %.1f mm" % d["cradle_back_wall"])
    if d["tab_out"] < p["tab_reach"]:
        warn.append("only %.0f mm of strip tab clears the plate edge"
                    % d["tab_out"])
    if d["strip_gap"] < 0:
        warn.append("%d strips do not fit down the plate" % n)
    if d["shear_per_strip"] > p["strip_rating"] / 2.0:
        warn.append("load %.2f kg/strip is over half the strip rating"
                    % d["shear_per_strip"])
    d["warnings"] = warn
    return d


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------

def box(l, w, h, x, y, z):
    return Part.makeBox(l, w, h, App.Vector(x, y, z))


def cyl_z(r, z0, h, y):
    """Vertical cylinder on the flashlight axis."""
    return Part.makeCylinder(r, h, App.Vector(0, y, z0))


def plate(w, h, t, z_bot, r):
    """Back plate with rounded corners (rounded in the wall plane)."""
    sl = box(w, t, h, -w / 2.0, 0, z_bot)
    edges = [e for e in sl.Edges
             if abs(e.BoundBox.YLength - t) < 1e-6 and e.BoundBox.XLength < 1e-6]
    return sl.makeFillet(r, edges) if r > 0 else sl


def d_slab(r, y_axis, z0, h):
    """'D' slab: a rectangle from the wall to the axis plus a half disc
    beyond it. Printed on its back this has no downward-facing surface,
    unlike a plain disc whose underside would overhang near the plate."""
    s = box(2 * r, y_axis, h, -r, 0, z0)
    return s.fuse(cyl_z(r, z0, h, y_axis)).removeSplitter()


def bore_and_slot(r, y_axis, z0, h, front=200.0):
    """Round bore on the axis plus a straight slot out the front, same width
    - the barrel slides in from the front."""
    return cyl_z(r, z0, h, y_axis).fuse(
        box(2 * r, front, h, -r, y_axis, z0)).removeSplitter()


def gusset_pair(x_in, t, y_out, z_top, drop):
    """Two triangular webs under a fin, from the plate out to y_out."""
    out = []
    for s in (-1, 1):
        x0 = x_in if s > 0 else -x_in - t
        pts = [App.Vector(x0, 0.5, z_top + 0.01), App.Vector(x0, y_out, z_top + 0.01),
               App.Vector(x0, 0.5, z_top - drop)]
        tri = Part.Face(Part.makePolygon(pts + [pts[0]]))
        out.append(tri.extrude(App.Vector(t, 0, 0)))
    return out[0].fuse(out[1])


def write_spreadsheet(doc, p):
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    sheet.set("A1", "parameter")
    sheet.set("B1", "value")
    row = 2
    for k in sorted(p.keys()):
        sheet.set("A%d" % row, str(k))
        sheet.set("B%d" % row, "'" + str(p[k]))
        row += 1
    return sheet


# --------------------------------------------------------------------------
# Builders
# --------------------------------------------------------------------------

def make_head_cup(d, plate_h):
    """Back plate of height plate_h (from the top of the lip down) with the
    head cup at its top. The holder uses the full plate; the coupon a short
    one."""
    ph = plate_h
    ay = d["axis_y"]
    body = plate(d["plate_w"], ph, d["plate_t"], d["cup_top"] - ph,
                 d["corner_r"])

    # Seat: D slab reaching to the lip's outside, bored for the barrel,
    # with a 45 deg countersink on top that centres the head.
    seat = d_slab(d["lip_out_r"], ay, d["seat_bot"], d["seat_t"])
    seat = seat.cut(bore_and_slot(d["bore_r"], ay, d["seat_bot"] - 1,
                                  d["seat_t"] + 2))
    cs = d["csink"]
    cone = Part.makeCone(d["bore_r"], d["bore_r"] + cs + 0.5, cs + 0.5,
                         App.Vector(0, ay, d["seat_top"] - cs))
    cone = cone.fuse(box(2 * (d["bore_r"] + cs + 0.5), 200, cs + 0.5,
                         -(d["bore_r"] + cs + 0.5), ay, d["seat_top"] - cs))
    seat = seat.cut(cone)

    # Lip: D ring around the head, open at the front by the slot width -
    # narrower than the head, so the head cannot come forward.
    lip = d_slab(d["lip_out_r"], ay, d["seat_top"], d["lip_h"])
    lip = lip.cut(cyl_z(d["lip_in_r"], d["seat_top"] - 1, d["lip_h"] + 2, ay))
    lip = lip.cut(box(d["slot_w"], 200, d["lip_h"] + 2, -d["slot_w"] / 2.0,
                      ay, d["seat_top"] - 1))

    # Gussets under the seat at its outer edges, clear of the barrel. They
    # reach out to the axis line, where the D slab's straight sides end.
    gx = d["lip_out_r"] - d["gusset_t"]
    gy = ay
    drop = min(d["gusset_drop"], ph - d["lip_h"] - d["seat_t"] - 2.0)
    gus = gusset_pair(gx, d["gusset_t"], gy, d["seat_bot"], drop)

    return body.fuse([seat, lip, gus]).removeSplitter()


def make_cradle(d):
    """Open-front U around the barrel, cradle_drop below the seat. Stops the
    light swinging; carries no weight. Gussets sit on top of it (there is
    only plate_tail of plate below)."""
    ay = d["axis_y"]
    ro = d["cradle_out_r"]
    zb = d["cradle_bot"]
    u = box(2 * ro, d["cradle_front"], d["cradle_h"], -ro, 0, zb)
    u = u.cut(bore_and_slot(d["bore_r"], ay, zb - 1, d["cradle_h"] + 2))
    # Round the outer front corners of the arms (vertical edges).
    try:
        edges = [e for e in u.Edges
                 if e.BoundBox.ZLength > d["cradle_h"] - 0.01
                 and abs(abs(e.BoundBox.XMin) - ro) < 1e-6
                 and abs(e.BoundBox.YMin - d["cradle_front"]) < 1e-6]
        if edges:
            u = u.makeFillet(min(2.0, d["cradle_wall"] - 0.5), edges)
    except Exception as exc:
        App.Console.PrintWarning("cradle fillet failed: %s\n" % exc)
    gx = d["bore_r"] + 0.5
    gt = ro - gx
    gy = d["cradle_front"] - 2.0
    rise = min(d["gusset_drop"], d["cradle_drop"] - d["seat_t"] - 2.0)
    # Negative drop: the web rises from the top of the U.
    gus = gusset_pair(gx, gt, gy, d["cradle_top"] - 0.02, -rise)
    return u.fuse(gus).removeSplitter()


def make_holder(d):
    """The one-piece holder: full plate + head cup + cradle."""
    return make_head_cup(d, d["plate_h"]).fuse(make_cradle(d)).removeSplitter()


def to_print(shape):
    """Lay a part on its back: wall-facing side on the bed, +Y -> +Z."""
    s = shape.copy()
    s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)
    bb = s.BoundBox
    s.translate(App.Vector(-bb.Center.x, -bb.Center.y, -bb.ZMin))
    return s


def build_parts(d):
    return {"maglite_holder": make_holder(d)}


def build_model(d):
    doc = App.newDocument("maglite_holder")
    write_spreadsheet(doc, PARAMS)
    parts = build_parts(d)
    objs = []
    for name, shp in parts.items():
        o = doc.addObject("Part::Feature", name)
        o.Shape = to_print(shp)
        objs.append(o)
    doc.recompute()
    return doc, objs, parts


def build_coupon(d):
    """Fit coupon: the head cup's seat and lip at full size on a short
    plate, ~30 g. Test on YOUR light: the barrel slides in through
    the front slot, the head drops into the lip and sits on the seat, and
    the head will not pull forward out of the lip. The cradle uses the same
    bore, so this proves it too."""
    doc = App.newDocument("fit_coupon")
    write_spreadsheet(doc, PARAMS)
    shp = make_head_cup(d, plate_h=d["lip_h"] + d["seat_t"] + 4.0)
    o = doc.addObject("Part::Feature", "fit_coupon")
    o.Shape = to_print(shp)
    doc.recompute()
    return doc, [o], shp


# --------------------------------------------------------------------------
# Export and checks
# --------------------------------------------------------------------------

LINEAR_DEFLECTION = 0.03
ANGULAR_DEFLECTION = math.radians(5.0)


def fine_mesh(shape, linear=None):
    import MeshPart
    return MeshPart.meshFromShape(
        Shape=shape,
        LinearDeflection=LINEAR_DEFLECTION if linear is None else linear,
        AngularDeflection=ANGULAR_DEFLECTION,
        Relative=False)


def export_all(objs):
    """STEP, STL and 3MF for every part, each in print orientation."""
    if not os.path.isdir(EXPORTS):
        os.makedirs(EXPORTS)
    import Import
    import Mesh
    meshes = {}
    for o in objs:
        t0 = time.time()
        stem = os.path.join(EXPORTS, o.Name)
        try:
            Import.export([o], stem + ".step")
        except Exception as exc:
            App.Console.PrintWarning("STEP export failed: %s\n" % exc)
        m = fine_mesh(o.Shape)
        m.write(stem + ".stl")
        try:
            mf = o.Document.addObject("Mesh::Feature", o.Name + "_mesh")
            mf.Mesh = m
            Mesh.export([mf], stem + ".3mf")
            o.Document.removeObject(mf.Name)
        except Exception as exc:
            App.Console.PrintWarning("3MF export failed: %s\n" % exc)
        MESH_LOG.append("%s %dk facets %.1fs"
                        % (o.Name, m.CountFacets / 1000.0, time.time() - t0))
        meshes[o.Name] = m
    return meshes


# Bambu Studio project for the X2D, hand-saved once with printer, filament and
# print settings, then kept in step with the geometry by
# refresh_bambu_project(). Add a setting here to force it on every run.
BAMBU_PROJECT = "maglite_holder_x2d_petg.3mf"
BAMBU_SETTINGS = {}


def refresh_bambu_project(mesh):
    """Swap the freshly built mesh into the saved Bambu project, in place.

    Bambu stores the part in 3D/Objects/object_1.model shifted down by its
    own bounding-box Z centre, and puts that shift back in the build item
    and instance transforms (3D/3dmodel.model build, and source_offset_z /
    assemble_item in Metadata/model_settings.config). Rewriting those keeps
    the printer, filament and print settings while the geometry follows
    PARAMS. Plate thumbnails are left as they were.
    """
    import re
    import json
    import zipfile
    path = os.path.join(EXPORTS, BAMBU_PROJECT)
    if not os.path.isfile(path):
        return "bambu project: none (%s not found)" % BAMBU_PROJECT
    zin = zipfile.ZipFile(path)
    files = [(i, zin.read(i.filename)) for i in zin.infolist()]
    zin.close()
    data = dict((i.filename, b.decode("utf-8") if i.filename.endswith(
        (".model", ".config", ".json", ".xml", ".rels")) else b)
        for i, b in files)

    objs = data["3D/Objects/object_1.model"]
    model = data["3D/3dmodel.model"]
    cfg = data["Metadata/model_settings.config"]
    pts, tris = mesh.Topology
    zs = [q.z for q in pts]
    zc = (min(zs) + max(zs)) / 2.0
    body = ["<mesh>", "    <vertices>"]
    body += ['     <vertex x="%.7g" y="%.7g" z="%.7g"/>' % (q.x, q.y, q.z - zc)
             for q in pts]
    body += ["    </vertices>", "    <triangles>"]
    body += ['     <triangle v1="%d" v2="%d" v3="%d"/>' % t for t in tris]
    body += ["    </triangles>", "   </mesh>"]
    a = objs.index("<mesh>")
    b = objs.index("</mesh>", a) + len("</mesh>")
    objs = objs[:a] + "\n".join(body) + objs[b:]

    zt = "%.9g" % zc
    # Build item and instance: "1 0 0 0 1 0 0 0 1 X Y Z" - replace Z only.
    model = re.sub(r'(<item [^>]*transform="1 0 0 0 1 0 0 0 1 [-\d.e]+ [-\d.e]+ )'
                   r'[-\d.e]+"', r'\g<1>%s"' % zt, model)
    cfg = re.sub(r'(<assemble_item [^>]*instance_id="0" transform="1 0 0 0 1 0 0 '
                 r'0 1 [-\d.e]+ [-\d.e]+ )[-\d.e]+"', r'\g<1>%s"' % zt, cfg)
    cfg = re.sub(r'(key="source_offset_z" value=")[-\d.e]+', r'\g<1>%s' % zt, cfg)
    cfg = re.sub(r'(face_count=")\d+', r'\g<1>%d' % len(tris), cfg)
    # Every Bambu save stamps the saver's account id into the project; this
    # file is published, so blank it on every run.
    model = re.sub(r'(<metadata name="DesignerUserId">)[^<]*(</metadata>)',
                   r'\1\2', model)

    if BAMBU_SETTINGS:
        ps = json.loads(data["Metadata/project_settings.config"])
        ps.update(BAMBU_SETTINGS)
        data["Metadata/project_settings.config"] = json.dumps(ps, indent=4)
    data["3D/Objects/object_1.model"] = objs
    data["3D/3dmodel.model"] = model
    data["Metadata/model_settings.config"] = cfg

    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for info, _ in files:
            v = data[info.filename]
            z.writestr(info, v.encode("utf-8") if isinstance(v, str) else v)
    os.replace(tmp, path)
    return "bambu project: %s refreshed (%dk facets%s)" % (
        BAMBU_PROJECT, len(tris) / 1000.0,
        "".join(", %s=%s" % kv for kv in sorted(BAMBU_SETTINGS.items())))


def light_probe(d, seat_top):
    """The flashlight hanging in place: head bottom on the seat's top face
    (countersink ignored - the probe sits a hair higher than the real head,
    which is the conservative direction for a clearance check)."""
    ay = d["axis_y"]
    head = cyl_z(d["head_d"] / 2.0, seat_top + 0.05, d["head_len"], ay)
    barrel = cyl_z(d["barrel_d"] / 2.0,
                   seat_top - (d["light_len"] - d["head_len"]),
                   d["light_len"] - d["head_len"] + 0.1, ay)
    return head.fuse(barrel)


def sweep_forward(r, ay, z0, h):
    """Volume a cylinder of radius r sweeps moving straight out the front."""
    return cyl_z(r, z0, h, ay).fuse(box(2 * r, 300, h, -r, ay, z0))


def check_fits(d, parts):
    issues, notes = [], []
    h = parts["maglite_holder"]
    ay = d["axis_y"]

    # The light hanging in place, head on the seat, barrel through the U.
    v = h.common(light_probe(d, d["seat_top"])).Volume
    if v > 0.5:
        issues.append("light hanging in holder: INTERFERENCE %.1f mm3" % v)

    # Barrel slides out the front, through both the seat slot and the U.
    v = h.common(sweep_forward(d["barrel_d"] / 2.0, ay, -400, 400)).Volume
    if v > 0.5:
        issues.append("barrel cannot slide out the front slots (%.1f mm3)" % v)

    # The head must NOT slide out forward while seated - that is the
    # retention. Then lifted by lip_h, it must come free.
    seated = sweep_forward(d["head_d"] / 2.0, ay, d["seat_top"] + 0.05, 5.0)
    blocked = h.common(seated).Volume
    if blocked < 1.0:
        issues.append("head is NOT retained - it can slide out the front")
    else:
        notes.append("head retained by lip (%.0f mm3 of lip in its way)"
                     % blocked)
    lifted = sweep_forward(d["head_d"] / 2.0, ay, d["cup_top"] + 0.05, 20.0)
    if h.common(lifted).Volume > 0.5:
        issues.append("head cannot leave even when lifted over the lip")
    else:
        notes.append("comes out after a %.0f mm lift" % d["lip_h"])

    # Strips: inside the plate top to bottom, not overlapping, adhesive
    # covered across the width, tab sticking out past the edge.
    zs = d["strip_z"]
    sw = d["strip_w"]
    if zs[0] + sw / 2.0 > 0 or zs[-1] - sw / 2.0 < -d["plate_h"]:
        issues.append("strips run off the plate")
    if d["strip_gap"] < 0:
        issues.append("strips overlap (gap %.1f mm)" % d["strip_gap"])
    if d["strip_adh"] > d["plate_w"]:
        issues.append("strip adhesive %.0f mm wider than plate %.0f"
                      % (d["strip_adh"], d["plate_w"]))
    if d["tab_out"] < d["tab_reach"]:
        issues.append("strip tab only %.0f mm past plate edge" % d["tab_out"])
    return issues, notes


def overhangs(shape, limit_deg=45.0, z_tol=0.05, min_area=5.0, samples=7):
    """Downward-facing surfaces: (flat bridges, curved progressive)."""
    flat, curved = [], []
    zmin = shape.BoundBox.ZMin
    thr = -math.cos(math.radians(limit_deg))
    for f in shape.Faces:
        bb = f.BoundBox
        if abs(bb.ZMax - zmin) < z_tol or f.Area < min_area:
            continue
        try:
            us, ue, vs, ve = f.ParameterRange
        except Exception:
            continue
        if isinstance(f.Surface, Part.Plane):
            try:
                nz = f.normalAt((us + ue) / 2.0, (vs + ve) / 2.0).z
            except Exception:
                continue
            if nz < thr:
                flat.append((f.Area, bb.ZMin, bb.XLength, bb.YLength))
        else:
            bad = tot = 0
            for i in range(samples):
                for j in range(samples):
                    u = us + (ue - us) * (i + 0.5) / samples
                    v = vs + (ve - vs) * (j + 0.5) / samples
                    try:
                        nz = f.normalAt(u, v).z
                    except Exception:
                        continue
                    tot += 1
                    if nz < thr:
                        bad += 1
            if tot and bad:
                est = f.Area * bad / float(tot)
                if est >= min_area:
                    curved.append((est, bb.ZMin, bb.XLength, bb.YLength))
    flat.sort(key=lambda r: -r[0])
    curved.sort(key=lambda r: -r[0])
    return flat, curved


def watertight(shape, label):
    notes = []
    try:
        shape.check(True)
        brep_errs = 0
    except Exception as exc:
        brep_errs = str(exc).count("Error in")
    if brep_errs:
        notes.append("%d B-rep self-intersections" % brep_errs)
    if len(shape.Solids) != 1:
        notes.append("%d solids (expected 1)" % len(shape.Solids))
    if not shape.isClosed():
        notes.append("open shell")
    m = fine_mesh(shape)
    if m.hasNonManifolds():
        notes.append("mesh NON-MANIFOLD")
    if m.hasSelfIntersections():
        notes.append("mesh self-intersects")
    if not m.isSolid():
        notes.append("mesh not solid")
    return "%s: %s" % (label, "watertight" if not notes else "; ".join(notes))


def run():
    del MESH_LOG[:]
    d = derive(PARAMS)
    report = []
    doc, objs, parts = build_model(d)
    doc.saveAs(os.path.join(HERE, "maglite_holder.FCStd"))
    meshes = export_all(objs)
    try:
        bambu_note = refresh_bambu_project(meshes["maglite_holder"])
    except Exception as exc:
        bambu_note = "bambu project: REFRESH FAILED (%s)" % exc

    bed = (PARAMS["bed_x"], PARAMS["bed_y"], PARAMS["bed_z"])
    total_g = 0.0
    for o in objs:
        bb = o.Shape.BoundBox
        g = o.Shape.Volume / 1000.0 * PARAMS["density"]
        total_g += g
        fits = bb.XLength <= bed[0] and bb.YLength <= bed[1] \
            and bb.ZLength <= bed[2]
        report.append("%-12s print bbox X=%.1f Y=%.1f Z=%.1f  ~%.0f g PETG  "
                      "bed (%s): %s"
                      % (o.Name, bb.XLength, bb.YLength, bb.ZLength, g,
                         PARAMS["printer_name"], "OK" if fits else "TOO BIG"))
    report.append("total ~%.0f g PETG" % total_g)
    report.append("light axis %.1f mm off the wall; head overlaps slot by "
                  "%.1f mm each side" % (d["axis_y"], d["head_over_lip"]))
    report.append("strips: %d across, %.1f mm pitch, %.1f mm gaps, tabs %.0f mm "
                  "past the edge; centres %s mm below the top"
                  % (PARAMS["strips"], d["strip_pitch"], d["strip_gap"],
                     d["tab_out"], ", ".join("%.0f" % -z for z in d["strip_z"])))

    if d["warnings"]:
        report.append("WARNINGS: " + "; ".join(d["warnings"]))
    else:
        report.append("structural checks: clear (plate=%.1f seat=%.1f lip=%.1f "
                      "cradle arms=%.1f cradle back=%.1f)"
                      % (PARAMS["plate_t"], PARAMS["seat_t"], PARAMS["lip_t"],
                         PARAMS["cradle_wall"], d["cradle_back_wall"]))
    report.append("strip load: %.2f kg/strip shear on %d strips (rating %.1f, "
                  "x%.1f margin); ~%.1f N peel at plate top"
                  % (d["shear_per_strip"], PARAMS["strips"],
                     PARAMS["strip_rating"],
                     PARAMS["strip_rating"] / d["shear_per_strip"],
                     d["peel_n"]))

    issues, notes = check_fits(d, parts)
    report.append("fit check: %s" % ("all probes clear" if not issues
                                     else "; ".join(issues)))
    if notes:
        report.append("retention: " + "; ".join(notes))

    for o in objs:
        report.append(watertight(o.Shape, "%s mesh" % o.Name))
        flat, curved = overhangs(o.Shape)
        report.append("  %s flat ceilings: %s; curved overhang: %s" % (
            o.Name,
            "none" if not flat else "; ".join(
                "%.0f mm2 @ z=%.1f (%.0f x %.0f)" % r for r in flat[:5]),
            "none" if not curved else "; ".join(
                "~%.0f mm2 @ z=%.1f" % (r[0], r[1]) for r in curved[:5])))

    cp_doc, cp_objs, _ = build_coupon(d)
    cp_doc.saveAs(os.path.join(HERE, "fit_coupon.FCStd"))
    export_all(cp_objs)
    c = cp_objs[0].Shape
    cb = c.BoundBox
    report.append(watertight(c, "coupon mesh"))
    flat, curved = overhangs(c)
    report.append("  coupon flat ceilings: %s" % ("none" if not flat else
                                                   len(flat)))
    report.append("coupon bbox X=%.1f Y=%.1f Z=%.1f  ~%.0f g"
                  % (cb.XLength, cb.YLength, cb.ZLength,
                     c.Volume / 1000.0 * PARAMS["density"]))
    report.append("meshes: " + "; ".join(MESH_LOG))
    report.append(bambu_note)
    return "\n".join(report)


# --------------------------------------------------------------------------
# Entry point: `freecadcmd build_maglite_holder.py`
# --------------------------------------------------------------------------

def _main():
    report = run()
    print(report)
    sys.stdout.flush()
    return report


def _invoked_as_script():
    """freecadcmd sets __name__ to the basename, so check argv instead."""
    if __name__ == "__main__":
        return True
    try:
        me = os.path.basename(__file__)
    except NameError:
        return False
    return any(os.path.basename(a) == me for a in sys.argv[1:])


if _invoked_as_script():
    _main()
