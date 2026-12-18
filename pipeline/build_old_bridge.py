import os
"""Existing Amburayan Bridge (2009) - simplified exterior model from site photos (assumptions, not drawings).
Same axes as build_bridge.py: X = distance from STA 0+467.200 of the NEW bridge, Y = elevation, Z = transverse
(+ toward the old bridge side). Old bridge CL assumed parallel at Z = +18.37 m (ion placement vs. old-bridge centre).
"""
import sys, json
import numpy as np
import trimesh

OUT = sys.argv[1]
TERRAIN = sys.argv[2]
# optional ion export: "--ion <axis_azimuth_deg>" -> origin moved to bridge centre (X=267.5 m) and rotated like
# build_bridge.py --ion (same placement values for both ion assets)
ION_AZ = float(sys.argv[sys.argv.index("--ion") + 1]) if "--ion" in sys.argv else None
ZC = 18.37    # old bridge CL: WSW (downstream) of new bridge, Z+ (A north, +X azimuth 152.3; verified by terrain 2026-12-17)
X0, X1 = -0.5, 535.5            # 536 m
NSPAN, SPAN = 10, 53.5          # ASSUMED same span arrangement as the new bridge
PROFILE = [-3.3773171942556584e-05, 0.01845289299440538, 36.776176396360285]  # new-bridge crown (assumed same)
W_DECK = 10.0                   # 2 x 3.35 lanes + 2 x 1.2 sidewalks + parapet/rails (photo estimate)
SLAB_T = 0.25
G_Z = [-3.0, 3.0]              # 2-girder (photos 1, 9): spacing 6.0 m, overhang 2.0 m
G_D = 2.4                       # constant depth (photo estimate)
PIER_W, PIER_T = 8.5, 2.5       # rectangular wall pier, transverse x longitudinal
G_END, BRG_X = 0.65, 1.25       # girder end (150 mm from the 0.5 m backwall front; user 2026-12-18) / abutment bearing line
                                # from back face of backwall (estimate)
EXP_PIERS = (3, 7)              # expansion piers (deck joints): girders split with a 300 mm gap, two bearing rows
G_HALF_GAP, EXP_ROW = 0.15, 0.65  # half girder gap / bearing row offset from the pier CL (user 2026-12-18)
FOOT_T = 1.5

COL = {"girder": [0.48, 0.24, 0.17, 1], "deck": [0.78, 0.77, 0.74, 1], "pier": [0.83, 0.82, 0.77, 1],
       "footing": [0.93, 0.93, 0.91, 1], "rail": [0.80, 0.27, 0.16, 1], "curb": [0.88, 0.88, 0.86, 1],
       "pole": [0.85, 0.86, 0.88, 1], "panel": [0.12, 0.16, 0.30, 1], "lamp": [1.0, 0.95, 0.75, 1],
       "abut": [0.80, 0.79, 0.75, 1], "riprap": [0.60, 0.58, 0.54, 1],
       "asphalt": [0.22, 0.22, 0.23, 1], "rubber": [0.08, 0.08, 0.09, 1], "plate": [0.45, 0.30, 0.24, 1],
       "galv": [0.72, 0.73, 0.74, 1], "mortar": [0.86, 0.84, 0.78, 1], "yellow": [0.95, 0.72, 0.10, 1], "white": [0.96, 0.96, 0.94, 1],
       "earth": [0.56, 0.48, 0.37, 1], "black": [0.08, 0.08, 0.08, 1], "post": [0.84, 0.73, 0.52, 1],
       "bronze": [0.62, 0.50, 0.30, 1]}

def crown(x):
    return float(np.polyval(PROFILE, x))

d = json.load(open(TERRAIN))
H = np.array(d["h"]).reshape(d["nx"], d["nz"])
def ground(x, z):
    i = np.clip((x - d["x0"]) / d["step"], 0, d["nx"] - 1.001); j = np.clip((z - d["z0"]) / d["step"], 0, d["nz"] - 1.001)
    i0, j0 = int(i), int(j); fi, fj = i - i0, j - j0
    return float(H[i0, j0]*(1-fi)*(1-fj) + H[i0+1, j0]*fi*(1-fj) + H[i0, j0+1]*(1-fi)*fj + H[i0+1, j0+1]*fi*fj)

def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1-x0, y1-y0, z1-z0]); b.apply_translation([(x0+x1)/2, (y0+y1)/2, (z0+z1)/2]); return b

def sweep_rect(x0, x1, zl, zr, ybot_fn, ytop_fn, step=2.0):
    """Prism along X with rectangular section [zl,zr] x [ybot(x), ytop(x)]."""
    xs = np.linspace(x0, x1, max(2, int(np.ceil((x1-x0)/step))+1))
    V, F = [], []
    for x in xs:
        yb, yt = ybot_fn(x), ytop_fn(x)
        V += [[x, yb, zl], [x, yb, zr], [x, yt, zr], [x, yt, zl]]
    n = len(xs)
    for i in range(n-1):
        a, b = 4*i, 4*(i+1)
        for j in range(4):
            k = (j+1) % 4
            F += [[a+j, b+k, b+j], [a+j, a+k, b+k]]
    F += [[0, 2, 1], [0, 3, 2]]
    e = 4*(n-1); F += [[e, e+1, e+2], [e, e+2, e+3]]
    m = trimesh.Trimesh(np.array(V), np.array(F), process=True); m.fix_normals(); return m

scene = trimesh.Scene(); meta = []
_HERE = os.path.dirname(os.path.abspath(__file__))
STONE_TEX = next((p for p in (os.path.join(_HERE, "stone.jpg"), os.path.join(_HERE, "..", "data", "stone.jpg")) if os.path.exists(p)),
                 os.path.join(_HERE, "stone.jpg"))
TEX_M = 2.0  # stone.jpg tile = 2 m
def _tex(name):
    return next((p for p in (os.path.join(_HERE, name), os.path.join(_HERE, "..", "data", name)) if os.path.exists(p)),
                os.path.join(_HERE, name))
