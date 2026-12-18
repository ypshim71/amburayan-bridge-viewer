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
G_END, BRG_X = 0.6, 1.25        # girder end / abutment bearing line from back face of backwall (estimate)
FOOT_T = 1.5

COL = {"girder": [0.48, 0.24, 0.17, 1], "deck": [0.78, 0.77, 0.74, 1], "pier": [0.83, 0.82, 0.77, 1],
       "footing": [0.93, 0.93, 0.91, 1], "rail": [0.80, 0.27, 0.16, 1], "curb": [0.88, 0.88, 0.86, 1],
       "pole": [0.85, 0.86, 0.88, 1], "panel": [0.12, 0.16, 0.30, 1], "lamp": [1.0, 0.95, 0.75, 1],
       "abut": [0.80, 0.79, 0.75, 1], "riprap": [0.60, 0.58, 0.54, 1],
       "asphalt": [0.22, 0.22, 0.23, 1], "rubber": [0.08, 0.08, 0.09, 1], "plate": [0.45, 0.30, 0.24, 1],
       "galv": [0.72, 0.73, 0.74, 1], "mortar": [0.86, 0.84, 0.78, 1], "yellow": [0.95, 0.72, 0.10, 1], "white": [0.96, 0.96, 0.94, 1],
       "earth": [0.56, 0.48, 0.37, 1], "black": [0.08, 0.08, 0.08, 1], "post": [0.84, 0.73, 0.52, 1]}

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
for gz in G_Z:
    zc = ZC + gz
    gs.append(sweep_rect(X0 + G_END, X1 - G_END, zc - 0.30, zc + 0.30, lambda x: slab_bot(x) - 0.04, slab_bot))          # top flange
    gs.append(sweep_rect(X0 + G_END, X1 - G_END, zc - 0.01, zc + 0.01, g_bot, slab_bot))                              # web
    gs.append(sweep_rect(X0 + G_END, X1 - G_END, zc - 0.40, zc + 0.40, g_bot, lambda x: g_bot(x) + 0.06))             # bottom flange
add("OLD_PlateGirders", trimesh.util.concatenate(gs), "girder", "SteelPlateGirder", count=len(G_Z), depth_m=G_D)
# cross beams (I-section) between the two girders: upper cross beams every SPAN/10 supporting the deck,
# full-depth support cross beams over piers and abutments (photo 9 shows cross members under the deck)
cb_mid, cb_sup = [], []
zl_, zr_ = ZC + G_Z[0] + 0.01, ZC + G_Z[1] - 0.01
sup_x = [X0 + BRG_X] + [SPAN * i for i in range(1, NSPAN)] + [X1 - BRG_X]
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

def bearing_set(tag, x):
    """Bearings after photo 5: stepped mortar pedestal, bolted steel base plate, laminated rubber block,
    steel sole plate; L-shaped concrete side stopper with anchor bolts; bearing stiffeners on the web."""
    gtop = g_bot(x) - BRG_H
    ped, steel, rub, sole, stop, nuts, stiff = [], [], [], [], [], [], []
    for gz in G_Z:
        z = ZC + gz; y = gtop
        ped += [box(x - 0.65, x + 0.65, y, y + 0.15, z - 0.65, z + 0.65), box(x - 0.57, x + 0.57, y + 0.15, y + 0.25, z - 0.57, z + 0.57)]
        y += 0.25
        steel.append(box(x - 0.52, x + 0.52, y, y + 0.04, z - 0.52, z + 0.52))
        for dx in (-0.44, 0.0, 0.44):
            for dz in (-0.44, 0.44):
                n_ = trimesh.creation.cylinder(radius=0.04, height=0.05, sections=6); n_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
                n_.apply_translation([x + dx, y + 0.065, z + dz]); nuts.append(n_)
        rub.append(box(x - 0.45, x + 0.45, y + 0.04, y + 0.29, z - 0.40, z + 0.40))
        sole.append(box(x - 0.50, x + 0.50, y + 0.29, y + 0.33, z - 0.48, z + 0.48))
        sz = -1 if gz > 0 else 1                           # side stopper on the inner side of each girder
        zs0, zs1 = sorted((z + sz * 0.62, z + sz * 1.10))
        stop += [box(x - 0.55, x + 0.55, gtop + 0.25, gtop + 0.55, zs0, zs1),
                 box(x - 0.55, x + 0.55, gtop + 0.55, gtop + 0.85, *sorted((z + sz * 0.86, z + sz * 1.10)))]
        for dx in (-0.3, 0.0, 0.3):
            n_ = trimesh.creation.cylinder(radius=0.06, height=0.08, sections=6); n_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
            n_.apply_translation([x + dx, gtop + 0.59, z + sz * 0.74]); nuts.append(n_)
        gb = g_bot(x); gt = slab_bot(x)
        for dx in (-0.25, 0.25):
            for sd in (-1, 1):
                stiff.append(box(x + dx - 0.012, x + dx + 0.012, gb + 0.05, gt - 0.04, *sorted((z + sd * 0.01, z + sd * 0.24))))
    add(f"OLD_{tag}_BearingPedestals", trimesh.util.concatenate(ped), "mortar", "BearingPedestal")
    add(f"OLD_{tag}_BearingBasePlates", trimesh.util.concatenate(steel), "galv", "BearingBasePlate")
    add(f"OLD_{tag}_LaminatedRubber", trimesh.util.concatenate(rub), "rubber", "LaminatedRubberBearing", count=len(G_Z), size_m="0.90x0.80x0.25")
    add(f"OLD_{tag}_SolePlates", trimesh.util.concatenate(sole), "plate", "SolePlate")
    add(f"OLD_{tag}_SideStoppers", trimesh.util.concatenate(stop), "mortar", "SideStopper")
    add(f"OLD_{tag}_AnchorNuts", trimesh.util.concatenate(nuts), "galv", "AnchorBolt")
    add(f"OLD_{tag}_BearingStiffeners", trimesh.util.concatenate(stiff), "girder", "BearingStiffener")
    return gtop

