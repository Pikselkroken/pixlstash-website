import json, sys, numpy as np
from sklearn.mixture import GaussianMixture
SUN = {'inner_cheek', 'under_eye', 'nose_bridge', 'forehead', 'outer_cheek'}
LOW = {'chin', 'jaw'}
def load(n, run=0):
    J = json.load(open(f'../res/cl_{n}.json')); R = J['runs'][run]
    D = R['dets']; ppm = R['ppm']
    a = lambda k: np.array([d[k] for d in D], float)
    reg = np.array([d['region'] for d in D])
    dpx = a('d_img') * ppm
    return dict(dpx=dpx, d=a('d'), pY=a('peak_Y'), pL=a('peak_med'), mel=a('mel'), ev=a('mean_med') / np.maximum(a('peak_med'), 1e-6),
                db=a('db'), da=a('da'), dL=a('dL'), reg=reg, areas=R['areas'], ppm=ppm, width=R['width'])
for n in sys.argv[1:]:
    for run in (0, 1):
        try: X = load(n, run)
        except (IndexError, FileNotFoundError): continue
        dpx = X['dpx']; small = dpx < 2.5; big = dpx >= 4
        def frac_low(m):
            a_low = sum(X['areas'].get(r, 0) for r in LOW); a_sun = sum(X['areas'].get(r, 0) for r in SUN)
            return (np.isin(X['reg'][m], list(LOW)).sum() / a_low) / max(np.isin(X['reg'][m], list(SUN)).sum() / a_sun, 1e-9)
        print(f"{n} width {X['width']} ppm {X['ppm']:.2f} n {len(dpx)}  <2.5px {small.mean():.2f}  (= <{2.5/X['ppm']:.2f} mm)")
        for lab, m in (('small', small), ('mid', (~small) & (~big)), ('big', big)):
            if m.sum() < 5: continue
            print(f"   {lab:5s} n {m.sum():4d} d50 {np.median(X['d'][m]):.2f}mm pkY50 {np.median(X['pY'][m]):.3f} pkL50 {np.median(X['pL'][m]):.3f} mel50 {np.median(X['mel'][m]):.2f} "
                  f"db/dL {np.median(-X['db'][m]/np.minimum(X['dL'][m],-1e-3)):.2f} even {np.median(X['ev'][m]):.2f} chin+jaw/sun density {frac_low(m):.2f}")
        F_ = np.column_stack([np.log(dpx), np.log(np.maximum(X['pY'], 1e-3)), np.clip(X['mel'], -2, 3)])
        F_ = (F_ - F_.mean(0)) / F_.std(0)
        bic = [GaussianMixture(k, n_init=5, random_state=0).fit(F_).bic(F_) for k in (1, 2, 3)]
        g = GaussianMixture(2, n_init=5, random_state=0).fit(F_); lab = g.predict(F_)
        print('   BIC k=1..3', [round(b) for b in bic])
        for k in range(2):
            m = lab == k
            print(f"   GMM comp{k} w {m.mean():.2f} dpx50 {np.median(dpx[m]):.1f} d50 {np.median(X['d'][m]):.2f} pkY50 {np.median(X['pY'][m]):.3f} mel50 {np.median(X['mel'][m]):.2f} low/sun {frac_low(m):.2f}")