COBBLE_TEX, CONC_TEX = _tex("cobble.jpg"), _tex("concrete.jpg")   # make_stone_tex.py cobble / concrete (2 m tiles)

def textured(mesh, img_path, tile=TEX_M):
    """Box-projected (triplanar) UVs: each face uses the plane of its dominant normal axis."""
    from PIL import Image
    m = mesh.copy(); m.unmerge_vertices()
    fn = np.abs(m.face_normals); ax = fn.argmax(1)
    v = m.vertices.reshape(-1, 3, 3) if False else m.vertices[m.faces]
    uv = np.zeros((len(m.faces), 3, 2))
    for a, (i, j) in {0: (2, 1), 1: (0, 2), 2: (0, 1)}.items():
        sel = ax == a
        uv[sel, :, 0] = v[sel][:, :, i] / tile; uv[sel, :, 1] = v[sel][:, :, j] / tile
    newv = v.reshape(-1, 3); newf = np.arange(len(newv)).reshape(-1, 3)
    out = trimesh.Trimesh(newv, newf, process=False)
    out.visual = trimesh.visual.TextureVisuals(uv=uv.reshape(-1, 2), material=trimesh.visual.material.PBRMaterial(
        name=os.path.splitext(os.path.basename(img_path))[0] + "_skin", baseColorTexture=Image.open(img_path).convert("RGB"), metallicFactor=0.0, roughnessFactor=0.9))
    return out

from expansion_joints import Joints, COLORS
COL.update(COLORS)
joints = Joints(True, crown)

def add(name, mesh, mat, kind, tex=None, **p):
    mesh = joints.recess(name, mesh, kind)
    if tex:
        p.setdefault("skin", os.path.basename(tex) + " 2m tile (procedural)")
        mesh = textured(mesh, tex)
    else:
        mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=mat, baseColorFactor=COL[mat], metallicFactor=0.4 if mat in ("girder", "rail", "pole") else 0.0, roughnessFactor=0.7))
    if ION_AZ is not None:
        mesh.apply_translation([-267.5, 0, 0])
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.radians(90 - ION_AZ), [0, 1, 0]))
    p = {"type": kind, "bridge": "Existing (2009)", "basis": "photo estimate", **p}
    scene.add_geometry(mesh, node_name=name, geom_name=name, metadata=p); meta.append({"name": name, **p})

top = lambda x: crown(x)
slab_bot = lambda x: crown(x) - SLAB_T
g_bot = lambda x: crown(x) - SLAB_T - G_D

add("OLD_DeckSlab", sweep_rect(X0, X1, ZC - W_DECK/2, ZC + W_DECK/2, slab_bot, top), "deck", "DeckSlab", width_m=W_DECK)
gs = []
G_UNITS = list(zip([X0 + G_END] + [SPAN * i + G_HALF_GAP for i in EXP_PIERS],
                   [SPAN * i - G_HALF_GAP for i in EXP_PIERS] + [X1 - G_END]))
for gz in G_Z:
    zc = ZC + gz
    for gx0, gx1 in G_UNITS:
        gs.append(sweep_rect(gx0, gx1, zc - 0.30, zc + 0.30, lambda x: slab_bot(x) - 0.04, slab_bot))          # top flange
        gs.append(sweep_rect(gx0, gx1, zc - 0.01, zc + 0.01, g_bot, slab_bot))                              # web
        gs.append(sweep_rect(gx0, gx1, zc - 0.40, zc + 0.40, g_bot, lambda x: g_bot(x) + 0.06))             # bottom flange
add("OLD_PlateGirders", trimesh.util.concatenate(gs), "girder", "SteelPlateGirder", count=len(G_Z), depth_m=G_D,
    units=[[round(a, 3), round(b, 3)] for a, b in G_UNITS], gap_at_joint_m=2 * G_HALF_GAP)
# cross beams (I-section) between the two girders: upper cross beams every SPAN/10 supporting the deck,
# full-depth support cross beams over piers and abutments (photo 9 shows cross members under the deck)
cb_mid, cb_sup = [], []
zl_, zr_ = ZC + G_Z[0] + 0.01, ZC + G_Z[1] - 0.01
sup_x = [X0 + BRG_X] + [SPAN * i + d for i in range(1, NSPAN) for d in ((-EXP_ROW, EXP_ROW) if i in EXP_PIERS else (0.0,))] + [X1 - BRG_X]
mid_x = [SPAN * i + SPAN / 10 * k for i in range(NSPAN) for k in range(1, 10)]
for xb, at_sup in [(v, True) for v in sup_x] + [(v, False) for v in mid_x]:
    yt = slab_bot(xb) - 0.04
    dcb = G_D - 0.15 if at_sup else 1.0
    yb = yt - dcb
    parts = [box(xb - 0.006, xb + 0.006, yb, yt, zl_, zr_),                          # web
             box(xb - 0.15, xb + 0.15, yt - 0.025, yt, zl_, zr_),                    # top flange
             box(xb - 0.15, xb + 0.15, yb, yb + 0.025, zl_, zr_)]                    # bottom flange
    (cb_sup if at_sup else cb_mid).extend(parts)
add("OLD_CrossBeams", trimesh.util.concatenate(cb_mid), "girder", "CrossBeam", spacing_m=SPAN / 10, depth_m=1.0)
add("OLD_SupportCrossBeams", trimesh.util.concatenate(cb_sup), "girder", "SupportCrossBeam", depth_m=round(G_D - 0.15, 2))

# sidewalk curbs, red railings (3 rails + posts @ 2 m) both edges
curbs, rails = [], []
for side in (-1, 1):
    ze = ZC + side * W_DECK/2
    zin = ze - side * 1.2
    curbs.append(sweep_rect(X0, X1, min(ze, zin), max(ze, zin), top, lambda x: top(x) + 0.25))
    zr = ze - side * 0.10
    for h in (0.55, 0.85, 1.10):
        for start, end in [(X0,160.475),(160.525,374.475),(374.525,X1)]:
            rails.append(sweep_rect(start, end, zr - 0.04, zr + 0.04, lambda x, h=h: top(x) + 0.25 + h - 0.06, lambda x, h=h: top(x) + 0.25 + h))
    for px in np.arange(X0 + 1.0, X1, 2.0):
        if px in (160.5,374.5):
            px += .40
        y = top(px) + 0.25
        rails.append(box(px - 0.05, px + 0.05, y, y + 1.10, zr - 0.05, zr + 0.05))