# piers + footings (footing top at ground, partly exposed as in photos)
for i in range(1, NSPAN):
    x = SPAN * i
    gtop = bearing_set(f"P{i}", x)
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

# Concept dimensions for the downstream side of the A1 approach.
A1_APPROACH_TAPER = (12.0, 20.0)
APP_BERM_WIDTH, APP_SIDE_SLOPE = 5.85, 1.5
A1_BENCH_Y = 31.317
A1_BATTER = 1.0  # horizontal run per metre of vertical drop
A1_BENCH_WIDTH = 2.0

def a1_ground_toe(x, z, tread_y):
    return min(ground(x, z) - 0.15, tread_y - 0.25)

def a1_lower_toe(x, z, tread_y, outward_x, outward_z):
    """Intersect the A1 batter ray with the model terrain."""
    lo, hi = 0.0, max(tread_y - float(H.min()) + 0.15, 0.25)
    for _ in range(36):
        drop = (lo + hi) / 2
        run = A1_BATTER * drop
        terrain = a1_ground_toe(x + outward_x * run, z + outward_z * run, tread_y)
        if tread_y - drop > terrain:
            lo = drop
        else:
            hi = drop
    run = A1_BATTER * hi
    return x + outward_x * run, tread_y - hi, z + outward_z * run

