# Exact cross-sections (mm) for the Matrix product renders, built from claude/MATRIX_PROFILE.md
# and from the site's own Exceed Rubber diagram. Produces smooth signed-distance grids for the renderer.
import numpy as np, math, re, json, os
from scipy.spatial import cKDTree
from matplotlib.path import Path as MPath

K = 4.65 / 200.9          # locator path units -> mm (2-3pt locator, 4.65 mm wide)
CX, CY = 140.45, 167.0    # path point that sits at x=0 on the plateau top (y=0)

# ---------------------------------------------------------------- tiny SVG path sampler
def _arc(p0, rx, ry, phi, large, sweep, p1, step):
    x0, y0 = p0; x1, y1 = p1
    if rx == 0 or ry == 0: return [p1]
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x0 - x1) / 2, (y0 - y1) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = x1p * x1p / (rx * rx) + y1p * y1p / (ry * ry)
    if lam > 1: s = math.sqrt(lam); rx *= s; ry *= s
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) * (1 if large != sweep else -1)
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = cp * cxp - sp * cyp + (x0 + x1) / 2, sp * cxp + cp * cyp + (y0 + y1) / 2
    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy); return a
    th1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dth > 0: dth -= 2 * math.pi
    if sweep and dth < 0: dth += 2 * math.pi
    n = max(4, int(abs(dth) * max(rx, ry) / step))
    out = []
    for i in range(1, n + 1):
        t = th1 + dth * i / n
        out.append((cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp, cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp))
    return out

def sample_path(d, step=0.4):
    tok = re.findall(r'[MLQCAZ]|-?\d*\.?\d+(?:e-?\d+)?', d)
    i = 0; pts = []; cur = None; start = None
    def num():
        nonlocal i; v = float(tok[i]); i += 1; return v
    cmd = None
    while i < len(tok):
        if tok[i] in 'MLQCAZ': cmd = tok[i]; i += 1
        if cmd == 'M': cur = (num(), num()); start = cur; pts.append(cur); cmd = 'L'
        elif cmd == 'L':
            p = (num(), num()); n = max(1, int(math.hypot(p[0] - cur[0], p[1] - cur[1]) / step))
            for k in range(1, n + 1): pts.append((cur[0] + (p[0] - cur[0]) * k / n, cur[1] + (p[1] - cur[1]) * k / n))
            cur = p
        elif cmd == 'Q':
            c = (num(), num()); p = (num(), num())
            L = math.hypot(c[0] - cur[0], c[1] - cur[1]) + math.hypot(p[0] - c[0], p[1] - c[1]); n = max(4, int(L / step))
            for k in range(1, n + 1):
                t = k / n; pts.append(((1 - t) ** 2 * cur[0] + 2 * (1 - t) * t * c[0] + t * t * p[0], (1 - t) ** 2 * cur[1] + 2 * (1 - t) * t * c[1] + t * t * p[1]))
            cur = p
        elif cmd == 'C':
            c1 = (num(), num()); c2 = (num(), num()); p = (num(), num())
            L = math.hypot(c1[0] - cur[0], c1[1] - cur[1]) + math.hypot(c2[0] - c1[0], c2[1] - c1[1]) + math.hypot(p[0] - c2[0], p[1] - c2[1]); n = max(4, int(L / step))
            for k in range(1, n + 1):
                t = k / n; a = (1 - t) ** 3; b = 3 * (1 - t) ** 2 * t; c_ = 3 * (1 - t) * t * t; e = t ** 3
                pts.append((a * cur[0] + b * c1[0] + c_ * c2[0] + e * p[0], a * cur[1] + b * c1[1] + c_ * c2[1] + e * p[1]))
            cur = p
        elif cmd == 'A':
            rx, ry, rot, la, sw = num(), num(), num(), int(num()), int(num()); p = (num(), num())
            pts += _arc(cur, rx, ry, math.radians(rot), la, sw, p, step); cur = p
        elif cmd == 'Z':
            n = max(1, int(math.hypot(start[0] - cur[0], start[1] - cur[1]) / step))
            for k in range(1, n): pts.append((cur[0] + (start[0] - cur[0]) * k / n, cur[1] + (start[1] - cur[1]) * k / n))
            cur = start
    return np.array(pts, np.float64)

def resample_closed(P, step):
    Q = np.vstack([P, P[:1]]); seg = np.hypot(*np.diff(Q, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)])
    n = int(round(s[-1] / step)); t = np.arange(n) * s[-1] / n
    return np.stack([np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], 1)

def smooth_closed(P, sigma_pts):
    n = len(P); r = int(4 * sigma_pts) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma_pts) ** 2); k /= k.sum()
    out = np.zeros_like(P)
    for j in range(2):
        ext = np.concatenate([P[-r:, j], P[:, j], P[:r, j]]); out[:, j] = np.convolve(ext, k, mode='valid')
    return out

