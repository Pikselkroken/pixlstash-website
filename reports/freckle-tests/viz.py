import sys, cv2, numpy as np
sys.path.insert(0, '.')
import freckles as F
def overlay(path, out, crop=True):
    rgb = F.load_rgb(path); pts, _ = F.detect_landmarks(rgb); g = F.face_geometry(pts)
    r = F.measure(rgb, pts, g, keep_maps=True)
    m = r['maps']; reg = m['reg']
    pal = np.array(np.random.RandomState(3).randint(60, 255, (len(F.REGIONS), 3)), np.uint8)
    vis = rgb.copy()
    tint = pal[np.clip(reg, 0, None)]
    sel = reg >= 0
    vis2 = vis.copy(); vis2[sel] = (0.75 * vis[sel] + 0.25 * tint[sel]).astype(np.uint8)
    for fr in r['freckles']:
        rad = max(2, int(fr['d_img'] / 2 * g['px_per_mm']) + 2)
        cv2.circle(vis2, (fr['x'], fr['y']), rad, (0, 255, 0), 1)
    if crop:
        ys, xs = np.nonzero(sel); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        vis2 = vis2[y0:y1, x0:x1]; vis = vis[y0:y1, x0:x1]
    both = np.concatenate([vis, vis2], 1)
    cv2.imwrite(out, cv2.cvtColor(both, cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    overlay(sys.argv[1], sys.argv[2])
