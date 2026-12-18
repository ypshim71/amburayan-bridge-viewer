"""Amburayan Bridge exterior 3D model (GLB) from general design.pdf (DED, DPWH RO I).

Axes (glTF, Y-up): X = distance from STA 0+467.200 (back of backwall A) [m],
Y = elevation [m], Z = transverse, + to the right looking toward +X (bike lane side).
"""
import json
import sys
import numpy as np
import trimesh
from trimesh.creation import triangulate_polygon
from shapely.geometry import Polygon

OUT = sys.argv[1] if len(sys.argv) > 1 else "amburayan_bridge.glb"
# optional ion export: "--ion <axis_azimuth_deg>" -> origin moved to bridge centre (X=267.5 m),
# and the model rotated about +Y so that +X points at that azimuth (glTF Y-up: East=+X, North=-Z)
ION_AZ = float(sys.argv[sys.argv.index("--ion") + 1]) if "--ion" in sys.argv else None

# ---------------- design data (from drawings) ----------------
SPAN = 53.5
NSPAN = 10
L = SPAN * NSPAN                       # 535.0
STA0 = 467.200
PIER_X = [SPAN * i for i in range(1, 10)]
PIER_CAP_EL = [23.953, 21.979, 18.761, 19.165, 22.337, 24.707, 22.645, 18.300, 21.116]
PIER_H = [10.5, 13.0, 16.8, 16.5, 13.5, 11.0, 13.0, 16.8, 13.5]
PIER_EXP = {3, 7}                      # expansion piers (two bearing rows)
ABUT_CAP_EL = {"A": 29.995, "B": 30.201}
ABUT_STEM_H = 4.0
ABUT_BACKWALL_H = 3.55
ISO_H_ABUT, ISO_H_PIER = 0.321, 0.386
ISO_X_ABUT = 0.7 + 0.95               # isolator CL from back of backwall
GIRDER_Z = [-5.0, -2.5, 0.0, 2.5, 5.0]
D_GIRDER, D_HAUNCH, L_HAUNCH = 1.95, 2.6, 6.0
FLG_W, FLG_T, WEB_T = 0.5, 0.04, 0.02
DECK_L, DECK_R = -6.075, 6.075
CROWN_Z = DECK_L + 0.05 + 0.45 + 3.95  # CL of main roadway = -1.625
XFALL = 0.015
SLAB_T, SLAB_AT_GIRDER = 0.25, 0.385
GIRDER_END = 0.85                      # girder end from back of backwall (150 mm from the joint CL at 0.70; user 2026-12-18)
EXP_GAP = 0.05                         # half gap of the deck slab at expansion piers
GIRDER_HALF_GAP = 0.15                 # half gap of the steel girders at expansion piers (300 mm; user 2026-12-18)
CF_EXP_OFFSET = 0.40                   # support cross frame from the expansion pier CL (layout plans)

def xfall(z):
    return -XFALL * abs(z - CROWN_Z)

def girder_depth(x):
    d = D_GIRDER
    for px in PIER_X:
        t = abs(x - px)
        if t < L_HAUNCH:
            d = max(d, D_HAUNCH - (D_HAUNCH - D_GIRDER) * t / L_HAUNCH)
    return d

# ---- vertical profile: parabola fitted through derived crown points ----
seat_pts = [(ISO_X_ABUT, ABUT_CAP_EL["A"] + ABUT_STEM_H + ISO_H_ABUT)]
seat_pts += [(x, c + h + ISO_H_PIER) for x, c, h in zip(PIER_X, PIER_CAP_EL, PIER_H)]
seat_pts += [(L - ISO_X_ABUT, ABUT_CAP_EL["B"] + ABUT_STEM_H + ISO_H_ABUT)]
# crown elevation implied at each support (centre girder Z=0)
crown_pts = [(x, y + girder_depth(x) + SLAB_AT_GIRDER - xfall(0.0)) for x, y in seat_pts]
cx = np.array([p[0] for p in crown_pts]); cy = np.array([p[1] for p in crown_pts])
PROFILE = np.polyfit(cx, cy, 2)