# ---------------------------------------------------------------- the locator (doc section 3 + reference path)
def locator_poly(hh, box_w, sigma=5.0, step=0.4):
    """Rounded locator outline in mm; x=0 box centre, y=0 plateau top, y up. Box goes down to the Mylar (y=-hh)."""
    bb = CY + hh / K
    bl, br = CX - (box_w / 2) / K, CX + (box_w / 2) / K
    d = (f"M107.7 40 L136.4 40 Q131.6 66.6 135.6 97 A15.6 15.6 0 1 0 145.4 97 Q153.4 66.6 148.7 40 "
         f"L173.3 40 L199.9 120 L238 120 Q240.9 120 240.9 123 L240.9 150.7 L228.6 150.7 L228.6 163 "
         f"Q228.6 167 224.6 167 L220.3 167 Q216.3 167 216.3 163 L216.3 150.7 L{br:.3f} 150.7 L{br:.3f} {bb:.3f} "
         f"L150.7 {bb:.3f} A8.2 8.2 0 0 0 134.3 {bb:.3f} L{bl:.3f} {bb:.3f} L{bl:.3f} 150.7 L64.6 150.7 "
         f"L64.6 163 Q64.6 167 60.6 167 L56.3 167 Q52.3 167 52.3 163 L52.3 150.7 L40 150.7 L40 123 "
         f"Q40 120 43 120 L83 120 Z")
    P = resample_closed(sample_path(d, step), step)
    P = smooth_closed(P, sigma / step)
    return np.stack([(P[:, 0] - CX) * K, (CY - P[:, 1]) * K], 1)

# ---------------------------------------------------------------- Exceed Rubber (the site's own cross-section diagram)
EXCEED_5 = ("M 44.8,18 L 67.5,18 C 69.3,18.5 76,19.8 78.5,21.1 C 81,22.4 81.3,24.1 82.6,25.8 C 83.9,27.5 85.3,29.5 86,31.5 "
            "C 86.8,33.5 86.9,35.7 87.2,37.9 C 87.5,40.1 87.6,42.5 87.9,44.9 C 88.1,47.3 88.4,49.8 88.6,52.4 C 88.8,55 88.8,57.7 89,60.4 "
            "C 89.2,63.1 89.4,65.9 89.7,68.7 C 90,71.6 90.4,74.5 90.6,77.5 C 90.9,80.5 91.1,83.5 91.3,86.6 C 91.5,89.7 91.9,94.4 92,96 "
            "L 40,96 C 40.3,94.4 40.8,89.7 42.1,86.6 C 43.4,83.5 46.2,80.5 47.8,77.5 C 49.4,74.5 50.8,71.6 51.7,68.7 "
            "C 52.5,65.9 52.6,63.1 52.8,60.4 C 53,57.7 53,55 52.8,52.4 C 52.6,49.8 52.4,47.3 51.7,44.9 C 51,42.5 49.8,40.1 48.7,37.9 "
            "C 47.6,35.7 46.4,33.5 45,31.5 C 43.7,29.5 41.5,27.5 40.7,25.8 C 39.9,24.1 39.5,22.4 40.2,21.1 C 40.9,19.8 44,18.5 44.8,18 Z")
def exceed_poly(height=7.0, width=5.0, sigma=0.9, step=0.15):
    """Exceed 5.00 mm profile from the site's diagram, scaled to the stated height x width. x=0 centre, y=0 underside, y up."""
    P = resample_closed(sample_path(EXCEED_5.replace(',', ' '), step), step)
    P = smooth_closed(P, sigma / step)
    x0, x1, y0, y1 = P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max()
    return np.stack([((P[:, 0] - x0) / (x1 - x0) - 0.5) * width, (y1 - P[:, 1]) / (y1 - y0) * height], 1)

# ---------------------------------------------------------------- exact signed distance grid of a polygon
def sdf_grid(poly, x0, x1, y0, y1, ppmm):
    W = int(round((x1 - x0) * ppmm)); H = int(round((y1 - y0) * ppmm))
    xs = x0 + (np.arange(W) + 0.5) / ppmm; ys = y0 + (np.arange(H) + 0.5) / ppmm      # row 0 = y0 (bottom)
    X, Y = np.meshgrid(xs, ys); G = np.stack([X.ravel(), Y.ravel()], 1)
    A = poly; B = np.roll(poly, -1, axis=0); n = len(A)
    tree = cKDTree(A); _, idx = tree.query(G, k=1)
    best = np.full(len(G), 1e9)
    for off in (-2, -1, 0, 1):                       # the true nearest segment is one of those touching the nearest vertex (dense outline)
        j = (idx + off) % n; a = A[j]; b = B[j]; ab = b - a; ap = G - a
        t = np.clip((ap * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-18), 0, 1)
        dd = np.hypot(*(ap - ab * t[:, None]).T); best = np.minimum(best, dd)
    inside = MPath(np.vstack([poly, poly[:1]])).contains_points(G)
    sd = np.where(inside, -best, best).astype(np.float32).reshape(H, W)
    return sd

if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(18, 6))
    for hh, bw, a in ((0.40, 1.9, ax[0]), (0.80, 1.9, ax[1])):
        P = locator_poly(hh, bw); print('locator', hh, len(P), P.min(0).round(3), P.max(0).round(3))
        a.fill(P[:, 0], P[:, 1], color='#6a6a6c'); c = bw / 2; pl = c + 1.75
        a.fill([-5, -5, -pl, -c, -c], [-hh, -hh + 0.05, 0, 0, -hh], color='#1414ee'); a.fill([c, c, pl, 5, 5], [-hh, 0, 0, -hh + 0.05, -hh], color='#1414ee')
        a.fill([-6.5, 5, 5, -6.5], [-hh - 0.255, -hh - 0.255, -hh - 0.175, -hh - 0.175], color='#f5c518'); a.set_aspect('equal'); a.set_title(f'hh={hh} box={bw}')
    E = exceed_poly(); print('exceed', len(E), E.min(0).round(3), E.max(0).round(3)); ax[2].fill(E[:, 0], E[:, 1], color='#ddd', ec='k'); ax[2].set_aspect('equal')
    plt.savefig('geom_check.png', dpi=70)
    sd = sdf_grid(locator_poly(0.4, 1.9), -2.7, 2.7, -1.1, 3.2, 100); print('sdf', sd.shape, sd.min(), sd.max())
