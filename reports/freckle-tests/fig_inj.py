import json, numpy as np
from scipy import stats
from figstyle import *
from matplotlib.ticker import NullFormatter, NullLocator
FILES = ['injR0_new_blonde_hands', 'injR0_tess', 'injR0_mild_brooke']
rows = []
for f in FILES:
    J = json.load(open(f'../res/{f}.json')); full = max(r['width'] for r in J['rows'])
    for r in J['rows']:
        r = dict(r); r['wk'] = 'full' if r['width'] == full else str(r['width']); r['face'] = f; rows.append(r)
bins = np.array([0.25, 0.4, 0.6, 0.9, 1.4, 3.0]); mids = np.sqrt(bins[:-1] * bins[1:])
SER = [('full', 'Full size (631\u2013901 px)', S1), ('500', '500 px', S3), ('350', '350 px', S2)]
fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.7))
summary = {}
for wk, lab, col in SER:
    R = [r for r in rows if r['wk'] == wk]
    D = np.array([r['D'] for r in R]); fd = np.array([r['found'] for r in R])
    comp = [fd[(D >= a) & (D < b)].mean() * 100 for a, b in zip(bins[:-1], bins[1:])]
    axs[0].plot(mids, comp, color=col, marker='o', ms=7, mec=SURF, mew=2, label=lab)
    G = [r for r in R if r['found']]
    Dt = np.array([r['D'] for r in G]); ratio = np.array([r['pkY'] / r['c'] for r in G])
    med = [np.median(ratio[(Dt >= a) & (Dt < b)]) * 100 if ((Dt >= a) & (Dt < b)).sum() >= 8 else np.nan for a, b in zip(bins[:-1], bins[1:])]
    axs[1].plot(mids, med, color=col, marker='o', ms=7, mec=SURF, mew=2, label=lab)
    rho_m = np.mean([stats.spearmanr([r['d'] for r in G if r['face'] == f], [r['pkY'] for r in G if r['face'] == f]).statistic for f in FILES])
    rho_t = np.mean([stats.spearmanr([r['D'] for r in G if r['face'] == f], [r['c'] for r in G if r['face'] == f]).statistic for f in FILES])
    sz = np.median([r['d'] / r['D'] for r in G if r['D'] < 0.6])
    summary[wk] = dict(complete=float(fd.mean()), rho_meas=float(rho_m), rho_true=float(rho_t), size_ratio_small=float(sz),
                       dark_ratio_small=float(np.median(ratio[Dt < 0.6])), dark_ratio_big=float(np.median(ratio[Dt > 1.2])),
                       comp_small=float(fd[D < 0.5].mean()), median_meas_d=float(np.median([r['d'] for r in G])), median_true_d=float(np.median(D)))
xs = np.arange(3)
axs[2].bar(xs - 0.17, [summary[w]['rho_true'] for w, _, _ in SER], width=0.3, color='#c9c9c9', label='True (planted)')
axs[2].bar(xs + 0.17, [summary[w]['rho_meas'] for w, _, _ in SER], width=0.3, color=S1, label='Measured')
axs[2].axhline(0.41, color=TXT2, lw=1.5, ls=(0, (6, 4))); axs[2].text(0.5, 0.44, 'report +0.41', ha='center', color=TXT2, fontsize=8.5); axs[2].set_axisbelow(True)
axs[2].axhline(0, color='#bdbdbd', lw=1)
axs[2].set_xticks(xs); axs[2].set_xticklabels(['Full size', '500 px', '350 px']); axs[2].set_ylim(-0.4, 1.0)
axs[2].set_ylabel('Rank correlation, size with darkness'); axs[2].set_title('Correlation of size and darkness'); axs[2].legend(frameon=False, fontsize=9, loc='upper left')
for a in axs[:2]:
    a.set_xscale('log'); a.xaxis.set_minor_formatter(NullFormatter()); a.xaxis.set_minor_locator(NullLocator())
    a.set_xticks([0.3, 0.5, 1, 2]); a.set_xticklabels(['0.3', '0.5', '1', '2']); a.set_xlabel('True diameter of the planted spot (mm)')
axs[0].set_ylim(0, 60); axs[0].set_ylabel('Recovered (%)'); axs[0].set_title('Spots recovered')
axs[1].set_ylim(0, 120); axs[1].axhline(100, color='#bdbdbd', lw=1); axs[1].set_ylabel('Measured / true darkness (%)'); axs[1].set_title('Darkness of recovered spots')
axs[0].legend(frameon=False, fontsize=9, loc='upper left')
fig.tight_layout(); fig.savefig('../figs/injection.png', dpi=200)
json.dump(summary, open('../res/injection_summary.json', 'w'), indent=1)
for k, v in summary.items(): print(k, {a: round(b, 2) for a, b in v.items()})
