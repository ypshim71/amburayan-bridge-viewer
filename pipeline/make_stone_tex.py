"""Procedural tileable textures for the old bridge (512 px = 2 m). Photos are NOT used as textures.
usage: make_stone_tex.py OUT.jpg [stone|cobble|concrete]
  stone    - boulder masonry (large rounded stones in mortar), stepped slope protection (default, unchanged)
  cobble   - grouted small river cobbles (~0.15-0.25 m) in light mortar, sloped bank revetment (A2 photo)
  concrete - weathered concrete with stains, abutment walls and coping
"""
import sys, numpy as np
from PIL import Image, ImageFilter
N = 512
KIND = sys.argv[2] if len(sys.argv) > 2 else "stone"


def voronoi(rng, n_pts):
    pts = rng.random((n_pts, 2)) * N
    P = np.vstack([pts + [dx, dy] for dx in (-N, 0, N) for dy in (-N, 0, N)])   # replicate for seamless wrap
    yy, xx = np.mgrid[0:N, 0:N]
    d = np.full((N, N, 2), 1e9)
    idx = np.zeros((N, N), int)
    for k, (px, py) in enumerate(P):
        dd = (xx - px) ** 2 + (yy - py) ** 2
        m1 = dd < d[..., 0]
        d[..., 1] = np.where(m1, d[..., 0], np.minimum(d[..., 1], dd))
        idx = np.where(m1, k % n_pts, idx)
        d[..., 0] = np.where(m1, dd, d[..., 0])
    return np.sqrt(d[..., 1]) - np.sqrt(d[..., 0]), idx        # distance to cell border, cell id


def periodic_blur(a, sigma):
    """Gaussian blur with wrap-around (keeps the texture tileable)."""
    f = np.fft.fftfreq(N)
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


if KIND == "stone":
    rng = np.random.default_rng(7)
    n_pts = 70
    edge, idx = voronoi(rng, n_pts)
    base = rng.uniform(0.45, 0.78, n_pts)[idx]
    tint = np.stack([base * 1.02, base * 0.98, base * 0.90], -1)
    shade = np.clip(edge / 14.0, 0, 1) ** 0.6                 # rounded stone shading
    stone = tint * (0.55 + 0.45 * shade[..., None])
    mortar = np.array([0.42, 0.40, 0.37])
    img = np.where((edge < 3.0)[..., None], mortar, stone)
    img += rng.normal(0, 0.025, img.shape)
    blur = 0.6
elif KIND == "cobble":
    # rounded river cobbles (ellipses with dome shading, lit from the upper left) packed on a jittered grid in mortar
    rng = np.random.default_rng(11)
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    mn = periodic_blur(rng.random((N, N)), 6); mn = (mn - mn.mean()) / (np.abs(mn - mn.mean()).max() + 1e-9)
    img = np.stack([np.full((N, N), 0.62)] * 3, -1) * np.array([1.0, 0.97, 0.90]) * (1 + 0.05 * mn[..., None])
    G = 13; cell = N / G                                      # 13 x 13 stones per 2 m tile (~0.15 m)
    L = np.array([-0.45, -0.55, 0.70]); L /= np.linalg.norm(L)
    for gi in range(G):
        for gj in range(G):
            cx = (gi + 0.5 + rng.uniform(-0.25, 0.25)) * cell; cy = (gj + 0.5 + rng.uniform(-0.25, 0.25)) * cell
            a_, b_ = cell * rng.uniform(0.50, 0.64), cell * rng.uniform(0.40, 0.52); th = rng.uniform(0, np.pi)
            col = rng.uniform(0.45, 0.80) * np.array([1.0 + rng.uniform(-0.04, 0.05), 0.97, 0.92 + rng.uniform(-0.05, 0.03)])
            for ox in (-N, 0, N):
                for oy in (-N, 0, N):
                    dx, dy = xx - (cx + ox), yy - (cy + oy)
                    u = (dx * np.cos(th) + dy * np.sin(th)) / a_; v = (-dx * np.sin(th) + dy * np.cos(th)) / b_
                    r2 = u * u + v * v; m = r2 < 1.0
                    if not m.any():
                        continue
                    h = np.sqrt(np.clip(1 - r2[m], 0, 1))
                    nrm = np.stack([u[m] * 0.8, v[m] * 0.8, h], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
                    lit = np.clip(nrm @ L, 0, 1)
                    img[m] = col * (0.45 + 0.6 * lit[:, None]) * (0.85 + 0.15 * h[:, None])
    img += rng.normal(0, 0.02, img.shape)
    blur = 0.7
elif KIND == "concrete":
    rng = np.random.default_rng(3)
    low = periodic_blur(rng.normal(0, 1, (N, N)), 40); low /= np.abs(low).max()
    mid = periodic_blur(rng.normal(0, 1, (N, N)), 8); mid /= np.abs(mid).max()
    streak = periodic_blur(rng.normal(0, 1, (N, N)), 1.5) * np.repeat(periodic_blur(rng.normal(0, 1, (N, N)), 30)[:1], N, 0)
    v = 0.70 + 0.07 * low + 0.03 * mid - 0.04 * np.clip(streak / (np.abs(streak).max() + 1e-9), 0, 1)
    img = np.stack([v * 1.01, v * 1.0, v * 0.95], -1) + rng.normal(0, 0.012, (N, N, 3))
    blur = 0.5
else:
    sys.exit(f"unknown kind: {KIND}")

im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
im.save(sys.argv[1], quality=88)
