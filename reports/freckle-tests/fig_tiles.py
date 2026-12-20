import json, numpy as np, cv2
from figstyle import *
L = json.load(open('../res/sheet_br_labels.json')); M = json.load(open('../res/sheet_br.json'))
T = 154; N = 10
fig, axs = plt.subplots(3, 1, figsize=(9, 3.9))
titles = {'small': 'Under 0.6 mm (under 2.5 px)', 'mid': '0.6 to 1.0 mm (2.5 to 4 px)', 'big': 'Over 1.0 mm (over 4 px)'}
for ax, c in zip(axs, ('small', 'mid', 'big')):
    sh = cv2.cvtColor(cv2.imread(f'../sheet_br_{c}.jpg'), cv2.COLOR_BGR2RGB)
    row = sh[:T, :N * T].copy()
    strip = np.full((10, N * T, 3), 255, np.uint8)
    for i in range(N):
        lab = L[c].get(str(i + 1), 'T')
        col = (244, 114, 48) if lab == 'F' else (210, 210, 210)
        strip[3:9, i * T + 6:(i + 1) * T - 6] = col
    img = np.concatenate([row, strip], 0)
    ax.imshow(img); ax.set_axis_off()
    k = sum(1 for i in range(30) if L[c].get(str(i + 1), 'T') == 'F')
    ax.set_title(f"{titles[c]}: {k} of 30 judged to be freckles", fontsize=10, loc='left', pad=4)
fig.tight_layout(h_pad=0.6); fig.savefig('../figs/audit_tiles.jpg', dpi=170, pil_kwargs={'quality': 88})