def crown(x):
    return float(np.polyval(PROFILE, x))

def deck_top(x, z):
    return crown(x) + xfall(z)

def girder_bottom(x, gz):
    # bearing height is stretched/shortened to close the residual between drawing seat levels and the fitted profile
    return deck_top(x, gz) - SLAB_AT_GIRDER - girder_depth(x)

# ---------------- mesh helpers ----------------
def sweep(xs, section_fn):
    """Loft closed 2-D sections (list of (z, y), CCW in z-y) along X."""
    secs = [np.asarray(section_fn(x), float) for x in xs]
    n = len(secs[0])
    verts, faces = [], []
    for x, s in zip(xs, secs):
        verts += [[x, y, z] for z, y in s]
    for i in range(len(xs) - 1):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            k = (j + 1) % n
            faces += [[a + j, b + j, b + k], [a + j, b + k, a + k]]
    for idx, sec, flip in ((0, secs[0], True), (len(xs) - 1, secs[-1], False)):
        poly = Polygon(sec)
        if not poly.is_valid:
            poly = poly.buffer(0)
        v2, f2 = triangulate_polygon(poly)
        base = len(verts)
        verts += [[xs[idx], y, z] for z, y in v2]
        f2 = np.asarray(f2) + base
        faces += (f2[:, ::-1] if flip else f2).tolist()
    m = trimesh.Trimesh(np.array(verts), np.array(faces), process=True)
    m.fix_normals()
    return m

def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b

def vcyl(x, z, r, ytop, length):
    c = trimesh.creation.cylinder(radius=r, height=length, sections=32)
    c.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    c.apply_translation([x, ytop - length / 2, z])
    return c

def stadium(xc, ybot, ytop, along_z, thick_x):
    """Wall pier: rectangle with semicircular ends, long axis along Z."""
    r = thick_x / 2
    core = box(xc - r, xc + r, ybot, ytop, -(along_z / 2 - r), along_z / 2 - r)
    parts = [core]
    for zc in (-(along_z / 2 - r), along_z / 2 - r):
        parts.append(vcyl(xc, zc, r, ytop, ytop - ybot))
    return trimesh.util.concatenate(parts)

def xs_between(x0, x1, step=1.0, extra=()):
    n = max(2, int(np.ceil((x1 - x0) / step)) + 1)
    xs = set(np.linspace(x0, x1, n).round(4))
    xs |= {round(e, 4) for e in extra if x0 < e < x1}
    return sorted(xs)

# ---------------- materials ----------------
COL = {
    "concrete": [0.72, 0.72, 0.70, 1.0], "foundation": [0.55, 0.53, 0.50, 1.0],
    "pile": [0.45, 0.43, 0.40, 1.0], "steel": [0.18, 0.36, 0.62, 1.0],
    "deck": [0.80, 0.80, 0.78, 1.0], "barrier": [0.88, 0.88, 0.86, 1.0],
    "railing": [0.75, 0.75, 0.78, 1.0], "bearing": [0.15, 0.15, 0.15, 1.0],
    "shearkey": [0.62, 0.62, 0.60, 1.0], "isoplate": [0.55, 0.56, 0.58, 1.0], "pedestal": [0.74, 0.73, 0.70, 1.0],
    "asphalt": [0.22, 0.22, 0.23, 1.0], "yellow": [0.95, 0.72, 0.10, 1.0], "white": [0.96, 0.96, 0.94, 1.0],
}

scene = trimesh.Scene()
meta = []

from expansion_joints import Joints, COLORS
COL.update(COLORS)
joints = Joints(False, crown)

