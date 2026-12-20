"""Do detected freckles bunch more than random points from the same density?
Pairs closer than r mm, observed vs simulated, for two baselines:
  region: same count per face region, uniform within each region (like a density map by face part)
  kde10:  drawn from the face's own freckle density smoothed at 10 mm (any bunching wider than ~10 mm is kept)
Spots >= MINPX px across only (mostly freckles by the visual audit)."""
import os, sys, json, numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import freckles as F
MINPX = float(os.environ.get("MINPX", 4.0)); NSIM = 200
R = [1.5, 2, 3, 4, 6, 8]
rng = np.random.default_rng(1)
def pairs(xy, r):
    t = cKDTree(xy); return np.array([len(t.query_pairs(x)) for x in r], float)
out = {}
for name in sys.argv[1:]:
    rgb = F.load_rgb(f'../up/{name}.jpg'); pts, _ = F.detect_landmarks(rgb); geo = F.face_geometry(pts)
    res = F.measure(rgb, pts, geo, keep_maps=True); ppm = geo['px_per_mm']
    skin, reg = res['maps']['skin'], res['maps']['reg']
    sp = [s for s in res['spots' if 'spots' in res else 'blobs'] if s['d_img'] * ppm >= MINPX] if False else None
    key = [k for k, v in res.items() if isinstance(v, list) and v and isinstance(v[0], dict) and 'x' in v[0]][0]
    sp = [s for s in res[key] if s['d_img'] * ppm >= MINPX]
    xy = np.array([[s['x'], s['y']] for s in sp], float); N = len(xy)
    rpx = np.array(R) * ppm
    obs = pairs(xy, rpx)
    # region baseline
    regs = reg[xy[:, 1].astype(int), xy[:, 0].astype(int)]
    pix = {r: np.flatnonzero((reg == r) & skin) for r in np.unique(regs)}
    sims_reg = []
    for _ in range(NSIM):
        P = []
        for r in np.unique(regs):
            k = int((regs == r).sum()); idx = rng.choice(pix[r], k)
            P.append(np.stack([idx % skin.shape[1], idx // skin.shape[1]], 1))
        P = np.concatenate(P) + rng.random((N, 2)) - 0.5
        sims_reg.append(pairs(P, rpx))
    img = np.zeros(skin.shape, float); np.add.at(img, (xy[:, 1].astype(int), xy[:, 0].astype(int)), 1)
    sims_k = {}
    for bw in (10, 25):
        dens = ndi.gaussian_filter(img, bw * ppm) * skin; w = dens.ravel() / dens.sum(); S = []
        for _ in range(NSIM):
            idx = rng.choice(w.size, N, p=w)
            P = np.stack([idx % skin.shape[1], idx // skin.shape[1]], 1) + rng.random((N, 2)) - 0.5
            S.append(pairs(P, rpx))
        sims_k[bw] = np.array(S)
    o = dict(N=N, ppm=ppm, r_mm=R, obs=obs.tolist())
    for nm, S in (("region", np.array(sims_reg)), ("kde10", sims_k[10]), ("kde25", sims_k[25])):
        o[nm] = dict(mean=S.mean(0).tolist(), lo=np.percentile(S, 2.5, 0).tolist(), hi=np.percentile(S, 97.5, 0).tolist())
    out[name] = o
    print(name, 'N', N, f'{ppm:.1f} px/mm')
    for i, r in enumerate(R):
        print(f"  r {r:>3} mm obs {obs[i]:5.0f} | " + " | ".join(f"{nm} {obs[i]/o[nm]['mean'][i]:.2f} [{o[nm]['lo'][i]/o[nm]['mean'][i]:.2f}-{o[nm]['hi'][i]/o[nm]['mean'][i]:.2f}]" for nm in ("region","kde10","kde25")))
json.dump(out, open(f"../res/bunch_{os.environ.get('FRECKLE_REF','close')}_{int(MINPX)}.json", 'w'), indent=1)
