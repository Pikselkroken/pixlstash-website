"""Figure: a freckle outline built from harmonics, following the formula PixlStash uses
(radius x (1 + sum_k a_k cos(k theta + phi_k)), k = 1..12, a_k ~ (0.3 + 0.7 u) / k scaled to a total)."""
import numpy as np
from scipy import ndimage as ndi
from figstyle import plt, TXT, TXT2, GRID, S1
K = np.arange(1, 13)
rng = np.random.default_rng(7)
u = rng.random(2 * len(K))
w = (0.3 + 0.7 * u[:len(K)]) / K
ph = 2 * np.pi * u[len(K):]
th = np.linspace(0, 2 * np.pi, 721)
def radius(total, ks):
    a = total * w / w.sum()
    m = np.isin(K, ks)
    return 1 + (a[m, None] * np.cos(K[m, None] * th + ph[m, None])).sum(0)
panels = [("Circle", 0.32, []), ("k = 1", 0.32, [1]), ("k = 1, 2", 0.32, [1, 2]),
          ("k = 1 to 12: 0.12", 0.12, K), ("k = 1 to 12: 0.32", 0.32, K)]
fig, axs = plt.subplots(1, 5, figsize=(9.0, 2.0))
for ax, (title, tot, ks) in zip(axs, panels):
    r = radius(tot, ks)
    ax.plot(np.cos(th), np.sin(th), color="#a0a0a0", lw=1.5, ls=(0, (3, 3)))
    ax.plot(r * np.sin(th), r * np.cos(th), color=S1, lw=3)
    ax.set_title(title, fontsize=16, loc="center", color=TXT, fontweight=500)
for ax in axs:
    ax.set_xlim(-1.4, 1.4); ax.set_ylim(-1.4, 1.4); ax.set_aspect("equal"); ax.axis("off")
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.82, wspace=0.08)
fig.savefig("../figs/harmonics.png", dpi=200)
print("ok")