# asphalt carriageway (between curbs) and lane markings from photos:
# double yellow centre line, white edge lines (2 x 3.35 m lanes + 0.45 m shoulders)
CW = W_DECK/2 - 1.2
asp = lambda x: top(x) + 0.05
add("OLD_Asphalt", sweep_rect(X0, X1, ZC - CW, ZC + CW, top, asp), "asphalt", "AsphaltWearingSurface", thickness_m=0.05)
yl = [sweep_rect(X0, X1, ZC + o - 0.06, ZC + o + 0.06, asp, lambda x: asp(x) + 0.01) for o in (-0.12, 0.12)]
add("OLD_Marking_CentreDoubleYellow", trimesh.util.concatenate(yl), "yellow", "LaneMarking", pattern="double solid yellow")
wl = [sweep_rect(X0, X1, ZC + o - 0.075, ZC + o + 0.075, asp, lambda x: asp(x) + 0.01) for o in (-3.35, 3.35)]
add("OLD_Marking_EdgeWhite", trimesh.util.concatenate(wl), "white", "LaneMarking", pattern="solid white edge")
add("OLD_Sidewalks", trimesh.util.concatenate(curbs), "curb", "Sidewalk")
add("OLD_Railings", trimesh.util.concatenate(rails), "rail", "SteelRailing", height_m=1.1)

BRG_H = 0.15 + 0.10 + 0.04 + 0.25 + 0.04                 # pedestal 2 tiers + base plate + rubber + sole plate

def bearing_set(tag, xs, k=1.0):
    """Bearings after photo 5: stepped mortar pedestal, bolted steel base plate, laminated rubber block,
    steel sole plate; L-shaped concrete side stopper with anchor bolts; bearing stiffeners on the web.
    xs = bearing rows; k scales the lengths along X (expansion piers: two shorter rows, 1.0 m pedestals)."""
    ped, steel, rub, sole, stop, nuts, stiff = [], [], [], [], [], [], []
    for x, gz in [(x, gz) for x in xs for gz in G_Z]:
        gtop = g_bot(x) - BRG_H
        X_ = lambda h: (x - k * h, x + k * h)
        z = ZC + gz; y = gtop
        sz = -1 if gz > 0 else 1                           # side stopper on the inner side of each girder
        # lower pedestal tier widened under the side stopper (site photo 2019-10: stopper sits on the base slab)
        ped += [box(*X_(0.65), y, y + 0.15, *sorted((z - sz * 0.65, z + sz * 1.15))), box(*X_(0.57), y + 0.15, y + 0.25, z - 0.57, z + 0.57)]
        y += 0.25
        steel.append(box(*X_(0.52), y, y + 0.04, z - 0.52, z + 0.52))
        for dx in (-0.44, 0.0, 0.44):
            for dz in (-0.44, 0.44):
                n_ = trimesh.creation.cylinder(radius=0.04, height=0.05, sections=6); n_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
                n_.apply_translation([x + k * dx, y + 0.065, z + dz]); nuts.append(n_)
        rub.append(box(*X_(0.45), y + 0.04, y + 0.29, z - 0.40, z + 0.40))
        sole.append(box(*X_(0.50), y + 0.29, y + 0.33, z - 0.48, z + 0.48))
        # L-shaped side stopper on the lower pedestal tier (photo 2019-10): upright next to the rubber up to the sole
        # plate underside, low step outside with 2x2 anchor nuts; one large anchor nut on the base slab in front
        base, sole_bot = gtop + 0.15, gtop + 0.54
        stop += [box(*X_(0.45), base, sole_bot, *sorted((z + sz * 0.62, z + sz * 0.86))),
                 box(*X_(0.45), base, base + 0.20, *sorted((z + sz * 0.86, z + sz * 1.15)))]
        for dx in (-0.25, 0.25):
            for dz in (0.94, 1.08):
                n_ = trimesh.creation.cylinder(radius=0.05, height=0.07, sections=6); n_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
                n_.apply_translation([x + k * dx, base + 0.235, z + sz * dz]); nuts.append(n_)
        n_ = trimesh.creation.cylinder(radius=0.075, height=0.10, sections=6); n_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
        n_.apply_translation([x - k * 0.55, base + 0.05, z + sz * 0.86]); nuts.append(n_)
        n_ = trimesh.creation.cylinder(radius=0.04, height=0.06, sections=8); n_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
        n_.apply_translation([x - k * 0.55, base + 0.13, z + sz * 0.86]); nuts.append(n_)
        gb = g_bot(x); gt = slab_bot(x)
        for dx in (-0.25, 0.25):
            for sd in (-1, 1):
                stiff.append(box(x + k * dx - 0.012, x + k * dx + 0.012, gb + 0.05, gt - 0.04, *sorted((z + sd * 0.01, z + sd * 0.24))))
    add(f"OLD_{tag}_BearingPedestals", trimesh.util.concatenate(ped), "mortar", "BearingPedestal")
    add(f"OLD_{tag}_BearingBasePlates", trimesh.util.concatenate(steel), "galv", "BearingBasePlate")
    add(f"OLD_{tag}_LaminatedRubber", trimesh.util.concatenate(rub), "rubber", "LaminatedRubberBearing", count=len(G_Z), size_m="0.90x0.80x0.25")
    add(f"OLD_{tag}_SolePlates", trimesh.util.concatenate(sole), "plate", "SolePlate")
    add(f"OLD_{tag}_SideStoppers", trimesh.util.concatenate(stop), "mortar", "SideStopper")
    add(f"OLD_{tag}_AnchorNuts", trimesh.util.concatenate(nuts), "galv", "AnchorBolt")
    add(f"OLD_{tag}_BearingStiffeners", trimesh.util.concatenate(stiff), "girder", "BearingStiffener")
    return min(g_bot(x) for x in xs) - BRG_H