def add(name, mesh, mat, kind, **props):
    mesh = joints.recess(name, mesh, kind)
    if ION_AZ is not None:
        mesh.apply_translation([-L / 2, 0, 0])
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.radians(90 - ION_AZ), [0, 1, 0]))
    mesh.visual = trimesh.visual.TextureVisuals(
        material=trimesh.visual.material.PBRMaterial(
            name=mat, baseColorFactor=COL[mat],
            metallicFactor=0.6 if mat in ("steel", "railing", "isoplate") else 0.0,
            roughnessFactor=0.5 if mat in ("steel", "railing") else 0.9))
    scene.add_geometry(mesh, node_name=name, geom_name=name,
                       metadata={"type": kind, **props})
    meta.append({"name": name, "type": kind, "volume_m3": round(float(abs(mesh.volume)), 2), **props})


# ---------------- seismic isolators per TC-17 ----------------
# type 1 (section 1, layout 2): continuous piers P1,P2,P4,P5,P6,P8,P9 - 660 sq base, total 321 mm
# type 3 (section 3, layout 4): A1, A2, P3L/R, P7L/R               - 1370(T) x 890(L) base, total 386 mm
# layers listed bottom->top as (long. X, transverse Z, thickness, material)
ISO_TYPES = {
    1: [(0.66, 0.66, 0.049, "isoplate"), (0.57, 0.57, 0.032, "isoplate"), (0.52, 0.52, 0.208, "bearing"), (0.57, 0.57, 0.032, "isoplate")],
    3: [(0.89, 1.37, 0.070, "isoplate"), (0.72, 1.22, 0.050, "isoplate"), (0.67, 1.17, 0.216, "bearing"), (0.72, 1.22, 0.050, "isoplate")],
}
ISO_FOOT = {1: (0.66, 0.66), 3: (0.89, 1.37)}

def isolator_set(tag, xs, seat, typ, kind_note):
    """Isolator at its drawing height sitting under the girder; any residual to the seat is a concrete pedestal.
    If the fitted girder is lower than seat + isolator height, the base is let into the seat (noted)."""
    parts = {"isoplate": [], "bearing": [], "pedestal": []}
    h_iso = sum(l[2] for l in ISO_TYPES[typ]); lx, lz = ISO_FOOT[typ]
    peds = []
    for x in xs:
        for gz in GIRDER_Z:
            gb = girder_bottom(x, gz); y = gb - h_iso
            ped = y - seat
            if ped > 0.01:
                parts["pedestal"].append(box(x - lx/2 - 0.1, x + lx/2 + 0.1, seat, y, gz - lz/2 - 0.1, gz + lz/2 + 0.1))
            peds.append(round(ped, 3))
            for ax, az, t, m in ISO_TYPES[typ]:
                parts[m].append(box(x - ax/2, x + ax/2, y, y + t, gz - az/2, gz + az/2)); y += t
    add(f"{tag}_Isolators", trimesh.util.concatenate(parts["bearing"]), "bearing", "SeismicIsolator",
        count=len(xs) * len(GIRDER_Z), iso_type=f"TC-17 type {typ}", height_mm=round(h_iso * 1000), note=kind_note)
    add(f"{tag}_IsolatorPlates", trimesh.util.concatenate(parts["isoplate"]), "isoplate", "IsolatorPlate", iso_type=f"TC-17 type {typ}")
    if parts["pedestal"]:
        add(f"{tag}_BearingPedestals", trimesh.util.concatenate(parts["pedestal"]), "pedestal", "BearingPedestal",
            height_m=[p for p in peds if p > 0.01], basis="residual between drawing seat and fitted girder bottom")
    return peds
