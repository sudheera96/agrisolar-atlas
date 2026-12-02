"""RQ4 deep model inputs: 9x9-cell (2.25 km) multi-band patches around each training sample.
Sample: all positives + random unlabeled (CA 60,000; MI 50,000), seed 11. Saved as float16 npz for the CNN (30b)."""
import sys, numpy as np, pandas as pd, rasterio
from config import OUT
st = sys.argv[1]; NU = {'CA': 60000, 'MI': 50000}[st]; K = 4
df = pd.read_parquet(OUT / f'{st}_train_table.parquet')
rng = np.random.default_rng(11)
idx = np.r_[np.where(df.y == 1)[0], rng.choice(np.where(df.y == 0)[0], NU, replace=False)]
s = df.iloc[idx].reset_index(drop=True)
BANDS = [('cdl2016_frac', b) for b in range(1, 10)] + [('terrain', 1), ('terrain', 2), ('protected', 1), ('urban', 1), ('gridinfra', 1)]
r = s.row.values.astype(int)[:, None] + np.repeat(np.arange(-K, K + 1), 2 * K + 1)[None, :] + K
c = s.col.values.astype(int)[:, None] + np.tile(np.arange(-K, K + 1), 2 * K + 1)[None, :] + K
P = np.zeros((len(s), len(BANDS), (2 * K + 1) ** 2), np.float16)
for j, (f, b) in enumerate(BANDS):
    src = rasterio.open(OUT / f'{st}_{f}.tif'); a = src.read(b).astype(np.float32)
    a[(a == src.nodata) | ~np.isfinite(a)] = np.nan
    mu, sd = np.nanmean(a), np.nanstd(a) + 1e-6; a = np.nan_to_num((a - mu) / sd, nan=0.0)
    a = np.pad(a, K); P[:, j, :] = a[r, c].astype(np.float16); del a
np.savez_compressed(OUT / f'{st}_patches9.npz', P=P, idx=idx)
s.to_parquet(OUT / f'{st}_patch_sample.parquet'); print(st, P.shape, s.y.sum())