# piers + footings (footing top at ground, partly exposed as in photos)
for i in range(1, NSPAN):
    x = SPAN * i
    if i in EXP_PIERS:   # two rows under the split girder ends, 1.0 m pedestals inside the 2.5 m pier top
        gtop = bearing_set(f"P{i}", [x - EXP_ROW, x + EXP_ROW], k=0.5 / 0.65)
    else:
        gtop = bearing_set(f"P{i}", [x])
    gy = ground(x, ZC)
    foot_top = min(gy, gtop - 3.0)
    add(f"OLD_P{i}_Pier", box(x - PIER_T/2, x + PIER_T/2, foot_top, gtop, ZC - PIER_W/2, ZC + PIER_W/2), "pier", "WallPier",
        height_m=round(gtop - foot_top, 2))
    add(f"OLD_P{i}_Footing", box(x - 3.0, x + 3.0, foot_top - FOOT_T, foot_top, ZC - 5.5, ZC + 5.5), "footing", "Footing")

def loft(sections):
    """Closed polygon sections (same vertex count) lofted along X with end caps."""
    V = np.array([pt for sec in sections for pt in sec]); n = len(sections[0]); F = []
    for i in range(len(sections) - 1):
        a, b = i * n, (i + 1) * n
        for j in range(n):
            k = (j + 1) % n
            F += [[a + j, b + k, b + j], [a + j, a + k, b + k]]
    e = (len(sections) - 1) * n
    for j in range(1, n - 1):
        F += [[0, j + 1, j], [e, e + j, e + j + 1]]
    m = trimesh.Trimesh(V, np.array(F), process=True); m.fix_normals(); return m

# Front fill (앞성토) in front of both old abutments, same rule at A1 and A2 (A2 added 2026-12-18 after A1):
# upper slope 1:1 from the wing top down to a 2 m bench, lower slope 1:1 to the terrain, a quarter cone around each
# wing tip blending into the approach embankment, mirrored to the upstream side and cut by the new bridge wingwalls.
# The bench sits where the 1:1 cone around the wing tip is tangent to the breastwall face (wing top - 5.7 m).
APPROACH_TAPER = (12.0, 20.0)
APP_BERM_WIDTH, APP_SIDE_SLOPE = 5.85, 1.5
A1_BENCH_Y = 31.317
FILL_BATTER = 1.0  # horizontal run per metre of vertical drop
FILL_BENCH_WIDTH = 2.0
FILL_TIPS = {}     # tag -> (wing tip x, wing top y, wing outer z), filled in the abutment loop
FILL_BENCH = {}    # tag -> bench elevation
# front bench extension toward the river, measured from the breastwall face (A2: 17 m, user 2026-12-18 after the
# 2019-10 site photo; first estimated 25 m). Width = bench outer lines of both sides, 1:1 to the terrain all round.
FILL_EXT = {"A1": 0.0, "A2": 17.0}

def fill_ground_toe(x, z, tread_y):
    return min(ground(x, z) - 0.15, tread_y - 0.25)

def fill_lower_toe(x, z, tread_y, outward_x, outward_z):
    """Intersect the batter ray with the model terrain."""
    lo, hi = 0.0, max(tread_y - float(H.min()) + 0.15, 0.25)
    for _ in range(36):
        drop = (lo + hi) / 2
        run = FILL_BATTER * drop
        terrain = fill_ground_toe(x + outward_x * run, z + outward_z * run, tread_y)
        if tread_y - drop > terrain:
            lo = drop
        else:
            hi = drop
    run = FILL_BATTER * hi
    return x + outward_x * run, tread_y - hi, z + outward_z * run

