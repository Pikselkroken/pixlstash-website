"""Detections without the pixel-size cut, for the pore/freckle clustering."""
import sys, numpy as np
import freckles as F
F.MIN_PX = 0
path, out = sys.argv[1], sys.argv[2]
rgb = F.load_rgb(path); pts, _ = F.detect_landmarks(rgb); geo = F.face_geometry(pts)
res = dict(px_per_mm=geo['px_per_mm'], face_w_px=geo['face_w_px'], runs=[])
for W in (0, 350):
    s = 1.0 if W == 0 else W / geo['face_w_px']
    img = rgb if s == 1.0 else F.degrade(rgb, s)
    p2, g2 = F.scaled(pts, geo, s)
    r = F.measure(img, p2, g2)
    res['runs'].append(dict(width=W or round(geo['face_w_px']), ppm=g2['px_per_mm'], areas=r['areas'],
        skin_cm2=r['skin_cm2'], thr=r['thr'],
        dets=[{k: f[k] for k in ('d', 'd_img', 'peak_med', 'peak_Y', 'mean_med', 'mel', 'region', 'da', 'db', 'dL', 'lossR', 'lossG', 'lossB', 'elong')} for f in r['freckles']]))
    print(path, W, len(r['freckles']), flush=True)
F.jdump(res, out)