ISO_LOG = {}
# ---------------- substructure: piers ----------------
for i, (x, cap, h) in enumerate(zip(PIER_X, PIER_CAP_EL, PIER_H), start=1):
    tag = f"P{i}"
    add(f"{tag}_Footing", box(x - 5, x + 5, cap - 2.5, cap, -8, 8), "foundation", "Footing",
        station=round(STA0 + x, 3), top_el=cap)
    piles = [vcyl(x + dx, dz, 1.0, cap - 2.5, 30.0) for dx in (-3, 3) for dz in (-6, 0, 6)]
    add(f"{tag}_Piles", trimesh.util.concatenate(piles), "pile", "BoredPile",
        count=6, dia_m=2.0, length_m=30.0)
    top = cap + h
    add(f"{tag}_Pier", stadium(x, cap, top, 13.0, 2.2), "concrete", "WallPier",
        height_m=h, top_el=round(top, 3), bearing="EXP" if i in PIER_EXP else "CONT")
    rows = (-0.55, 0.55) if i in PIER_EXP else (0.0,)
    keys = []
    ISO_LOG[tag] = isolator_set(tag, [x + dx for dx in rows], top, 3 if i in PIER_EXP else 1,
                                "expansion pier, L/R rows" if i in PIER_EXP else "continuous pier")
    for gz0, gz1 in zip(GIRDER_Z[:-1], GIRDER_Z[1:]):
        zm = (gz0 + gz1) / 2
        keys.append(box(x - 0.6, x + 0.6, top, top + 0.4, zm - 0.3, zm + 0.3))
    add(f"{tag}_ShearKeys", trimesh.util.concatenate(keys), "shearkey", "ShearBlock")

# ---------------- substructure: abutments ----------------
def abutment(tag, cap, sign, x_back):
    """sign=+1: bridge lies toward +X from backwall (A); -1 for B."""
    def X(a, b):
        p, q = x_back + sign * a, x_back + sign * b
        return min(p, q), max(p, q)
    x0, x1 = X(-2.7, 5.3)
    add(f"{tag}_Footing", box(x0, x1, cap - 2.0, cap, -6.25, 6.25), "foundation", "Footing",
        station=round(STA0 + x_back, 3), top_el=cap)
    piles = [vcyl(x_back + sign * dx, dz, 0.75, cap - 2.0, 15.0) for dx in (-0.95, 3.55) for dz in (-4.5, 0, 4.5)]
    add(f"{tag}_Piles", trimesh.util.concatenate(piles), "pile", "BoredPile", count=6, dia_m=1.5, length_m=15.0)
    seat = cap + ABUT_STEM_H
    s0, s1 = X(0.0, 2.6)
    add(f"{tag}_Breastwall", box(s0, s1, cap, seat, -6.25, 6.25), "concrete", "Breastwall", seat_el=seat)
    b0, b1 = X(0.0, 0.7)
    # drawing backwall top (seat + 3.55 m) sits ~0.8 m above the fitted deck; trim to deck surface
    bw_top_dwg = seat + ABUT_BACKWALL_H
    bw_top = min(bw_top_dwg, deck_top(x_back, CROWN_Z))
    add(f"{tag}_Backwall", box(b0, b1, seat, bw_top, -6.25, 6.25), "concrete", "Backwall", top_el=round(bw_top, 3), top_el_drawing=round(bw_top_dwg, 3))
    w0, w1 = X(-3.0, 0.0)
    wings = [box(w0, w1, cap, bw_top, zc - 0.2, zc + 0.2) for zc in (-6.05, 6.05)]
    add(f"{tag}_Wingwalls", trimesh.util.concatenate(wings), "concrete", "Wingwall")
    xi = x_back + sign * ISO_X_ABUT
    ISO_LOG[tag] = isolator_set(tag, [xi], seat, 3, "abutment")
    keys = [box(xi - 0.33, xi + 0.33, seat, seat + 0.4, gz + s * 0.935 - 0.2, gz + s * 0.935 + 0.2)
            for gz in GIRDER_Z for s in (-1, 1)]
    add(f"{tag}_ShearKeys", trimesh.util.concatenate(keys), "shearkey", "ShearBlock")

abutment("A1", ABUT_CAP_EL["A"], +1, 0.0)
abutment("A2", ABUT_CAP_EL["B"], -1, L)