def front_fill(tag, xa, s, bench_y, half_width, wing_mesh, ext=0.0):
    """Front fill at one abutment; s = outward along X (A1 -1, A2 +1). Writes old_<tag>_mask.json for the ion build."""
    cx = wing_mesh.bounds[0, 0] if s < 0 else wing_mesh.bounds[1, 0]     # outer wing tip
    apex_y, cz = wing_mesh.bounds[1, 1:]
    face, wing = xa - s * 2.2, cz
    road_y = top(xa)
    road_z = cz + FILL_BATTER * (apex_y - road_y)
    ri = FILL_BATTER * (apex_y - bench_y)
    # In plan the breastwall and downstream return are tangent to one circle.
    # The wing tip, bench and face must agree at the model's millimetre precision.
    assert np.isclose(cx - s * ri, face, atol=1e-6, rtol=0)
    sections, footprint = [], []

    def section(u, height, v, dx, dz):
        run = FILL_BATTER * (height - bench_y)
        ix, iz = u + run*dx, v + run*dz
        ox, oz = ix + FILL_BENCH_WIDTH*dx, iz + FILL_BENCH_WIDTH*dz
        toe = fill_lower_toe(ox, oz, bench_y, dx, dz)
        if s * (u - cx) > 0 and ground(u, oz) > bench_y + 0.15:
            # Once the bank covers the bench, cut the upper slope at the ground.
            toe = fill_lower_toe(u, v, height, dx, dz)
            inner = outer = toe
        else:
            inner, outer = (ix, bench_y, iz), (ox, bench_y, oz)
        base = min(ground(u, v), bench_y) - 1.0
        sections.append([(u, base, v), toe, outer, inner, (u, height, v)])
        inset = min(run + 0.4, np.hypot(toe[0]-u, toe[2]-v) - 1.65)
        point = [round(u + inset*dx, 4), round(v + inset*dz, 4)]
        if not footprint or point != footprint[-1]:
            footprint.append(point)

    # End the flat front at the wall. Only the backing and crest change
    # at the first cone section, leaving the bench and lower slope continuous.
    for z in np.linspace(ZC - half_width, wing, 26):
        section(face, bench_y, z, -s, 0)
    tangent = len(sections) - 1
    for a in np.linspace(0, np.pi/2, 145):
        section(cx, apex_y, cz, -s*np.cos(a), np.sin(a))

    for x in np.linspace(cx, xa + s*APPROACH_TAPER[1], 81)[1:]:
        drop = (apex_y-road_y)*min(1, s*(x-cx)/2)
        section(x, apex_y-drop, cz+FILL_BATTER*drop, 0, 1)

    # Reflect only the side and arc. The front strip is shared, with its
    # upstream end using the mirrored toe so that the seam is watertight.
    upstream = np.array(sections[tangent:][::-1])
    upstream[:, :, 2] = 2*ZC - upstream[:, :, 2]
    sections = list(upstream) + sections[1:]

    # Front bench extension: a flat rectangle at bench level from the breastwall face out to xend = face - s*ext
    # (width = bench outer lines of both sides), wrapped like the fill before extension: side (straight) - corner (quarter cone) - end (straight)
    # - corner - side, all 1:1 down to the terrain. Unioned into the fill below so the bench simply continues.
    esecs, efoot, ecore = [], [], None
    if ext > 0:
        # sides in line with the bench outer edge along the approach (no step in plan), from the wing tip to the river end
        zr = cz + ri + FILL_BENCH_WIDTH
        zl, xend = 2*ZC - zr, face - s*ext

        def esection(u, v, dx, dz):
            toe = fill_lower_toe(u, v, bench_y, dx, dz)
            esecs.append([(u, v), toe])
            efoot.append((round(toe[0] - 0.3*dx, 4), round(toe[2] - 0.3*dz, 4)))

        for x in np.linspace(cx, xend, 31):                                # upstream side
            esection(x, zl, 0, -1)
        for a in np.linspace(0, np.pi/2, 37)[1:]:                          # corner: -Z -> river
            esection(xend, zl, -s*np.sin(a), -np.cos(a))
        for z in np.linspace(zl, zr, 12)[1:]:                              # river end
            esection(xend, z, -s, 0)
        for a in np.linspace(0, np.pi/2, 37)[1:]:                          # corner: river -> +Z
            esection(xend, zr, -s*np.cos(a), np.sin(a))
        for x in np.linspace(xend, cx, 31)[1:]:                            # downstream side
            esection(x, zr, 0, 1)
        # one common bottom so the corner sections share their inner edge exactly
        lo = min(t[1] for _, t in esecs) - 1.0
        esecs = [[(u, lo, v), (t[0], lo, t[2]), t, (u, bench_y, v)] for (u, v), t in esecs]
        ecore = box(*sorted((xend, cx)), lo, bench_y, zl, zr)

    if ION_AZ is not None:
        # Limit the cutout to the old abutment and its apron.
        half = [pt for pt in footprint if s*(pt[0]-xa) <= 10 and pt[1] > ZC]
        half.extend([[half[-1][0], road_z+0.1], [xa - s*0.5, road_z+0.1], [face - s*0.1, wing]])
        # Keep the higher upstream bank visible beyond the wing.
        mask_up = [[face - s*0.1, 2*ZC-wing], [xa - s*0.5, 2*ZC-road_z-0.1],
                   [cx + s*0.5, 2*ZC-road_z-0.1]]
        for x, z in reversed(half[:-3]):
            if s*(x-cx) > 0.5:
                continue
            # Expose the front bench and taper the mask near the new bridge.
            theta = np.arctan2(max(0, z-wing), -s*(x-cx))
            pad = 1.45*np.cos(theta)**2
            mask_up.append([round(x - s*pad*np.cos(theta), 4),
                            round(2*ZC-z - pad*np.sin(theta), 4)])
        ring = mask_up + half
        if ext > 0:
            # widen the mask over the extended bench (inset 0.3 m from the toes)
            from shapely.geometry import Polygon
            merged = Polygon(ring).buffer(0).union(Polygon(efoot).buffer(0))
            assert merged.geom_type == "Polygon"
            ring = [[round(x, 4), round(z, 4)] for x, z in list(merged.exterior.coords)[:-1]]
        with open(os.path.join(os.path.dirname(OUT), f"old_{tag.lower()}_mask.json"), "w") as fp:
            json.dump(ring, fp)

    mesh = loft(sections)
    mesh.update_faces(mesh.nondegenerate_faces() & mesh.unique_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    assert mesh.is_volume and mesh.body_count == 1
    if esecs:
        wrap = loft(esecs)
        wrap.update_faces(wrap.nondegenerate_faces() & wrap.unique_faces())
        wrap.remove_unreferenced_vertices()
        wrap.fix_normals()
        mesh = trimesh.boolean.union([mesh, wrap, ecore], engine="manifold")
        assert mesh.is_volume and mesh.body_count == 1
    # Use the neighbouring bridge in the same local frame before ion rotation.
    # Only remove the actual shared volume, leaving both bridge structures intact.
    reference = trimesh.load(os.path.join(os.path.dirname(TERRAIN), "amburayan_bridge.glb"),
                             force="scene")
    # With a bench extension the fill reaches the new bridge abutment too: cut by all of its parts.
    parts = ("Wingwalls",) + (("Footing", "Breastwall", "Backwall", "Piles") if ext > 0 else ())
    for name in (f"{tag}_{p}" for p in parts):
        cutter = reference.geometry[name].copy()
        cutter.merge_vertices(merge_tex=True, merge_norm=True)
        mesh = mesh.difference(cutter, engine="manifold")
        assert mesh.is_volume and mesh.body_count == 1
    return mesh

# abutments: inverted-T seat type (estimated after the new bridge TC-11 and photos 3/4), bearings on the seat,
# front fill (stone-faced 1:1 slopes with a 2 m bench) in front of and beside the abutment (photos 3/4)
HW = W_DECK / 2 + 0.5                                     # half width of abutment (11 m total)
for tag, xa, s in (("A1", X0, -1), ("A2", X1, 1)):       # xa = back face of backwall; s = outward (+X for A2)
    i_ = -s                                               # toward the bridge
    X = lambda a, b: tuple(sorted((xa + i_ * a, xa + i_ * b)))
    xb = xa + i_ * BRG_X
    seat = bearing_set(tag, [xb])
    ytop = top(xa); gy = ground(xa + i_ * 1.0, ZC)
    foot_top = min(gy, seat - 3.5)
    add(f"OLD_{tag}_Footing", box(*X(-2.5, 4.5), foot_top - 1.5, foot_top, ZC - HW - 0.5, ZC + HW + 0.5), "footing", "Footing",
        size_m="7.0x12.0x1.5", basis="estimate (new bridge TC-11 type)")
    ctex = CONC_TEX if tag == "A2" else None              # A2: weathered concrete skin (photo of the end abutment)
    add(f"OLD_{tag}_Breastwall", box(*X(0.0, 2.2), foot_top, seat, ZC - HW, ZC + HW), "abut", "Breastwall", tex=ctex, seat_el=round(seat, 2))
    add(f"OLD_{tag}_Backwall", box(*X(0.0, 0.5), seat, ytop, ZC - HW, ZC + HW), "abut", "Backwall", tex=ctex, top_el=round(ytop, 2))
    wing_top = round(ytop + 0.25, 3) if tag == "A1" else ytop + 0.25
    wings = [box(*X(-3.5, 0.0), foot_top, wing_top, ZC + sd * (HW - 0.2) - 0.2, ZC + sd * (HW - 0.2) + 0.2) for sd in (-1, 1)]
    add(f"OLD_{tag}_Wingwalls", trimesh.util.concatenate(wings), "abut", "Wingwall", tex=ctex)
    # front fill (앞성토), same rule at both ends; A2 bench = wing top - 5.7 m (seat - 2.24 m, as at A1)
    tip = wings[1].bounds[0, 0] if s < 0 else wings[1].bounds[1, 0]
    FILL_TIPS[tag] = (tip, *wings[1].bounds[1, 1:])
    bench = A1_BENCH_Y if tag == "A1" else wing_top - FILL_BATTER * (3.5 + 2.2)
    FILL_BENCH[tag] = bench
    add(f"OLD_{tag}_SlopeProtection", front_fill(tag, xa, s, bench, HW, wings[1], FILL_EXT[tag]), "riprap", "RiprapRevetment", tex=STONE_TEX,
        steps=1, bench_el=round(bench, 3), bench_ext_m=FILL_EXT[tag], slope="1:1", bench_m=FILL_BENCH_WIDTH, skin="stone.jpg 2m tile (procedural)",
        basis="photos 3/4 (A1 front fill); A2 by the same rule (user 2026-12-18)")

# solar street lights: both edges, staggered (photos 2 & 10: poles on both railings, alternating),
# 26.75 m along the bridge (53.5 m on each side); 9 m pole, 1.5 m arm toward roadway, panel + lamp
poles, panels, lamps = [], [], []
for k, px in enumerate(np.arange(X0 + 13.0, X1 - 5, SPAN/2)):
    side = 1 if k % 2 == 0 else -1
    zl = ZC + side * (W_DECK/2 - 0.35)
    y0 = top(px) + 0.25
    c = trimesh.creation.cylinder(radius=0.08, height=9.0, sections=12)
    c.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0])); c.apply_translation([px, y0 + 4.5, zl]); poles.append(c)
    za, zb = sorted((zl, zl - side * 1.5))
    poles.append(box(px - 0.04, px + 0.04, y0 + 8.7, y0 + 8.8, za, zb))                       # arm toward roadway
    panels.append(box(px - 0.45, px + 0.45, y0 + 9.0, y0 + 9.05, zl - 0.5, zl + 0.5))         # solar panel on top
    zh = zl - side * 1.45
    lamps.append(box(px - 0.20, px + 0.20, y0 + 8.55, y0 + 8.7, zh - 0.25, zh + 0.25))        # luminaire head