def a1_revetment(xa, bench_y, half_width, wing_mesh):
    """Offset the wall crest and the cone at the actual downstream wing tip."""
    cx, apex_y, cz = wing_mesh.bounds[0, 0], *wing_mesh.bounds[1, 1:]
    face, wing = xa + 2.2, cz
    road_y = top(xa)
    road_z = cz + A1_BATTER * (apex_y - road_y)
    ri = A1_BATTER * (apex_y - bench_y)
    # In plan the breastwall and downstream return are tangent to one circle.
    # The wing tip, bench and face must agree at the model's millimetre precision.
    assert np.isclose(cx + ri, face, atol=1e-6, rtol=0)
    sections, footprint = [], []

    def section(u, height, v, dx, dz):
        run = A1_BATTER * (height - bench_y)
        ix, iz = u + run*dx, v + run*dz
        ox, oz = ix + A1_BENCH_WIDTH*dx, iz + A1_BENCH_WIDTH*dz
        toe = a1_lower_toe(ox, oz, bench_y, dx, dz)
        if u < cx and ground(u, oz) > bench_y + 0.15:
            # Once the bank covers the bench, cut the upper slope at the ground.
            toe = a1_lower_toe(u, v, height, dx, dz)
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
        section(face, bench_y, z, 1, 0)
    tangent = len(sections) - 1
    for a in np.linspace(0, np.pi/2, 145):
        section(cx, apex_y, cz, np.cos(a), np.sin(a))

    for x in np.linspace(cx, xa - A1_APPROACH_TAPER[1], 81)[1:]:
        drop = (apex_y-road_y)*min(1, (cx-x)/2)
        section(x, apex_y-drop, cz+A1_BATTER*drop, 0, 1)

    # Reflect only the side and arc. The front strip is shared, with its
    # upstream end using the mirrored toe so that the seam is watertight.
    upstream = np.array(sections[tangent:][::-1])
    upstream[:, :, 2] = 2*ZC - upstream[:, :, 2]
    sections = list(upstream) + sections[1:]

    if ION_AZ is not None:
        # Limit the cutout to the old abutment and its apron.
        half = [pt for pt in footprint if pt[0] >= xa-10 and pt[1] > ZC]
        half.extend([[half[-1][0], road_z+0.1], [0., road_z+0.1], [face+0.1, wing]])
        # Keep the higher upstream bank visible beyond the wing.
        mask_up = [[face+0.1, 2*ZC-wing], [0., 2*ZC-road_z-0.1],
                   [cx-0.5, 2*ZC-road_z-0.1]]
        for x, z in reversed(half[:-3]):
            if x < cx-0.5:
                continue
            # Expose the front bench and taper the mask near the new bridge.
            theta = np.arctan2(max(0, z-wing), x-cx)
            pad = 1.45*np.cos(theta)**2
            mask_up.append([round(x + pad*np.cos(theta), 4),
                            round(2*ZC-z - pad*np.sin(theta), 4)])
        ring = mask_up + half
        with open(os.path.join(os.path.dirname(OUT), "old_a1_mask.json"), "w") as fp:
            json.dump(ring, fp)

    mesh = loft(sections)
    mesh.update_faces(mesh.nondegenerate_faces() & mesh.unique_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    assert mesh.is_volume and mesh.body_count == 1
    # Use the neighbouring bridge in the same local frame before ion rotation.
    # Only remove the actual shared volume, leaving both bridge structures intact.
    reference = trimesh.load(os.path.join(os.path.dirname(TERRAIN), "amburayan_bridge.glb"),
                             force="scene")
    for name in ("A1_Wingwalls",):
        cutter = reference.geometry[name].copy()
        cutter.merge_vertices(merge_tex=True, merge_norm=True)
        mesh = mesh.difference(cutter, engine="manifold")
        assert mesh.is_volume and mesh.body_count == 1
    return mesh

# abutments: inverted-T seat type (estimated after the new bridge TC-11 and photos 3/4), bearings on the seat,
# stepped boulder revetment in front of and beside the abutment (photos 3/4)
HW = W_DECK / 2 + 0.5                                     # half width of abutment (11 m total)
for tag, xa, s in (("A1", X0, -1), ("A2", X1, 1)):       # xa = back face of backwall; s = outward (+X for A2)
    i_ = -s                                               # toward the bridge
    X = lambda a, b: tuple(sorted((xa + i_ * a, xa + i_ * b)))
    xb = xa + i_ * BRG_X
    seat = bearing_set(tag, xb)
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
    if tag == "A2":
        A2_SEAT, A2_FRONT, A2_STEPW = seat, xa + i_ * 2.2, HW + 2 * 2.0   # outer edge of the 2-step masonry below
    # stepped boulder revetment: 2 steps (user request) rising from the river bed to just under the seat
    nst = 2; y0 = foot_top - 0.5; hs = (seat - 0.6 - y0) / nst
    steps = []
    if tag == "A1":
        a1_tip = wings[1].bounds[0, 0], *wings[1].bounds[1, 1:]
        steps.append(a1_revetment(xa, A1_BENCH_Y, HW, wings[1]))
    for k in range(0 if tag == "A1" else nst):
        reach = (nst - k) * 3.5                           # front steps recede toward the breastwall
        ya, yb = y0 + k * hs, y0 + (k + 1) * hs
        half_step = HW + (nst - k) * 2.0
        steps.append(box(*X(2.2, 2.2 + reach), ya, yb, ZC - half_step, ZC + half_step))
        for sd in (-1, 1):                                # side steps along the wingwalls
            z0_ = ZC + sd * HW
            z1_ = ZC + sd * half_step
            steps.append(box(*X(-3.5, 2.2), ya, yb, *sorted((z0_, z1_))))
    add(f"OLD_{tag}_SlopeProtection", trimesh.util.concatenate(steps), "riprap", "RiprapRevetment", tex=STONE_TEX, steps=1 if tag == "A1" else nst, skin="stone.jpg 2m tile (procedural)", basis="photos 3/4 (stepped boulder masonry)")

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
# bridge wingwalls); where the slope would, a retaining wall is assumed instead. Striped concrete end blocks at the railing
# ends and W-beam guardrail (posts @ 2 m) for 30 m, as in the site photo. Alignment/heights are NOT surveyed.
APP_L, APP_STEP = 80.0, 4.0
RW, SH = 3.35, 2.0                                         # lane, shoulder width
PW = RW + SH                                              # half paved width 5.35
BW = APP_BERM_WIDTH                                             # half crest width incl. guardrail berm 5.85
SLOPE, Z_LIMIT = APP_SIDE_SLOPE, 9.0
GR_L, GR_Z = 30.0, PW + 0.25 - 0.74  # shift both sides toward the road centre
CONE_L = {"A2": 8.0}                                       # end slope covered with grouted cobbles (A2 photo)

for tag, xa, s in (("A1", X0, -1), ("A2", X1, 1)):         # s = outward along X
    yr = top(xa)                                          # crown at the bridge end, held level
    xs = [xa + s * d for d in np.arange(0.0, APP_L + 0.01, APP_STEP)]
    if tag == "A1":
        xs = sorted(set(xs + [a1_tip[0], a1_tip[0]-2]), reverse=True)
    secs, walls = [], []
    for x in xs:
        sec = []
        for sd in (-1, 1):
            zc_ = ZC + sd * BW
            h = max(yr - ground(x, zc_), 0.3)
            zt = zc_ + sd * SLOPE * h
            if tag == "A1" and (sd > 0 or xa-x < A1_APPROACH_TAPER[1]):
                # Keep the earth core inside the stone face and blend back to natural fill.
                tip_x, tip_y, tip_z = a1_tip
                zc_ = tip_z + A1_BATTER * (tip_y-yr) * np.clip((tip_x-x)/2, 0, 1)
                if x >= tip_x:  # bury the earth face inside the concrete wing
                    zc_ -= 0.08
                start, end = A1_APPROACH_TAPER
                blend = np.clip((xa - x - start) / (end - start), 0, 1)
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
    # striped end blocks at the railing ends (black/white bands), 1.2 m long, 0.6 m wide, 1.1 m high
    eb = {"white": [], "black": []}
    for sd in (-1, 1):
        zb = ZC + sd * (W_DECK / 2 - 0.4)
        for k in range(6):
            a_, b_ = sorted((xa + s * 0.2 * k, xa + s * 0.2 * (k + 1)))
            eb["white" if k % 2 == 0 else "black"].append(box(a_, b_, yr, yr + 1.1, zb - 0.3, zb + 0.3))
    for col, parts in eb.items():
        add(f"OLD_{tag}_EndBlocks_{col.title()}", trimesh.util.concatenate(parts), col, "EndBlock", pattern="black/white bands (photo)")
    # W-beam guardrail on posts @ 2 m, both sides, from the end block for GR_L
    posts, beams, fittings = [], [], []
    for sd in (-1, 1):
        zg = ZC + sd * GR_Z
        end = xa + s * 1.2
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

# A2 (end, Sudipen side) bank revetment from the site photo: sloped grouted river-cobble wall (about 1:1) along the river
# bank in front of the abutment, concrete coping on top, continuing the stepped boulder masonry at the bridge corner.
# Downstream side only (Z+) up to ZC + 30 m; the upstream side is left to the new bridge (Z < ZC - step width).
REV_SLOPE, REV_L, COP_W, COP_H = 1.0, 30.0, 0.6, 0.5
yt = A2_SEAT - 0.6                                         # same top as the stepped masonry
xt = A2_FRONT                                              # front face of the breastwall
zs = np.arange(ZC + A2_STEPW, ZC + REV_L + 0.01, 2.0)
rsecs = []
for z in zs:
    h = max(yt - ground(xt, z), 0.5)
    xtoe = xt - REV_SLOPE * h
    gy = min(ground(xtoe, z), yt) - 0.5
    rsecs.append([(xt + COP_W, yt, z), (xt, yt, z), (xtoe, gy, z), (xt + COP_W, gy, z)])
add("OLD_A2_BankRevetment", loft(rsecs), "riprap", "BankRevetment", tex=COBBLE_TEX, slope="1:1", length_m=round(zs[-1] - zs[0], 1),
    top_el=round(yt, 2), basis="photo of the end abutment (grouted river-cobble bank wall); extent assumed")
# earth bank top behind the coping (8 m, then 1:1.5 down to the DEM) so the wall does not stand free
bsecs = []
for z in zs:
    xb = xt + COP_W + 8.0
    h = max(yt - ground(xb, z), 0.3)
    gy = min(ground(xt, z), yt) - 0.5
    bsecs.append([(xt + COP_W, yt, z), (xb, yt, z), (xb + 1.5 * h, gy, z), (xt + COP_W, gy, z)])
add("OLD_A2_BankFill", loft(bsecs), "earth", "Embankment", basis="assumed: bank top behind the revetment")
add("OLD_A2_Coping", box(xt - 0.1, xt + COP_W, yt, yt + COP_H, zs[0], zs[-1]), "abut", "Coping", tex=CONC_TEX,
    size_m=f"{COP_W}x{COP_H}", basis="photo of the end abutment")

joints.emit(add)
scene.export(OUT)
print(len(meta), "objects; lights", len(lamps))
