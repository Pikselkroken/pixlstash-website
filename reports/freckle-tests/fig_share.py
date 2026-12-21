import json, numpy as np
from figstyle import *
rows = json.load(open('../res/audit_rows.json'))
fig, axs = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
names = {'bh': ('Face A, 7.2 px/mm', S1), 'br': ('Mild (Brooke Camarda), 4.1 px/mm', S2)}
for tag, (lab, col) in names.items():
    for ax, key in ((axs[0], 6), (axs[1], 5)):
        xs, ps, lo, hi = [], [], [], []
        for c in ('small', 'mid', 'big'):
            r = [x for x in rows if x[0] == tag and x[1] == c]
            k = sum(1 for x in r if x[2] == 'F'); p, a, b = wilson(k, len(r))
            xs.append(np.median([x[key] for x in r])); ps.append(100 * p); lo.append(100 * a); hi.append(100 * b)
        ax.errorbar(xs, ps, yerr=[np.array(ps) - lo, np.array(hi) - ps], color=col, marker='o', ms=7, mec=SURF, mew=2, capsize=0, elinewidth=1.2, label=lab)
axs[0].set_xscale('log'); axs[1].set_xscale('log')
from matplotlib.ticker import NullFormatter, NullLocator
for a in axs: a.xaxis.set_minor_formatter(NullFormatter()); a.xaxis.set_minor_locator(NullLocator())
axs[0].set_xticks([2, 3, 4, 6, 8]); axs[0].set_xticklabels(['2', '3', '4', '6', '8'])
axs[1].set_xticks([0.3, 0.5, 1, 2]); axs[1].set_xticklabels(['0.3', '0.5', '1', '2'])
axs[0].set_xlabel('Median spot diameter in the size class (pixels)'); axs[1].set_xlabel('Median spot diameter in the size class (mm)')
axs[0].set_ylabel('Judged to be a freckle (%)'); axs[0].set_ylim(0, 100)
axs[0].set_title('Against size in pixels'); axs[1].set_title('Against size on the skin')
axs[1].legend(frameon=False, loc='upper left', fontsize=9.5)
fig.tight_layout(); fig.savefig('../figs/audit_share.png', dpi=200)
