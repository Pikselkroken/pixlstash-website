import sys, json, numpy as np, cv2
import freckles as F
F.MIN_PX = 0
path, tag = sys.argv[1], sys.argv[2]
rgb = F.load_rgb(path); pts, _ = F.detect_landmarks(rgb); g = F.face_geometry(pts)
r = F.measure(rgb, pts, g); ppm = g['px_per_mm']
D = r['freckles']; rng = np.random.default_rng(7)
dpx = np.array([d['d_img'] * ppm for d in D])
H = 12; Z = 6
def tile(d, num):
    y, x = d['y'], d['x']
    c = rgb[y - H:y + H + 1, x - H:x + H + 1]
    if c.shape[:2] != (2 * H + 1, 2 * H + 1): return None
    c = c.astype(np.float32); m = np.median(c.reshape(-1, 3), 0)
    c = np.clip(m + 3.0 * (c - m), 0, 255).astype(np.uint8)
    c = cv2.resize(c, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
    k = H * Z + Z // 2
    for a, b in (((k, 0), (k, 2 * Z)), ((k, c.shape[0] - 2 * Z), (k, c.shape[0])), ((0, k), (2 * Z, k)), ((c.shape[1] - 2 * Z, k), (c.shape[1], k))):
        cv2.line(c, a, b, (0, 160, 255), 2)
    cv2.putText(c, str(num), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2); cv2.putText(c, str(num), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    return cv2.copyMakeBorder(c, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255))
meta = {}
for name, sel in (('small', dpx < 2.5), ('mid', (dpx >= 2.5) & (dpx < 4)), ('big', dpx >= 4)):
    idx = rng.permutation(np.nonzero(sel)[0]); ts = []; used = []
    for i in idx:
        t = tile(D[i], len(ts) + 1)
        if t is not None: ts.append(t); used.append(int(i))
        if len(ts) == 30: break
    sheet = np.concatenate([np.concatenate(ts[j:j + 10], 1) for j in range(0, 30, 10)], 0)
    cv2.imwrite(f'../sheet_{tag}_{name}.jpg', cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
    meta[name] = [dict(i=i, d=D[i]['d'], dpx=float(dpx[i]), mel=D[i]['mel'], pkY=D[i]['peak_Y'], region=D[i]['region']) for i in used]
json.dump(dict(ppm=ppm, meta=meta), open(f'../res/sheet_{tag}.json', 'w'))
print('tile %.1f mm' % ((2 * H + 1) / ppm))
