import json, sys, numpy as np
from scipy import stats
NOSE = {'nose_bridge', 'nose_side', 'nose_tip', 'nose_wing'}
CHEEK = {'inner_cheek', 'under_eye', 'outer_cheek'}
for f in sys.argv[1:]:
    J = json.load(open(f)); R = J['rows']
    ws = sorted({r['width'] for r in R}, reverse=True)
    print('==', f.split('/')[-1], 'ppm %.2f' % J['geo']['px_per_mm'])
    for w in ws:
        rr = [r for r in R if r['width'] == w]
        D = np.array([r['D'] for r in rr]); c = np.array([r['c'] for r in rr]); fd = np.array([r['found'] for r in rr])
        s = w / J['geo']['face_w_px']; ppm = J['geo']['px_per_mm'] * s
        line = f" width {w} ppm {ppm:.2f} complete {fd.mean():.2f} |"
        for lo, hi in ((0.25, 0.5), (0.5, 0.8), (0.8, 1.2), (1.2, 3)):
            m = (D >= lo) & (D < hi); line += f" D{lo}-{hi}:{fd[m].mean():.2f}"
        line += ' |'
        for lo, hi in ((0.05, 0.15), (0.15, 0.25), (0.25, 0.4)):
            m = (c >= lo) & (c < hi) & (D >= 0.8); line += f" c{lo}-{hi}(D>=.8):{fd[m].mean():.2f}"
        print(line)
        g = [r for r in rr if r['found']]
        Dm = np.array([r['d'] for r in g]); Dt = np.array([r['D'] for r in g]); pk = np.array([r['pkY'] for r in g]); ct = np.array([r['c'] for r in g])
        print(f"   recovered n {len(g)}: median d meas/true {np.median(Dm / Dt):.2f}; for D<0.6 {np.median((Dm / Dt)[Dt < 0.6]) if (Dt < 0.6).any() else float('nan'):.2f}; "
              f"pk/c {np.median(pk / ct):.2f} (D<0.6 {np.median((pk / ct)[Dt < 0.6]) if (Dt < 0.6).any() else float('nan'):.2f}, D>1.2 {np.median((pk / ct)[Dt > 1.2]) if (Dt > 1.2).any() else float('nan'):.2f})")
        print(f"   spearman(true D, true c) {stats.spearmanr(Dt, ct).statistic:+.2f}  spearman(meas d, meas dark) {stats.spearmanr(Dm, pk).statistic:+.2f}  median meas d {np.median(Dm):.2f} vs true injected median {np.median(D):.2f}")
        reg = np.array([r['region'] for r in rr])
        cn = fd[np.isin(reg, list(NOSE))].mean(); cc = fd[np.isin(reg, list(CHEEK))].mean()
        print(f"   completeness nose {cn:.2f} (n {np.isin(reg, list(NOSE)).sum()}) cheeks {cc:.2f} ratio {cn / cc:.2f}")