add("OLD_StreetLight_Poles", trimesh.util.concatenate(poles), "pole", "StreetLightPole", count=len(lamps), spacing_m=SPAN/2, layout="both sides staggered", height_m=9.0)
add("OLD_StreetLight_Panels", trimesh.util.concatenate(panels), "panel", "SolarPanel")
add("OLD_StreetLight_Lamps", trimesh.util.concatenate(lamps), "lamp", "Luminaire")

# approach roads (photo of the bridge end + assumptions): straight tangent extension of the bridge axis, 80 m each end.
# 2 x 3.35 m lanes + 2 x 2.0 m shoulders (paved 10.7 m), road surface held level at the bridge-end crown,
# earth embankment 1:1.5 down to the DEM. On the new-bridge side (Z-) the toe may not pass Z = 9.0 m (outside the new
# bridge wingwalls); where the slope would, a retaining wall is assumed instead. Sidewalk + striped concrete block parapet
# continued 3.5 m (wingwall length) past the joint, then W-beam guardrail (posts @ 2 m) for 30 m, and a name monument +
# round sign on the downstream side, as in the site photo. Alignment/heights are NOT surveyed.
APP_L, APP_STEP = 80.0, 4.0
RW, SH = 3.35, 2.0                                         # lane, shoulder width
PW = RW + SH                                              # half paved width 5.35
BW = APP_BERM_WIDTH                                             # half crest width incl. guardrail berm 5.85
SLOPE, Z_LIMIT = APP_SIDE_SLOPE, 9.0
GR_L, GR_Z = 30.0, PW + 0.25 - 0.74  # shift both sides toward the road centre
CONE_L = {"A2": 8.0}                                       # end slope covered with grouted cobbles (A2 photo)
EXT_L, EXT_T, EXT_H, EXT_BAND = 3.5, 0.3, 1.1, 0.25        # sidewalk + block parapet past the joint = wingwall length
MON_GAP, MON_Z = 2.0, BW + 0.5                             # monument: 2 m past the block end, just outside the guardrail
SIGN_GAP, SIGN_Z, SIGN_TOP = 1.0, BW + 1.6, 3.5            # sign: beside/behind the monument, board top 3.5 m above road

