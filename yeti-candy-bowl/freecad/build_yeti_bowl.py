# -*- coding: utf-8 -*-
"""
Yeti candy bowl - parametric two-colour generator for FreeCAD.

Builds an abominable-snowman candy bowl in two colours, white and blue,
for a multi-material printer (AMS / MMU / tool changer):

  - white: the bowl itself - a flared round pot whose rim is a crown of
    shaggy fur tufts, with white eyes and a white toothy grin showing
    through the face
  - blue:  a face mask inlaid flush into the front wall (with a fur
    hairline along its top edge), round pupils, the inside of the mouth,
    two three-toed feet at the base, and frosted tips on every rim tuft

As shipped: ~154 mm across the rim, 110 mm tall to the tuft tips, about
1.2 litres of candy space. The design is original - a generic yeti, not any
particular film or TV character.

Colour is done by inlay, not by raised decals: every blue feature on the
wall is cut into the white wall and filled by a blue body occupying exactly
the same space, so the outside surface stays smooth and nothing overhangs.
The two bodies are exported as separate objects in one 3MF; assign white
and blue filament to them in the slicer.

Everything is driven by the PARAMS dict below. Change a number, re-run, and
the whole model rebuilds. The values are also written into a FreeCAD
Spreadsheet named "Params" inside the document as a record of what was used.

Running it
----------
Headless (no GUI needed)::

    freecadcmd build_yeti_bowl.py

Or from the Python console inside FreeCAD::

    import sys; sys.path.insert(0, "/path/to/this/folder")
    import build_yeti_bowl; print(build_yeti_bowl.run())

Outputs land in ./exports as STEP, STL and 3MF.

What it checks
--------------
  * fit          - a hand-sized probe passes through the rim opening, a
                   full-size candy bar lies flat on the floor, and the white
                   and blue bodies do not overlap each other at all
  * structural   - wall thickness measured normal to the flared wall, and
                   the white skin left behind every inlay pocket
  * printability - downward-facing surfaces, split into true flat bridges
                   and harmless progressive overhang (on the two bodies
                   fused, since that is what the printer actually builds)
  * mesh health  - B-rep self-intersection, closed shell, and non-manifold
                   tessellation for each body, because a slicer rejects those

Print the colour coupon before committing to the full bowl.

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
    # --- bowl shape -------------------------------------------------------
    # Outer profile as (radius, height) control points, bottom to top. The
    # bowl flares outward going up; keep the steepest step under ~40 deg
    # from vertical so the outside never becomes an overhang.
    "profile": [(52.0, 0.0), (61.0, 20.0), (69.0, 45.0),
                (74.0, 72.0), (76.5, 100.0)],
    "body_h":         100.0,   # height of the solid rim, below the tufts
    "wall_t":         4.0,     # horizontal wall thickness. Pair with 5
                               # wall loops (BAMBU_SETTINGS) so it prints
                               # solid; thinner walls on sparse infill flex
                               # and let light through white PETG
    "floor_t":        3.0,     # floor thickness
    "floor_fillet":   10.0,    # inside floor-to-wall round, easy to scoop

    # --- fur tufts around the rim ----------------------------------------
    "n_tufts":        18,
    "tuft_h":         10.0,    # tuft height above body_h
    "tuft_tip_blue":  True,    # frost the top of each tuft blue
    "tip_frac":       0.45,    # fraction of tuft height that is blue

    # --- inlays -----------------------------------------------------------
    "inlay_depth":    1.2,     # how far blue cuts into the white wall.
                               # 1.2 mm = 6 layers at 0.2 mm, enough for
                               # solid colour with no white grinning through
    "face_z":         62.0,    # centre height of the face mask
    "face_rx":        40.0,    # face mask half-width
    "face_ry":        31.0,    # face mask half-height
    "n_bangs":        5,       # white fur spikes over the top of the mask
    "bang_h":         9.0,
    "eye_dx":         15.0,    # eye centre offset from mid-line
    "eye_z":          70.0,
    "eye_rx":         7.5,
    "eye_ry":         9.5,
    "pupil_r":        3.8,
    "pupil_dz":       -2.0,    # pupils sit low in the eye - looking at you
    "mouth_z":        52.0,    # top (flat) edge of the grin
    "mouth_rx":       24.0,
    "mouth_ry":       14.0,
    "n_teeth":        6,       # white upper teeth
    "tooth_len":      7.0,

    # --- feet -------------------------------------------------------------
    "feet":           True,
    "foot_dx":        22.0,    # foot centre offset from mid-line
    "foot_rx":        15.0,
    "foot_ry":        18.0,
    "foot_reach":     20.0,    # how far toes stick out past the base
    "foot_h":         8.0,
    "toe_r":          6.0,

    # --- what it holds (fit probes) ---------------------------------------
    "hand_d":         95.0,    # adult hand reaching in, knuckles across
    "bar_l":          95.0,    # biggest candy bar lying flat on the floor
    "bar_w":          40.0,
    "bar_t":          12.0,

    # --- printer ----------------------------------------------------------
    "bed_x":          256.0,
    "bed_y":          256.0,
    "bed_z":          256.0,
    "printer_name":   "256mm bed",
    "density":        1.27,    # g/cm3, PETG (as set up in the X2D project file)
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
# --------------------------------------------------------------------------

def derive(p):
    d = dict(p)
    prof = list(p["profile"])
    top_z = p["body_h"] + p["tuft_h"]
    # Extend the profile straight up along its last slope through the tufts.
    (r1, z1), (r2, z2) = prof[-2], prof[-1]
    slope = (r2 - r1) / (z2 - z1)
    prof_full = prof + [(r2 + slope * (top_z - z2), top_z)]
    d["profile_full"] = prof_full
    d["top_z"] = top_z
    d["r_top"] = prof_full[-1][0]
    d["r_base"] = prof[0][0]

    # Steepest flare - sets the true (normal) wall thickness.
    max_ang = 0.0
    for (ra, za), (rb, zb) in zip(prof_full[:-1], prof_full[1:]):
        max_ang = max(max_ang, math.degrees(math.atan2(abs(rb - ra), zb - za)))
    d["max_flare_deg"] = max_ang
    cosf = math.cos(math.radians(max_ang))
    d["wall_normal"] = p["wall_t"] * cosf
    d["skin_normal"] = (p["wall_t"] - p["inlay_depth"]) * cosf
    d["tuft_pitch"] = 2.0 * math.pi * d["r_top"] / p["n_tufts"]
    d["tip_z"] = top_z - p["tuft_h"] * p["tip_frac"]
    d["rim_inner_r"] = d["r_top"] - p["wall_t"]

    w = []
    if max_ang > 40.0:
        w.append("flare %.0f deg - outside wall will overhang" % max_ang)
    if d["wall_normal"] < 2.0:
        w.append("wall only %.2f mm thick normal to surface" % d["wall_normal"])
    if d["skin_normal"] < 1.2:
        w.append("white skin behind inlay only %.2f mm" % d["skin_normal"])
    if p["floor_t"] < 2.0:
        w.append("floor only %.1f mm" % p["floor_t"])
    if p["pupil_r"] * 2 < 2.0:
        w.append("pupils narrower than 2 mm will not print cleanly")
    d["warnings"] = w
    return d


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------

def box(l, w, h, x, y, z):
    return Part.makeBox(l, w, h, App.Vector(x, y, z))


def revolve_profile(pts, inset=0.0, z_floor=0.0):
    """Solid of revolution under a smooth radius(z) curve.

    pts are (r, z) control points; inset shrinks every radius, which is how
    the cavity and the inlay zone are derived from the one outer profile.
    """
    vs = [App.Vector(r - inset, 0, z) for r, z in pts]
    spline = Part.BSplineCurve()
    spline.interpolate(vs)
    edge = spline.toShape()
    z0 = pts[0][1]
    z1 = pts[-1][1]
    e_bot = Part.makeLine(App.Vector(0, 0, z0), vs[0])
    e_top = Part.makeLine(vs[-1], App.Vector(0, 0, z1))
    e_ax = Part.makeLine(App.Vector(0, 0, z1), App.Vector(0, 0, z0))
    face = Part.Face(Part.Wire([e_bot, edge, e_top, e_ax]))
    solid = face.revolve(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 360)
    solid = Part.Solid(Part.Shell(solid.Faces)) if solid.ShapeType != "Solid" \
        else solid
    if z_floor > z0:
        solid = solid.cut(box(400, 400, z_floor - z0, -200, -200, z0 - 0.001))
    return solid


def ellipse_face(cx, cy, rx, ry):
    """Filled ellipse in the XY sketch plane."""
    if rx >= ry:
        e = Part.Ellipse(App.Vector(cx, cy, 0), rx, ry)
        return Part.Face(Part.Wire(e.toShape()))
    e = Part.Ellipse(App.Vector(cx, cy, 0), ry, rx)
    f = Part.Face(Part.Wire(e.toShape()))
    f.rotate(App.Vector(cx, cy, 0), App.Vector(0, 0, 1), 90)
    return f


def poly_face(pts):
    vs = [App.Vector(x, y, 0) for x, y in pts]
    return Part.Face(Part.makePolygon(vs + [vs[0]]))


def front_prism(face2d, depth=200.0):
    """Extrude face art drawn as (x, z) into a prism through the front wall.

    The art is drawn in XY with sketch-y meaning height; rotating +90 deg
    about X sends sketch-y to world Z and the extrusion to world -Y, so the
    prism pierces only the front half of the bowl.
    """
    pr = face2d.extrude(App.Vector(0, 0, depth))
    pr.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 90)
    return pr


# --------------------------------------------------------------------------
# Builders
# --------------------------------------------------------------------------

def make_shell(d):
    """White bowl before inlays: outer solid minus filleted cavity."""
    outer = revolve_profile(d["profile_full"])
    cav_pts = [(r, z) for r, z in d["profile_full"]]
    cavity = revolve_profile(cav_pts, inset=d["wall_t"], z_floor=d["floor_t"])
    # Lift the cavity top a touch so it opens cleanly through the rim.
    cavity = cavity.fuse(Part.makeCylinder(d["rim_inner_r"] + 5, 5,
                                           App.Vector(0, 0, d["top_z"] - 0.01)))
    cavity = cavity.removeSplitter()
    fl = []
    for e in cavity.Edges:
        bb = e.BoundBox
        if abs(bb.ZMax - d["floor_t"]) < 0.01 and abs(bb.ZMin - d["floor_t"]) < 0.01 \
                and bb.XLength > 10:
            fl.append(e)
    if fl and d["floor_fillet"] > 0:
        try:
            cavity = cavity.makeFillet(d["floor_fillet"], fl)
        except Exception as exc:
            App.Console.PrintWarning("floor fillet failed: %s\n" % exc)
    return outer, outer.cut(cavity)


def make_tuft_notches(d):
    """V notches between rim tufts, one triangular prism per gap."""
    w = d["tuft_pitch"]
    top = d["top_z"] + 1.0
    over = (top - d["top_z"]) * w / d["tuft_h"]
    pts = [App.Vector(-(w + over) / 2.0, 0, top),
           App.Vector((w + over) / 2.0, 0, top),
           App.Vector(0, 0, d["body_h"])]
    tri = Part.Face(Part.makePolygon(pts + [pts[0]]))
    prism = tri.extrude(App.Vector(0, 120, 0))
    prism.translate(App.Vector(0, 20, 0))
    notches = []
    for i in range(d["n_tufts"]):
        # Offset half a pitch so a tuft, not a notch, sits dead centre front.
        ang = 360.0 * (i + 0.5) / d["n_tufts"]
        n = prism.copy()
        n.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), ang)
        notches.append(n)
    return Part.makeCompound(notches)


def face_art(d):
    """Blue face-mask artwork as a 2D face (x, height)."""
    mask = ellipse_face(0, d["face_z"], d["face_rx"], d["face_ry"])
    # Fur hairline: white V spikes cut down into the mask's top edge.
    top = d["face_z"] + d["face_ry"]
    n = d["n_bangs"]
    span = d["face_rx"] * 1.3
    bw = span / n
    for i in range(n):
        cx = -span / 2.0 + bw * (i + 0.5)
        yt = d["face_z"] + d["face_ry"] * math.sqrt(
            max(0.0, 1 - (cx / d["face_rx"]) ** 2)) + 2.0
        mask = mask.cut(poly_face([(cx - bw / 2.0, yt), (cx + bw / 2.0, yt),
                                   (cx, yt - d["bang_h"] - 2.0)]))
    # Eyes: white shows through, blue pupils inside.
    pupils = []
    for s in (-1, 1):
        ex = s * d["eye_dx"]
        mask = mask.cut(ellipse_face(ex, d["eye_z"], d["eye_rx"], d["eye_ry"]))
        pupils.append(Part.Face(Part.Wire(Part.makeCircle(
            d["pupil_r"], App.Vector(ex - s * 1.0, d["eye_z"] + d["pupil_dz"], 0)))))
    # Grin: lower half-ellipse is white, blue triangles rise from its bottom
    # leaving a row of white upper teeth.
    mouth = ellipse_face(0, d["mouth_z"], d["mouth_rx"], d["mouth_ry"]).common(
        poly_face([(-100, d["mouth_z"]), (100, d["mouth_z"]),
                   (100, d["mouth_z"] - 100), (-100, d["mouth_z"] - 100)]))
    nt = d["n_teeth"]
    tw = 2.0 * d["mouth_rx"] / nt
    gaps = []
    for i in range(nt + 1):
        gx = -d["mouth_rx"] + tw * i
        gaps.append(poly_face([(gx - tw / 2.0, d["mouth_z"] - 40),
                               (gx + tw / 2.0, d["mouth_z"] - 40),
                               (gx + tw / 2.0, d["mouth_z"] - d["tooth_len"] - 1.5),
                               (gx, d["mouth_z"] - 1.5),
                               (gx - tw / 2.0, d["mouth_z"] - d["tooth_len"] - 1.5)]))
    teeth = mouth
    for g in gaps:
        teeth = teeth.cut(g)
    mask = mask.cut(teeth)
    art = mask
    for pu in pupils:
        art = art.fuse(pu)
    return art.removeSplitter()


def make_feet(d, outer):
    feet = []
    for s in (-1, 1):
        cx = s * d["foot_dx"]
        cy = -(d["r_base"] + d["foot_reach"] - d["foot_ry"])
        f = ellipse_face(cx, cy, d["foot_rx"], d["foot_ry"])
        for k in (-1, 0, 1):
            ang = math.radians(-90 + k * 32)
            tx = cx + (d["foot_rx"] * 0.8) * math.cos(ang) * 1.1
            ty = cy + d["foot_ry"] * math.sin(ang) * 0.95
            f = f.fuse(Part.Face(Part.Wire(Part.makeCircle(
                d["toe_r"], App.Vector(tx, ty, 0)))))
        feet.append(f.extrude(App.Vector(0, 0, d["foot_h"])))
    solid = feet[0].fuse(feet[1]).removeSplitter()
    return solid.cut(outer)


def write_spreadsheet(doc, p):
    sheet = doc.addObject("Spreadsheet::Sheet", "Params")
    sheet.set("A1", "parameter")
    sheet.set("B1", "value")
    row = 2
    for k in sorted(p.keys()):
        v = p[k]
        sheet.set("A%d" % row, str(k))
        sheet.set("B%d" % row, "'" + str(v))
        row += 1
    return sheet


def build_parts(d):
    """Return (white, blue, outer, cavity_volume) as solids."""
    outer, shell = make_shell(d)
    shell = shell.cut(make_tuft_notches(d))

    zone = revolve_profile(d["profile_full"]).cut(
        revolve_profile(d["profile_full"], inset=d["inlay_depth"]))
    blue = front_prism(face_art(d)).common(zone)
    blue = blue.common(shell)

    if d["tuft_tip_blue"]:
        tips = shell.common(box(400, 400, 50, -200, -200, d["tip_z"]))
        blue = blue.fuse(tips)
    if d["feet"]:
        blue = blue.fuse(make_feet(d, outer))
    blue = blue.removeSplitter()
    white = shell.cut(blue).removeSplitter()

    cap = Part.makeCylinder(500, d["body_h"] - d["floor_t"],
                            App.Vector(0, 0, d["floor_t"]))
    hollow = outer.common(cap).cut(shell).Volume
    return white, blue, hollow


def build_model():
    d = derive(PARAMS)
    doc = App.newDocument("yeti_bowl")
    write_spreadsheet(doc, PARAMS)
    white, blue, hollow = build_parts(d)
    wo = doc.addObject("Part::Feature", "yeti_white")
    wo.Shape = white
    bo = doc.addObject("Part::Feature", "yeti_blue")
    bo.Shape = blue
    doc.recompute()
    return doc, [wo, bo], d, hollow


def build_coupon(d, white, blue):
    """Colour coupon: the face panel of the real bowl, cut out at full size.

    No part of this bowl fits around an object you own, so the coupon tests
    what actually can go wrong on a two-colour print: filament assignment,
    colour bleed into the 1.2 mm inlay, whether the 2 mm teeth and pupils
    come out crisp, and the frosted tuft tips. It includes a slab of floor
    so it stands up while printing (70 x 68 mm footprint).
    """
    cut = box(70, d["r_top"] - 10, 200, -35, -d["r_top"] - 10, -1)
    doc = App.newDocument("colour_coupon")
    w = doc.addObject("Part::Feature", "coupon_white")
    w.Shape = white.common(cut).removeSplitter()
    b = doc.addObject("Part::Feature", "coupon_blue")
    b.Shape = blue.common(cut).removeSplitter()
    doc.recompute()
    return doc, [w, b]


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


def write_3mf_assembly(path, named_meshes, assembly_name):
    """Write a 3MF whose single build item is ONE object made of parts.

    FreeCAD's own 3MF export writes each mesh as a separate build item, and
    slicers then treat the blue body as its own object - a set of floating
    islands (feet, face, tuft tips) that fails with "empty layer" errors.
    Here each colour is a mesh object, and one parent object references both
    as <components>; Bambu Studio / OrcaSlicer / PrusaSlicer load that as a
    single object with one part per colour, ready for per-part filament.
    """
    import zipfile
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="en-US" '
           'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
           '<metadata name="Title">%s</metadata>' % assembly_name,
           '<resources>']
    ids = []
    for i, (name, m) in enumerate(named_meshes, start=1):
        pts, tris = m.Topology
        out.append('<object id="%d" name="%s" type="model"><mesh><vertices>'
                   % (i, name))
        out.extend('<vertex x="%.5f" y="%.5f" z="%.5f"/>' % (p.x, p.y, p.z)
                   for p in pts)
        out.append('</vertices><triangles>')
        out.extend('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in tris)
        out.append('</triangles></mesh></object>')
        ids.append(i)
    parent = len(ids) + 1
    out.append('<object id="%d" name="%s" type="model"><components>'
               % (parent, assembly_name))
    out.extend('<component objectid="%d"/>' % i for i in ids)
    out.append('</components></object></resources>')
    out.append('<build><item objectid="%d"/></build></model>' % parent)
    rels = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/'
            '2006/relationships"><Relationship Target="/3D/3dmodel.model" '
            'Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/'
            '2013/01/3dmodel"/></Relationships>')
    ctypes = ('<?xml version="1.0" encoding="UTF-8"?>'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
              'content-types"><Default Extension="rels" ContentType='
              '"application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="model" ContentType='
              '"application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
              '</Types>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ctypes)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(out))


def export_all(doc, objs, stem):
    """STEP (exact), one STL per colour, and one 3MF holding both colours
    as two parts of a single object so the slicer can give each its own
    filament without treating the blue islands as a separate print."""
    if not os.path.isdir(EXPORTS):
        os.makedirs(EXPORTS)
    import Import
    try:
        Import.export(objs, os.path.join(EXPORTS, stem + ".step"))
    except Exception as exc:
        App.Console.PrintWarning("STEP export failed: %s\n" % exc)
    t0 = time.time()
    facets = 0
    named = []
    for o in objs:
        m = fine_mesh(o.Shape)
        facets += m.CountFacets
        m.write(os.path.join(EXPORTS, "%s_%s.stl"
                             % (stem, o.Name.split("_")[-1])))
        named.append((o.Name, m))
    try:
        write_3mf_assembly(os.path.join(EXPORTS, stem + ".3mf"), named, stem)
    except Exception as exc:
        App.Console.PrintWarning("3MF export failed: %s\n" % exc)
    MESH_LOG.append("%s %dk facets %.1fs"
                    % (stem, facets / 1000.0, time.time() - t0))
    return named


# Bambu Studio project for the X2D, hand-saved once with filament and print
# settings, then kept in step with the geometry by refresh_bambu_project().
BAMBU_PROJECT = "yeti_bowl_x2d_petg.3mf"
BAMBU_SETTINGS = {
    # 5 loops fill the 4 mm wall solid; fewer leave it mostly sparse infill,
    # flexible and see-through in white PETG.
    "wall_loops": "5",
}


def refresh_bambu_project(named_meshes):
    """Swap freshly built meshes into the saved Bambu project, in place.

    Bambu stores each part in 3D/Objects/object_1.model shifted down by its
    own bounding-box Z centre, and puts that shift back in the part's
    transform (3D/3dmodel.model components, and matrix / source_offset_z /
    assemble_item in Metadata/model_settings.config). Rewriting those keeps
    the filament assignment and print settings while the geometry follows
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
    total = 0
    for vol, (name, m) in enumerate(named_meshes):
        oid = vol + 1
        pts, tris = m.Topology
        zs = [p.z for p in pts]
        zc = (min(zs) + max(zs)) / 2.0
        mesh = ["<mesh>", "    <vertices>"]
        mesh += ['     <vertex x="%.7g" y="%.7g" z="%.7g"/>'
                 % (p.x, p.y, p.z - zc) for p in pts]
        mesh += ["    </vertices>", "    <triangles>"]
        mesh += ['     <triangle v1="%d" v2="%d" v3="%d"/>' % t for t in tris]
        mesh += ["    </triangles>", "   </mesh>"]
        start = objs.index('<object id="%d"' % oid)
        a = objs.index("<mesh>", start)
        b = objs.index("</mesh>", a) + len("</mesh>")
        objs = objs[:a] + "\n".join(mesh) + objs[b:]
        total += len(tris)
        zs_txt = "%.9g" % zc
        model = re.sub(r'(objectid="%d"[^>]*transform="1 0 0 0 1 0 0 0 1 0 0 )'
                       r'[-\d.e]+"' % oid, r'\g<1>%s"' % zs_txt, model)
        p0 = cfg.index('<part id="%d"' % oid)
        p1 = cfg.index("</part>", p0)
        part = cfg[p0:p1]
        part = re.sub(r'(key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 )[-\d.e]+',
                      r'\g<1>%s' % zs_txt, part)
        part = re.sub(r'(key="source_offset_z" value=")[-\d.e]+',
                      r'\g<1>%s' % zs_txt, part)
        part = re.sub(r'(<mesh_stat face_count=")\d+', r'\g<1>%d' % len(tris),
                      part)
        cfg = cfg[:p0] + part + cfg[p1:]
        cfg = re.sub(r'(volume_id="%d" transform="1 0 0 0 1 0 0 0 1 0 0 )'
                     r'[-\d.e]+"' % vol, r'\g<1>%s"' % zs_txt, cfg)
    cfg = re.sub(r'(<metadata face_count=")\d+', r'\g<1>%d' % total, cfg)
    # Every Bambu save stamps the saver's account id into the project; this
    # file is published, so blank it on every run.
    model = re.sub(r'(<metadata name="DesignerUserId">)[^<]*(</metadata>)',
                   r'\1\2', model)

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
    return "bambu project: %s refreshed (%dk facets, %s)" % (
        BAMBU_PROJECT, total / 1000.0,
        ", ".join("%s=%s" % kv for kv in sorted(BAMBU_SETTINGS.items())))


