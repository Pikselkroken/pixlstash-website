"""Real faces: the same face measured at falling resolution, plus a threshold sweep."""
import sys, numpy as np
import os
import freckles as F
F.MIN_PX = float(os.environ.get("MIN_PX", F.MIN_PX))
path, out = sys.argv[1], sys.argv[2]
rgb = F.load_rgb(path); pts, _ = F.detect_landmarks(rgb); geo = F.face_geometry(pts)
res = dict(geo=dict(px_per_mm=geo['px_per_mm'], face_w_px=geo['face_w_px'], yaw=geo['yaw']), runs=[])
for W, samp in [(0, None), (700, '420'), (500, '420'), (350, '420'), (350, '444')]:
    s = 1.0 if W == 0 else W / geo['face_w_px']
    if s > 1: continue
    img = rgb if s == 1.0 else F.degrade(rgb, s, sampling=samp)
    p2, g2 = F.scaled(pts, geo, s)
    r = F.measure(img, p2, g2)
    sm = F.summarise(r)
    sm.update(width=W or round(geo['face_w_px']), sampling=samp, ppm=g2['px_per_mm'])
    sm['dets'] = [{k: f[k] for k in ('d', 'peak_med', 'peak_Y', 'mel', 'region', 'da', 'db', 'dL')} for f in r['freckles']]
    res['runs'].append(sm); print(path, W, samp, sm['n'], round(sm['density'], 2), round(sm.get('d50', 0), 2), flush=True)
for t in (0.03, 0.06, 0.08):
    r = F.measure(rgb, pts, geo, abs_t=t); sm = F.summarise(r)
    res.setdefault('sweep', []).append(dict(abs_t=t, thr=sm['thr'], n=sm['n'], density=sm['density'], d50=sm.get('d50'), gt1=sm.get('gt1')))
    print(path, 'thr', t, sm['n'], flush=True)
F.jdump(res, out)
