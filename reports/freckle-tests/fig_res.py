import json, glob, numpy as np
from figstyle import *
from matplotlib.ticker import NullFormatter, NullLocator
FACES = ['new_blonde_hands', 'tess', 'mild_brooke', 'medium_erin', 'subtle_elle', 'fullon_bonanni']
fig, axs = plt.subplots(2, 2, figsize=(9, 6.2), sharex=True)
summ = {}
for j, (pre, title) in enumerate((('degrR0', 'Re-implementation of the report\u2019s method'), ('degrM', 'Modified detector'))):
    allw = {}
    for n in FACES:
        try: J = json.load(open(f'../res/{pre}_{n}.json'))
        except FileNotFoundError: continue
        runs = [r for r in J['runs'] if r['sampling'] in (None, '420')]
        w = np.array([r['width'] for r in runs]); dens = np.array([r['density'] for r in runs]); d50 = np.array([r['d50'] for r in runs])
        o = np.argsort(w); w, dens, d50 = w[o], dens[o], d50[o]
        rel = 100 * dens / dens[-1]
        axs[0, j].plot(w, rel, color='#b9b9b9', lw=1.3, marker='o', ms=3.5)
        axs[1, j].plot(w, d50, color='#b9b9b9', lw=1.3, marker='o', ms=3.5)
        summ.setdefault(pre, {})[n] = dict(w=w.tolist(), dens=dens.tolist(), d50=d50.tolist(),
            rho=[r['rho_size_dark'] for r in sorted(runs, key=lambda r: r['width'])])
        for wi, ri, di in zip(w, rel, d50):
            allw.setdefault(350 if wi == 350 else ('full' if wi == w[-1] else wi), []).append((wi, ri, di))
    # median across faces at 350 and at full
    m350 = np.median([x[1] for x in allw[350]]); mf = 100
    d350 = np.median([x[2] for x in allw[350]]); dfull = np.median([x[2] for x in allw['full']]); wfull = np.median([x[0] for x in allw['full']])
    axs[0, j].plot([350, wfull], [m350, mf], color=S1, lw=2.5, marker='o', ms=8, mec=SURF, mew=2, zorder=5)
    axs[1, j].plot([350, wfull], [d350, dfull], color=S1, lw=2.5, marker='o', ms=8, mec=SURF, mew=2, zorder=5)
    axs[0, j].annotate(f'median {m350:.0f}%', (350, m350), xytext=(6, -14), textcoords='offset points', color=TXT, fontsize=9.5)
    axs[1, j].annotate(f'median {d350:.2f} mm', (350, d350), xytext=(6, 6), textcoords='offset points', color=TXT, fontsize=9.5)
    axs[1, j].annotate(f'{dfull:.2f} mm', (wfull, dfull), xytext=(6, -14), textcoords='offset points', color=TXT, fontsize=9.5)
    axs[1, j].axhline(0.61, color=TXT2, lw=1.5, ls=(0, (6, 4)), zorder=1)
    axs[1, j].text(905, 0.64, 'report: 0.61 mm', color=TXT2, fontsize=9, va='bottom', ha='right')
    axs[0, j].set_title(title)
    summ[pre]['median_350_rel'] = m350; summ[pre]['median_d50_350'] = d350; summ[pre]['median_d50_full'] = dfull
for a in axs.flat:
    a.set_xscale('log'); a.xaxis.set_minor_formatter(NullFormatter()); a.xaxis.set_minor_locator(NullLocator())
    a.set_xticks([350, 500, 700, 900]); a.set_xticklabels(['350', '500', '700', '900'])
axs[0, 0].set_ylabel('Freckles counted per cm²\n(% of the count at full size)'); axs[1, 0].set_ylabel('Median diameter (mm)')
for a in axs[0]: a.set_ylim(0, 110)
for a in axs[1]: a.set_ylim(0, 2.2)
for a in axs[1]: a.set_xlabel('Face width in the image (pixels)')
fig.tight_layout(); fig.savefig('../figs/resolution.png', dpi=200)
json.dump(summ, open('../res/resolution_summary.json', 'w'), indent=1)
for pre in summ:
    print(pre, {k: (round(v, 2) if isinstance(v, float) else '') for k, v in summ[pre].items() if not isinstance(v, dict)})
    for n, v in summ[pre].items():
        if isinstance(v, dict): print('  ', n, v['w'], [round(x, 2) for x in v['dens']], [round(x, 2) for x in v['d50']], [round(x, 2) for x in v['rho']])