def arrowhead(x, y0, zc, w, h, t):
    """Pointed finial (pentagon w x h, thickness t along X) standing on y0, centred at (x, zc)."""
    from shapely.geometry import Polygon
    poly = Polygon([(-w / 2, 0), (w / 2, 0), (w / 2, 0.55 * h), (0, h), (-w / 2, 0.55 * h)])
    m = trimesh.creation.extrude_polygon(poly, t)                # local (a, b, c): a -> -Z, b -> Y, c -> X
    m.apply_translation([0, 0, -t / 2])
    m.apply_transform(np.array([[0, 0, 1, x], [0, 1, 0, y0], [-1, 0, 0, zc], [0, 0, 0, 1]], dtype=float))
    return m

for tag, xa, s in (("A1", X0, -1), ("A2", X1, 1)):         # s = outward along X
    yr = top(xa)                                          # crown at the bridge end, held level
    xs = [xa + s * d for d in np.arange(0.0, APP_L + 0.01, APP_STEP)]
    tip_x, tip_y, tip_z = FILL_TIPS[tag]
    xs = sorted(set(xs + [tip_x, tip_x + s*2]), reverse=s < 0)
    secs, walls = [], []
    for x in xs:
        sec = []
        for sd in (-1, 1):
            zc_ = ZC + sd * BW
            h = max(yr - ground(x, zc_), 0.3)
            zt = zc_ + sd * SLOPE * h
            if sd > 0 or s*(x-xa) < APPROACH_TAPER[1]:
                # Keep the earth core inside the stone face and blend back to natural fill.
                zc_ = tip_z + FILL_BATTER * (tip_y-yr) * np.clip(s*(x-tip_x)/2, 0, 1)
                if s*(x-tip_x) <= 0:  # bury the earth face inside the concrete wing
                    zc_ -= 0.08
                start, end = APPROACH_TAPER
                blend = np.clip((s*(x-xa) - start) / (end - start), 0, 1)
                if sd < 0:
                    zc_ = (2*ZC-zc_)*(1-blend) + (ZC-BW)*blend
                zt = zc_ + (zt - zc_) * blend
            if sd < 0 and zt < Z_LIMIT:                    # toward the new bridge: retaining wall instead of slope
                zt = zc_; walls.append(x)
            sec.append((sd, zc_, zt, ground(x, zt)))
        (_, zlc, zlt, gl), (_, zrc, zrt, gr) = sec
        secs.append([(x, min(gl, yr) - 0.5, zlt), (x, yr, zlc), (x, yr, zrc), (x, min(gr, yr) - 0.5, zrt)])  # cut: buried 0.5 m
    n_cone = int(round(CONE_L.get(tag, 0) / APP_STEP))   # first n_cone steps behind the abutment: cobble-covered slope
    if n_cone:
        cone = secs[:n_cone + 1]
        add(f"OLD_{tag}_EndSlope_Cobble", loft(cone[::-1] if s < 0 else cone), "earth", "SlopeProtection", tex=COBBLE_TEX,
            length_m=CONE_L[tag], basis="photo of the end abutment (grouted river cobbles on the end slope)")
        secs = secs[n_cone:]
    if s < 0:
        secs = secs[::-1]
    add(f"OLD_{tag}_Approach_Embankment", loft(secs), "earth", "Embankment", length_m=APP_L - CONE_L.get(tag, 0), side_slope="1:1.5",
        basis="assumed (DEM 30 m; straight tangent; level at bridge-end crown)")
    if walls:
        wx = sorted(walls); w0, w1 = wx[0] - APP_STEP / 2, wx[-1] + APP_STEP / 2
        zw = ZC - BW
        add(f"OLD_{tag}_Approach_RetainingWall",
            sweep_rect(max(min(w0, w1), min(xa, xa + s * APP_L)), min(max(w0, w1), max(xa, xa + s * APP_L)), zw - 0.3, zw,
                       lambda x: ground(x, zw) - 0.5, lambda x: yr + 0.1),
            "abut", "RetainingWall", basis="assumed: keeps the embankment outside the new bridge wingwalls (Z >= 9 m)")
    x0_, x1_ = sorted((xa, xa + s * APP_L))
    road = lambda x: yr + 0.05
    add(f"OLD_{tag}_Approach_Asphalt", sweep_rect(x0_, x1_, ZC - PW, ZC + PW, lambda x: yr, road), "asphalt",
        "ApproachRoad", length_m=APP_L, lanes="2 x 3.35 m", shoulders_m=SH, alignment="straight tangent (assumed)")
    yl = [sweep_rect(x0_, x1_, ZC + o - 0.06, ZC + o + 0.06, road, lambda x: road(x) + 0.01) for o in (-0.12, 0.12)]
    wl = [sweep_rect(x0_, x1_, ZC + o - 0.075, ZC + o + 0.075, road, lambda x: road(x) + 0.01) for o in (-RW, RW)]
    add(f"OLD_{tag}_Approach_MarkingYellow", trimesh.util.concatenate(yl), "yellow", "LaneMarking", pattern="double solid yellow")
    add(f"OLD_{tag}_Approach_MarkingWhite", trimesh.util.concatenate(wl), "white", "LaneMarking", pattern="solid white edge")
    # sidewalk continued past the expansion joint for the wingwall length, with a solid concrete block parapet
    # (instead of the steel railing) painted in black/white bands over its full length (site photo + user, 2026-12-18).
    # The block replaces the separate end block; the W-beam guardrail starts at its outer end.
    walks, eb = [], {"white": [], "black": []}
    nb = int(round(EXT_L / EXT_BAND))
    for sd in (-1, 1):
        ze = ZC + sd * W_DECK / 2
        zin = ze - sd * 1.2
        walks.append(box(*sorted((xa, xa + s * EXT_L)), yr, yr + 0.25, *sorted((ze, zin))))
        zb0, zb1 = sorted((ze, ze - sd * EXT_T))
        for k in range(nb):
            a_, b_ = sorted((xa + s * EXT_BAND * k, xa + s * EXT_BAND * (k + 1)))
            eb["white" if k % 2 == 0 else "black"].append(box(a_, b_, yr + 0.25, yr + 0.25 + EXT_H, zb0, zb1))
    add(f"OLD_{tag}_Sidewalk_Ext", trimesh.util.concatenate(walks), "curb", "Sidewalk", length_m=EXT_L,
        basis="wingwall length past the expansion joint (photo + user)")
    for col, parts in eb.items():
        add(f"OLD_{tag}_BlockParapet_{col.title()}", trimesh.util.concatenate(parts), col, "ConcreteBlockParapet",
            length_m=EXT_L, thickness_m=EXT_T, height_m=EXT_H, pattern="black/white bands, full length (photo + user)")
    # W-beam guardrail on posts @ 2 m, both sides, from the end of the block parapet for GR_L
    posts, beams, fittings = [], [], []
    for sd in (-1, 1):
        zg = ZC + sd * GR_Z
        end = xa + s * EXT_L
        g0, g1 = sorted((end, end + s*GR_L))
        beam_z = zg - sd*0.06
        beams.append(box(g0, g1, yr+0.43, yr+0.74, beam_z-0.04, beam_z+0.04))
        # Schematic galvanized collar around the beam at the striped block face.
        a, b = sorted((end, end+s*0.12))
        for sign in (-1, 1):
            edge = beam_z + sign*0.055
            fittings.append(box(a, b, yr+0.43, yr+0.74, edge-0.015, edge+0.015))
        for y in (yr+0.415, yr+0.755):
            fittings.append(box(a, b, y-0.015, y+0.015, beam_z-0.07, beam_z+0.07))
        # Keep the first post clear of the concrete and retain the remote endpoint.
        for dist in np.r_[0.30, np.arange(2.0, GR_L+0.01, 2.0)]:
            px = end + s*dist
            post_z = zg + sd*0.08
            posts.append(box(px-0.08, px+0.08, yr-0.4, yr+0.75, post_z-0.08, post_z+0.08))
            z0, z1 = sorted((zg, zg-sd*0.02))
            fittings.append(box(px-0.075, px+0.075, yr+0.46, yr+0.71, z0, z1))
    add(f"OLD_{tag}_Guardrail_Fittings", trimesh.util.concatenate(fittings), "galv", "Guardrail", basis="schematic collar and spacers")
    add(f"OLD_{tag}_Guardrail_Posts", trimesh.util.concatenate(posts), "post", "GuardrailPost", spacing_m=2.0, first_offset_m=0.30, first_spacing_m=1.70)
    add(f"OLD_{tag}_Guardrail_WBeam", trimesh.util.concatenate(beams), "galv", "Guardrail", length_m=GR_L, height_m=0.74)
    # bridge-name monument and round-emblem sign outside the downstream (+Z) guardrail, both ends (site photo, user
    # 2026-12-18; plain shapes, no lettering). Faces point outward along X, toward approaching traffic.
    # visible ground: embankment side slope, or the DEM where it is higher (never above the road)
    surf = lambda x, z: min(max(ground(x, z), yr - max(0.0, z - ZC - BW) / SLOPE), yr)
    mx, mz = xa + s * (EXT_L + MON_GAP), ZC + MON_Z
    base = min(surf(mx, mz - 0.4), surf(mx, mz + 0.4)) - 0.4
    ped_top = yr + 1.0
    face = mx + s * 0.6                                                 # outer face of the pedestal
    mon = [box(mx - 0.6, mx + 0.6, base, ped_top, mz - 0.4, mz + 0.4)]
    for dz, w, h in ((-0.33, 0.32, 1.05), (0.0, 0.42, 1.5), (0.33, 0.32, 1.05)):   # three arrowhead finials
        mon.append(arrowhead(mx, ped_top, mz + dz, w, h, 0.16))
    add(f"OLD_{tag}_Monument", trimesh.util.concatenate(mon), "abut", "Monument", size_m="1.2x0.8 pedestal, finials 1.5 m",
        basis="site photo (shape and size estimated, no lettering)")
    plq = trimesh.creation.cylinder(radius=0.3, height=0.04, sections=32)
    plq.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    plq.apply_translation([face + s * 0.02, yr + 0.55, mz])
    add(f"OLD_{tag}_Monument_Plaque", plq, "bronze", "Monument", basis="site photo (round plaque, no lettering)")
    sx, sz = xa + s * (EXT_L + SIGN_GAP), ZC + SIGN_Z
    sign = []
    for dz in (-0.75, 0.75):
        pb = surf(sx, sz + dz) - 0.5
        c = trimesh.creation.cylinder(radius=0.05, height=yr + SIGN_TOP - pb, sections=12)
        c.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
        c.apply_translation([sx, (yr + SIGN_TOP + pb) / 2, sz + dz])
        sign.append(c)
    add(f"OLD_{tag}_Sign_Posts", trimesh.util.concatenate(sign), "galv", "SignPost", height_m=SIGN_TOP)
    bx = sx + s * 0.08                                                  # board in front of the posts
    add(f"OLD_{tag}_Sign_Board", box(bx - 0.025, bx + 0.025, yr + SIGN_TOP - 1.2, yr + SIGN_TOP, sz - 0.9, sz + 0.9), "white",
        "Sign", size_m="1.8x1.2", basis="site photo (round emblem sign, no lettering)")
    emb = trimesh.creation.cylinder(radius=0.45, height=0.02, sections=40)
    emb.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    emb.apply_translation([bx + s * 0.035, yr + SIGN_TOP - 0.6, sz])
    add(f"OLD_{tag}_Sign_Emblem", emb, "bronze", "Sign", basis="site photo (round emblem, no artwork)")

joints.emit(add)
scene.export(OUT)
print(len(meta), "objects; lights", len(lamps))
