"""v0.6 figures: (a) decision classes renamed At risk / Savable / Safe; (b) RQ2 agrivoltaic fit stacked bars."""
import json, numpy as np, rasterio, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from config import OUT
FIG = OUT.parent.parent / 'figures'
cols = ['#e9e6df', '#9ab7c9', '#e3b23c', '#b23a2e']   # background, safe, savable, at risk
fig, ax = plt.subplots(1, 2, figsize=(11, 6.2), dpi=200)
for a, st, ttl in [(ax[0], 'CA', 'California'), (ax[1], 'MI', 'Michigan')]:
    m = rasterio.open(OUT / f'{st}_grid250_mask.tif').read(1); c = rasterio.open(OUT / f'{st}_classes_v0.tif').read(1)
    c = np.where(c == 255, 0, c); s = 2
    # max-pool so small classes stay visible
    H, W = (c.shape[0] // s) * s, (c.shape[1] // s) * s
    cp = c[:H, :W].reshape(H // s, s, W // s, s).max(axis=(1, 3)); mp = m[:H, :W].reshape(H // s, s, W // s, s).max(axis=(1, 3))
    img = np.where(mp == 1, cp.astype(float), np.nan); img[img < 0] = np.nan
    cm = ListedColormap(cols); cm.set_bad('white')
    a.imshow(img, cmap=cm, vmin=-0.5, vmax=3.5, interpolation='nearest'); a.set_title(ttl, fontsize=13); a.axis('off')
fig.legend(handles=[Patch(color=cols[3], label='At risk: high-quality farmland'), Patch(color=cols[2], label='Savable: other farmland (dual use possible)'),
                    Patch(color=cols[1], label='Safe: little farmland'), Patch(color=cols[0], label='Outside top 5% / excluded')],
           loc='lower center', ncol=2, frameon=False, fontsize=10)
plt.tight_layout(rect=(0, 0.08, 1, 1)); plt.savefig(FIG / 'fig5_classes_CA_MI.png'); plt.close()

r = json.load(open(OUT / 'agrivoltaic_fit.json'))
groups = [('shade_benefit_produce', 'Shade-benefit produce\n(berries, fruit, tomatoes, peppers)', '#3f8f4f'),
          ('shade_tolerant_crops', 'Shade-tolerant crops\n(leafy, roots, small grains)', '#9cc58a'),
          ('forage_grazing', 'Forage and grazing\n(hay, alfalfa, pasture)', '#d9c27a'),
          ('shrub_rangeland', 'Shrub rangeland', '#c9b8a3'),
          ('habitat_only', 'Fallow / barren\n(habitat)', '#8fb3c9'),
          ('shade_sensitive_crops', 'Shade-sensitive crops\n(corn, soybeans, beans)', '#b23a2e'),
          ('other_ag', 'Other (nuts, cotton, rice)', '#7a7a7a')]
bars = [('CA', 'agrivoltaic_candidate', 'California\nSavable'), ('CA', 'protect', 'California\nAt risk'),
        ('MI', 'agrivoltaic_candidate', 'Michigan\nSavable'), ('MI', 'protect', 'Michigan\nAt risk')]
fig, a = plt.subplots(figsize=(9, 5.2), dpi=200); left = np.zeros(len(bars))
for k, lab, col in groups:
    v = np.array([r[s][c]['share_of_ag'][k] * 100 for s, c, _ in bars])
    a.barh(range(len(bars)), v, left=left, color=col, label=lab, edgecolor='white', linewidth=0.5)
    for i, (x, w) in enumerate(zip(left, v)):
        if w >= 6: a.text(x + w / 2, i, f'{w:.0f}%', ha='center', va='center', fontsize=8, color='white' if col in ('#3f8f4f', '#b23a2e', '#7a7a7a') else 'black')
    left += v
a.set_yticks(range(len(bars))); a.set_yticklabels([b[2] for b in bars]); a.invert_yaxis(); a.set_xlim(0, 100)
a.set_xlabel('Share of farmland in the class (CDL 2025), %'); a.spines[['top', 'right']].set_visible(False)
a.legend(loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=4, fontsize=7.5, frameon=False)
plt.tight_layout(); plt.savefig(FIG / 'fig4_agrivoltaic_fit.png', bbox_inches='tight'); plt.close(); print('ok')