def check_fits(white, blue, d):
    """Probe the things that have to go in, and the two colours against
    each other (any shared volume would print as a collision)."""
    issues = []
    both = white.fuse(blue)
    probes = [
        ("hand (%.0f mm) through rim" % d["hand_d"],
         Part.makeCylinder(d["hand_d"] / 2.0, 60,
                           App.Vector(0, 0, d["top_z"] - 50))),
        ("candy bar %gx%gx%g on floor" % (d["bar_l"], d["bar_w"], d["bar_t"]),
         box(d["bar_l"], d["bar_w"], d["bar_t"], -d["bar_l"] / 2.0,
             -d["bar_w"] / 2.0, d["floor_t"] + d["floor_fillet"] + 0.5)),
    ]
    for label, probe in probes:
        v = both.common(probe).Volume
        if v > 1.0:
            issues.append("%s: INTERFERENCE %.1f mm3" % (label, v))
    v = white.common(blue).Volume
    if v > 0.5:
        issues.append("white/blue overlap %.1f mm3" % v)
    return issues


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
    report = []
    doc, objs, d, hollow = build_model()
    white, blue = objs[0].Shape, objs[1].Shape
    doc.saveAs(os.path.join(HERE, "yeti_bowl.FCStd"))
    named = export_all(doc, objs, "yeti_bowl")
    try:
        bambu_note = refresh_bambu_project(named)
    except Exception as exc:
        bambu_note = "bambu project: REFRESH FAILED (%s)" % exc

    both = white.fuse(blue)
    bb = both.optimalBoundingBox()
    grams = both.Volume / 1000.0 * PARAMS["density"]
    report.append("bowl bbox  X=%.1f Y=%.1f Z=%.1f  white=%.1f cm3 "
                  "blue=%.1f cm3  ~%.0f g PETG  capacity=%.2f L"
                  % (bb.XLength, bb.YLength, bb.ZLength,
                     white.Volume / 1000.0, blue.Volume / 1000.0, grams,
                     hollow / 1e6))
    bed = (PARAMS["bed_x"], PARAMS["bed_y"], PARAMS["bed_z"])
    fits = bb.XLength <= bed[0] and bb.YLength <= bed[1] and bb.ZLength <= bed[2]
    report.append("bed fit (%s): %s  margin X=%.1f Y=%.1f Z=%.1f"
                  % (PARAMS["printer_name"], "OK" if fits else "TOO BIG",
                     bed[0] - bb.XLength, bed[1] - bb.YLength,
                     bed[2] - bb.ZLength))
    if d["warnings"]:
        report.append("WARNINGS: " + "; ".join(d["warnings"]))
    else:
        report.append("structural checks: clear (flare=%.0f deg wall=%.2f "
                      "skin behind inlay=%.2f floor=%.1f)"
                      % (d["max_flare_deg"], d["wall_normal"],
                         d["skin_normal"], PARAMS["floor_t"]))
    report.append(watertight(white, "white mesh"))
    report.append(watertight(blue, "blue mesh"))
    flat, curved = overhangs(both)
    report.append("flat ceilings (true bridges): %s"
                  % ("none" if not flat else
                     "; ".join("%.0f mm2 @ z=%.1f (%.0f x %.0f)" % r
                               for r in flat[:5])))
    report.append("curved overhang (progressive, normally fine): %s"
                  % ("none" if not curved else
                     "; ".join("~%.0f mm2 @ z=%.1f" % (r[0], r[1])
                               for r in curved[:5])))
    issues = check_fits(white, blue, d)
    report.append("fit check: %s" % ("all probes clear"
                                     if not issues else "; ".join(issues)))

    cp_doc, cp_objs = build_coupon(d, white, blue)
    cp_doc.saveAs(os.path.join(HERE, "colour_coupon.FCStd"))
    export_all(cp_doc, cp_objs, "colour_coupon")
    cboth = cp_objs[0].Shape.fuse(cp_objs[1].Shape)
    cb = cboth.optimalBoundingBox()
    report.append(watertight(cp_objs[0].Shape, "coupon white mesh"))
    report.append(watertight(cp_objs[1].Shape, "coupon blue mesh"))
    report.append("coupon bbox X=%.1f Y=%.1f Z=%.1f  ~%.0f g"
                  % (cb.XLength, cb.YLength, cb.ZLength,
                     cboth.Volume / 1000.0 * PARAMS["density"]))
    report.append("meshes: " + "; ".join(MESH_LOG))
    report.append(bambu_note)
    return "\n".join(report)


# --------------------------------------------------------------------------
# Entry point: `freecadcmd build_yeti_bowl.py`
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