# ---------------- superstructure ----------------
UNITS = [  # continuous units split at expansion piers
    (GIRDER_END, PIER_X[2] - GIRDER_HALF_GAP),
    (PIER_X[2] + GIRDER_HALF_GAP, PIER_X[6] - GIRDER_HALF_GAP),
    (PIER_X[6] + GIRDER_HALF_GAP, L - GIRDER_END),
]
haunch_breaks = [p + d for p in PIER_X for d in (-L_HAUNCH, 0.0, L_HAUNCH)]

def girder_section(gz):
    def f(x):
        top = deck_top(x, gz) - SLAB_AT_GIRDER
        bot = top - girder_depth(x)
        hw, tw = FLG_W / 2, WEB_T / 2
        return [(gz - hw, bot), (gz + hw, bot), (gz + hw, bot + FLG_T), (gz + tw, bot + FLG_T),
                (gz + tw, top - FLG_T), (gz + hw, top - FLG_T), (gz + hw, top), (gz - hw, top),
                (gz - hw, top - FLG_T), (gz - tw, top - FLG_T), (gz - tw, bot + FLG_T), (gz - hw, bot + FLG_T)]
    return f

def slab_section(x):
    zs = np.unique(np.concatenate([[DECK_L, CROWN_Z, DECK_R], *[[g - 0.65, g - 0.25, g + 0.25, g + 0.65] for g in GIRDER_Z]]))
    top = [(z, deck_top(x, z)) for z in (DECK_L, CROWN_Z, DECK_R)]
    bot = []
    for z in zs[::-1]:
        y = deck_top(x, z) - SLAB_T
        for g in GIRDER_Z:
            if abs(z - g) <= 0.25 + 1e-6:
                y = deck_top(x, z) - SLAB_AT_GIRDER
        bot.append((z, y))
    # polygon CCW in (z, y): bottom left->right then top right->left
    ring = bot[::-1] + top[::-1]
    return ring

def barrier_section(z0, z1, prof):
    """prof: list of (dz_from_z0 fraction-free metres, height) points along the top."""
    def f(x):
        b0, b1 = deck_top(x, z0), deck_top(x, z1)
        pts = [(z0, b0), (z1, b1)]
        base = min(b0, b1)
        pts += [(z0 + dz, base + h) for dz, h in reversed(prof)]
        return pts
    return f

# Jersey R9 (base 450, top ~200, h 900); profile from outer face (left) to inner face
R9_PROF = [(0.0, 0.9)]  # placeholder replaced per side below

def jersey(z_outer, inward):
    """inward=+1 when the traffic face is toward +Z."""
    # TB-07 barrier section: base 450, top 230, h 900; traffic face 160 vertical, then
    # 100/158, 61/164 and 0/418 offsets up to the top; back face vertical
    face = [(0.45, 0.16), (0.35, 0.318), (0.291, 0.482), (0.23, 0.9)]
    if inward > 0:
        z0, z1 = z_outer, z_outer + 0.45
        prof = [(0.0, 0.9)] + face[::-1]
    else:
        z0, z1 = z_outer - 0.45, z_outer
        prof = [(0.45 - d, h) for d, h in face] + [(0.45, 0.9)]
    def f(x):
        y0 = min(deck_top(x, z0), deck_top(x, z1))
        pts = [(z0, y0 - 0.02), (z1, y0 - 0.02)]
        pts += [(z0 + dz, y0 + h) for dz, h in reversed(prof)]
        return pts
    return f

