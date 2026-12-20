import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f: fm.fontManager.addfont(f)
SURF, TXT, TXT2, GRID = "#ffffff", "#191919", "#666666", "#e3e3e3"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
plt.rcParams.update({
    "font.family": "Inter", "font.size": 10.5, "axes.edgecolor": GRID, "axes.labelcolor": TXT2,
    "xtick.color": TXT2, "ytick.color": TXT2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF, "text.color": TXT,
    "xtick.major.size": 0, "ytick.major.size": 0, "lines.linewidth": 2, "lines.solid_capstyle": "round",
    "axes.titlesize": 11, "axes.titleweight": 600, "axes.titlecolor": TXT, "axes.titlelocation": "left",
})
def wilson(k, n, z=1.96):
    import math
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h
