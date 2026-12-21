"""Injection-recovery: plant synthetic freckles of known size and darkness,
then detect at full resolution and after downsampling + JPEG."""
import sys, json, math, numpy as np, cv2
from scipy import stats
import os
import freckles as F
F.MIN_PX = float(os.environ.get("MIN_PX", F.MIN_PX))

CH = np.array([0.55, 0.85, 1.0])  # relative loss per channel R,G,B (melanin-like)
CH = CH / (CH @ np.array([0.2126, 0.7152, 0.0722]))  # luminance loss = c

def plant(rgb, pts, geo, rng, n=400, avoid=(), spacing_mm=2.5):
    h, w = rgb.shape[:2]
    ppm = geo['px_per_mm']
    skin, reg, _ = F.masks_and_regions((h, w), pts, geo, F.skcolor.rgb2lab(rgb / 255.0))
    fac, _ = F.area_factor((h, w), pts)
    # keep away from mask edges by 1.5 mm
    core = cv2.erode(skin.astype(np.uint8), F._disc(1.5 * ppm)).astype(bool)
    ys, xs = np.nonzero(core)
    lin = F.srgb_to_linear(rgb.astype(np.float32) / 255.0)
    placed = []
    av = np.array(avoid) if len(avoid) else np.zeros((0, 2))
    tries = 0
    while len(placed) < n and tries < n * 50:
        tries += 1
        i = rng.integers(len(ys)); y, x = ys[i], xs[i]
        if len(av) and np.min(np.hypot(av[:, 0] - x, av[:, 1] - y)) < 1.5 * ppm: continue
        if placed and min(math.hypot(p['x'] - x, p['y'] - y) for p in placed) < spacing_mm * ppm: continue
        D = float(np.exp(rng.normal(math.log(0.6), 0.7)))
        if not 0.25 <= D <= 3.0: continue
        c = float(rng.uniform(0.05, 0.40))  # peak loss of luminance Y
        r_img = D / 2 / math.sqrt(fac[y, x]) * ppm
        R = int(math.ceil(r_img + 2))
        yy, xx = np.mgrid[y - R:y + R + 1, x - R:x + R + 1]
        # anti-aliased disc, 4x4 supersampled, soft 15% edge
        sub = (np.arange(4) + 0.5) / 4 - 0.5
        cov = np.zeros(yy.shape, np.float32)
        for dy in sub:
            for dx in sub:
                rr = np.hypot(yy + dy - y, xx + dx - x)
                edge = max(0.15 * r_img, 0.3)
                cov += np.clip((r_img - rr) / edge + 0.5, 0, 1)
        cov /= 16
        lin[y - R:y + R + 1, x - R:x + R + 1] *= (1 - c * cov[..., None] * CH)
        placed.append(dict(x=int(x), y=int(y), D=D, c=c, region=F.REGIONS[int(reg[y, x])] if reg[y, x] >= 0 else None))
    out = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
    return np.clip(np.round(out * 255), 0, 255).astype(np.uint8), placed

def match(placed, dets, scale, ppm):
    if not dets: return [None] * len(placed)
    P = np.array([[d['x'], d['y']] for d in dets], float)
    res = []
    for p in placed:
        x, y = p['x'] * scale, p['y'] * scale
        dist = np.hypot(P[:, 0] - x, P[:, 1] - y)
        j = int(np.argmin(dist))
        lim = max(0.6, p['D'] / 2 + 0.3) * ppm
        res.append(dets[j] if dist[j] <= lim else None)
    return res

if __name__ == '__main__':
    path, out = sys.argv[1], sys.argv[2]
    widths = [int(a) for a in sys.argv[3].split(',')] if len(sys.argv) > 3 else [0, 500, 350]
    seeds = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    rgb = F.load_rgb(path); pts, _ = F.detect_landmarks(rgb); geo = F.face_geometry(pts)
    base = F.measure(rgb, pts, geo)
    avoid = [(d['x'], d['y']) for d in base['freckles']]
    rows = []
    for seed in range(seeds):
        rng = np.random.default_rng(seed)
        inj, placed = plant(rgb, pts, geo, rng, avoid=avoid)
        for W in widths:
            s = 1.0 if W == 0 else W / geo['face_w_px']
            if s > 1: continue
            img = inj if s == 1.0 else F.degrade(inj, s)
            p2, g2 = F.scaled(pts, geo, s)
            r = F.measure(img, p2, g2)
            m = match(placed, r['freckles'], s, g2['px_per_mm'])
            for p, d in zip(placed, m):
                rows.append(dict(seed=seed, width=W if W else round(geo['face_w_px']), **p,
                                 found=d is not None,
                                 d=d['d'] if d else None, pk=d['peak_med'] if d else None,
                                 pkY=d['peak_Y'] if d else None, mel=d['mel'] if d else None))
            print(path, seed, W, 'found', sum(1 for d in m if d), '/', len(placed), flush=True)
    F.jdump(dict(geo={k: (v.tolist() if hasattr(v, 'tolist') else v) for k, v in geo.items()}, rows=rows), out)
