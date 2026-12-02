"""Figure 7: California model (no climate predictors) applied to Michigan; grey = outside area of applicability."""
import numpy as np, rasterio, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from config import OUT
from pathlib import Path
FIG = OUT.parents[1] / 'figures'
s = rasterio.open(OUT / 'MI_transfer_CAmodel.tif').read(1).astype('float32'); a = rasterio.open(OUT / 'MI_transfer_AOA.tif').read(1)
m = rasterio.open(OUT / 'MI_grid250_mask.tif').read(1) == 1
v = m & (s >= 0); pct = np.full(s.shape, np.nan, 'float32')
r = s[v].argsort().argsort(); pct[v] = (r + 1) / v.sum()
show = np.where(v & (a == 1) & (pct >= 0.5), pct, np.nan)
grey = np.where(m & (a != 1), 1.0, np.nan); low = np.where(v & (a == 1) & (pct < 0.5), 1.0, np.nan)
fig, ax = plt.subplots(figsize=(5.2, 5.8), dpi=200)
ax.imshow(grey, cmap=matplotlib.colors.ListedColormap(['#b5b1b8']), interpolation='nearest')
ax.imshow(low, cmap=matplotlib.colors.ListedColormap(['#efece6']), interpolation='nearest')
im = ax.imshow(show, cmap='viridis', vmin=0.5, vmax=1, interpolation='nearest'); ax.axis('off')
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.set_label('Development-pressure percentile (top half shown)', fontsize=8); cb.ax.tick_params(labelsize=7)
out = (a[m] != 1).mean(); print('outside AOA', round(float(out), 3))
plt.tight_layout(); plt.savefig(FIG / 'fig7_transfer_aoa_v2.png', facecolor='white', bbox_inches='tight'); print('ok')