for u, (ux0, ux1) in enumerate(UNITS, start=1):
    xs = xs_between(ux0, ux1, 1.0, haunch_breaks)
    for gi, gz in enumerate(GIRDER_Z, start=1):
        add(f"G{gi}_Unit{u}", sweep(xs, girder_section(gz)), "steel", "SteelPlateGirder",
            unit=u, x_from=round(ux0, 3), x_to=round(ux1, 3))
    dx0 = 0.7 if u == 1 else ux0 - GIRDER_HALF_GAP + EXP_GAP          # deck keeps its 100 mm gap
    dx1 = L - 0.7 if u == 3 else ux1 + GIRDER_HALF_GAP - EXP_GAP
    dxs = xs_between(dx0, dx1, 2.0)
    add(f"DeckSlab_Unit{u}", sweep(dxs, slab_section), "deck", "DeckSlab", unit=u)
    add(f"BarrierR9_Left_Unit{u}", sweep(dxs, jersey(DECK_L + 0.05, +1)), "barrier", "JerseyBarrierR9", unit=u)
    med_l = DECK_L + 0.05 + 0.45 + 7.9
    add(f"BarrierR9_Median_Unit{u}", sweep(dxs, jersey(med_l + 0.45, -1)), "barrier", "JerseyBarrierR9", unit=u)

    # R8 cast-in-place concrete railing (TB-08): bottom rail 250x250, top rail 250x250 (top at 900),
    # main posts 250x250 @ 4.0 m, intermediate posts 150x200 @ 1.0 m, X diagonals 150x150 in each 1.0 m panel
    zr0, zr1 = DECK_R - 0.30, DECK_R - 0.05
    zrc = (zr0 + zr1) / 2
    base_y = lambda x: min(deck_top(x, zr0), deck_top(x, zr1))
    r8 = [sweep(dxs, lambda x: [(zr0, base_y(x) - 0.02), (zr1, base_y(x) - 0.02), (zr1, base_y(x) + 0.25), (zr0, base_y(x) + 0.25)]),
          sweep(dxs, lambda x: [(zr0, base_y(x) + 0.65), (zr1, base_y(x) + 0.65), (zr1, base_y(x) + 0.90), (zr0, base_y(x) + 0.90)])]
    n_pan = int((dx1 - dx0) // 1.0)
    xs_p = [dx0 + (dx1 - dx0 - n_pan) / 2 + k for k in range(n_pan + 1)]
    for k, xp in enumerate(xs_p):
        y = base_y(xp)
        main = k % 4 == 0 or k == len(xs_p) - 1
        hw, hz = (0.125, 0.125) if main else (0.075, 0.10)
        r8.append(box(xp - hw, xp + hw, y + 0.25, y + 0.65, zrc - hz, zrc + hz))
        if k < len(xs_p) - 1:
            xa, xb = xp + hw, xs_p[k + 1] - (0.125 if (k + 1) % 4 == 0 or k + 1 == len(xs_p) - 1 else 0.075)
            yb = base_y((xa + xb) / 2)
            for p0, p1 in (((xa, yb + 0.25), (xb, yb + 0.65)), ((xa, yb + 0.65), (xb, yb + 0.25))):
                (x0_, y0_), (x1_, y1_) = p0, p1
                ln = float(np.hypot(x1_ - x0_, y1_ - y0_))
                bar = trimesh.creation.box(extents=[ln, 0.15, 0.15])
                bar.apply_transform(trimesh.transformations.rotation_matrix(np.arctan2(y1_ - y0_, x1_ - x0_), [0, 0, 1]))
                bar.apply_translation([(x0_ + x1_) / 2, (y0_ + y1_) / 2, zrc])
                r8.append(bar)
    add(f"BarrierR8_Right_Unit{u}", trimesh.util.concatenate(r8), "barrier", "ParapetR8", unit=u,
        detail="TB-08 cast-in-place railing: rails 250x250, posts @1.0 m (main @4.0 m), X diagonals")

    # asphalt wearing surface (TC-02 "asphalt concrete wearing surface", 50 mm assumed) and pavement markings (assumed:
    # 2-lane two-way roadway -> double solid yellow centre line + solid white edge lines; bike lane -> white dashed centre)
    AS_T = 0.05
    def surf(z0, z1, lift=0.0, t=AS_T):
        def f(x):
            zs = [z0] + ([CROWN_Z] if z0 < CROWN_Z < z1 else []) + [z1]
            bot = [(z, deck_top(x, z) + lift) for z in zs]
            return bot + [(z, y + t) for z, y in reversed(bot)]
        return f
    road0, road1 = DECK_L + 0.05 + 0.45, med_l          # between left R9 and median R9 (7.9 m)
    bike0, bike1 = med_l + 0.45, DECK_R - 0.30          # bike lane (3.0 m) up to R8
    add(f"Asphalt_Roadway_Unit{u}", sweep(dxs, surf(road0, road1)), "asphalt", "AsphaltWearingSurface", thickness_m=AS_T, width_m=round(road1 - road0, 3))
    add(f"Asphalt_BikeLane_Unit{u}", sweep(dxs, surf(bike0, bike1)), "asphalt", "AsphaltWearingSurface", thickness_m=AS_T, width_m=round(bike1 - bike0, 3))
    def line(zc, w, xa, xb):
        xx = xs_between(xa, xb, 2.0)
        return sweep(xx, surf(zc - w / 2, zc + w / 2, lift=AS_T, t=0.006))
    yl = [line(CROWN_Z + o, 0.12, dx0, dx1) for o in (-0.12, 0.12)]
    add(f"Marking_CentreDoubleYellow_Unit{u}", trimesh.util.concatenate(yl), "yellow", "LaneMarking", pattern="double solid yellow (assumed)")
    wl = [line(road0 + 0.30, 0.15, dx0, dx1), line(road1 - 0.30, 0.15, dx0, dx1)]
    bc = (bike0 + bike1) / 2
    for xa in np.arange(dx0 + 1.0, dx1 - 3.0, 6.0):
        wl.append(line(bc, 0.10, xa, xa + 3.0))
    add(f"Marking_White_Unit{u}", trimesh.util.concatenate(wl), "white", "LaneMarking", pattern="edge lines + bike-lane dashed centre (assumed)")

    # steel railing on top of R9 barriers: one tube + posts @2 m (simplified)
    rails = []
    for zc in (DECK_L + 0.05 + 0.17, med_l + 0.45 - 0.17):   # TB-07: Ø100 pipe ~170 mm from back face
        def tube(x, zc=zc):
            yb = min(deck_top(x, zc - 0.1), deck_top(x, zc + 0.1)) + 0.9
            return [(zc - 0.05, yb + 0.20), (zc + 0.05, yb + 0.20), (zc + 0.05, yb + 0.30), (zc - 0.05, yb + 0.30)]
        rails.append(sweep(dxs, tube))
        for px in np.arange(dx0 + 1.0, dx1 - 0.5, 2.0):
            yb = deck_top(px, zc) + 0.9
            rails.append(box(px - 0.04, px + 0.04, yb - 0.02, yb + 0.21, zc - 0.04, zc + 0.04))
    add(f"Railing_Unit{u}", trimesh.util.concatenate(rails), "railing", "SteelRailing", unit=u)

# ---------------- cross frames (TC-04~06 girder layout, TC-26 CF-1/CF-2) ----------------
SPAN_SEQ = {  # cross-frame spacing per span [mm], from girder layout plans
    1: [6680, 7000, 7000, 6535, 6535, 7000, 7000, 5750],
    2: [5750] + [7000] * 6 + [5750],
    3: [5750, 7000, 7000, 6650, 6650, 7000, 7000, 6050],
    4: [6050, 7000, 7000, 6650, 6650, 7000, 7000, 5750],
    5: [5750] + [7000] * 6 + [5750],
    6: [5750] + [7000] * 6 + [5750],
    7: [5750, 7000, 7000, 6650, 6650, 7000, 7000, 6050],
    8: [6050, 7000, 7000, 6650, 6650, 7000, 7000, 5750],
    9: [5750] + [7000] * 6 + [5750],
    10: [5750, 7000, 7000, 6535, 6535, 7000, 7000, 6680],
}

def strut(x, a, b, t):
    """Square bar of side t in the plane X=x between (z,y) points a and b."""
    (za, ya), (zb, yb) = a, b
    L = float(np.hypot(zb - za, yb - ya))
    m = trimesh.creation.box(extents=[t, t, L])
    ang = np.arctan2(yb - ya, zb - za)
    m.apply_transform(trimesh.transformations.rotation_matrix(-ang, [1, 0, 0]))
    m.apply_translation([x, (ya + yb) / 2, (za + zb) / 2])
    return m

def cross_frame(x, support):
    parts = []
    for g0, g1 in zip(GIRDER_Z[:-1], GIRDER_Z[1:]):
        za, zb = g0 + WEB_T / 2 + 0.01, g1 - WEB_T / 2 - 0.01
        ta, tb = deck_top(x, g0) - SLAB_AT_GIRDER, deck_top(x, g1) - SLAB_AT_GIRDER
        if support:   # CF-2: L152 chords, L203 diagonals, near full depth
            d = girder_depth(x); off_t, off_b, t_ch, t_dg = 0.20, d - 0.20, 0.152, 0.203
        else:         # CF-1: L127 chords 168 mm below top flange, 1750 mm apart, L152 diagonals
            off_t, off_b, t_ch, t_dg = 0.168, 0.168 + 1.75, 0.127, 0.152
        TA, TB, BA, BB = (za, ta - off_t), (zb, tb - off_t), (za, ta - off_b), (zb, tb - off_b)
        parts += [strut(x, TA, TB, t_ch), strut(x, BA, BB, t_ch), strut(x, TA, BB, t_dg), strut(x, BA, TB, t_dg)]
    return parts

for sp in range(1, NSPAN + 1):
    xs0 = SPAN * (sp - 1) + (CF_EXP_OFFSET if sp - 1 in PIER_EXP else 0.0)
    pos = [xs0]
    for v in SPAN_SEQ[sp]:
        pos.append(pos[-1] + v / 1000.0)
    pos = [min(max(p, ISO_X_ABUT), L - ISO_X_ABUT) for p in pos]       # abutment end frames on the bearing line
    inter, supp = [], []
    for k, xp in enumerate(pos):
        is_sup = k == 0 or k == len(pos) - 1
        if is_sup and k == 0 and sp > 1 and (sp - 1) not in PIER_EXP:
            continue                                                  # shared support frame already placed by previous span
        (supp if is_sup else inter).extend(cross_frame(xp, is_sup))
    add(f"CrossFrames_CF1_Span{sp}", trimesh.util.concatenate(inter), "steel", "CrossFrame", frame="CF-1 (X, intermediate)", span=sp)
    add(f"CrossFrames_CF2_Span{sp}", trimesh.util.concatenate(supp), "steel", "CrossFrame", frame="CF-2 (X, support)", span=sp)

scene.metadata["extras"] = {"project": "Amburayan Bridge (DED, DPWH RO I)", "axes": "X=station from STA 0+467.200, Y=elevation, Z=transverse (+ right toward Vigan)"}
joints.emit(add)
scene.export(OUT)

# ---------------- report ----------------
gaps = []
for (x, seat), (_, cy0) in zip(seat_pts, crown_pts):
    g_bot = deck_top(x, 0.0) - SLAB_AT_GIRDER - girder_depth(x)
    gaps.append({"x": round(x, 3), "station": f"{STA0 + x:.3f}", "seat_top_el": round(seat, 3),
                 "girder_bottom_el": round(g_bot, 3), "gap_m": round(g_bot - seat, 3)})
report = {"profile_coeffs_a_b_c": [float(c) for c in PROFILE],
          "crown_el_at": {f"{STA0 + x:.3f}": round(crown(x), 3) for x in (0, 133.75, 267.5, 401.25, L)},
          "bearing_gaps": gaps, "isolator_pedestal_m": ISO_LOG, "objects": meta}
json.dump(report, open(OUT.replace(".glb", "_report.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: report[k] for k in ("profile_coeffs_a_b_c", "crown_el_at", "bearing_gaps")}, indent=1))
print("objects", len(meta))
