"""Train state model on full table, predict every 250 m cell (row chunks), write {ST}_suitability.tif (0-1, rank-scaled)."""
import sys, numpy as np, pandas as pd, rasterio, lightgbm as lgb
from rasterio.windows import Window
from config import OUT
st = sys.argv[1]; BLIND = len(sys.argv) > 2 and sys.argv[2] == 'cropblind'; df = pd.read_parquet(OUT / f'{st}_train_table.parquet')
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']; feats = [c for c in df.columns if c not in META and c not in ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found') and not c.startswith('oedi') and not (BLIND and (c.startswith('cdl16_') or c.startswith('fmmp_') or c.startswith('williamson_')))]  # primary model: no zoning (timing/reverse causality)
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
w = np.where(df.y == 1, (df.y == 0).sum() / df.y.sum(), 1.0)
m = lgb.LGBMClassifier(**PAR).fit(df[feats], df.y, sample_weight=w)
layers = ['cdl2016_frac', 'solar', 'terrain', 'gridinfra', 'urban', 'protected'] + (['ca_fmmp', 'ca_williamson'] if st == 'CA' else [])
src = {L: rasterio.open(OUT / f'{st}_{L}.tif') for L in layers}
g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); H, W = g.height, g.width
out = np.full((H, W), -1, 'float32'); step = 300
for r0 in range(0, H, step):
    n = min(step, H - r0); win = Window(0, r0, W, n); cols = {}
    for L, s in src.items():
        for b in range(1, s.count + 1):
            name = s.descriptions[b - 1]; cols[f'cdl16_{name}' if L.startswith('cdl') else name] = s.read(b, window=win).ravel()
    X = pd.DataFrame(cols)[feats].replace(-9999, np.nan); mk = g.read(1, window=win).ravel() == 1
    p = np.full(X.shape[0], -1, 'float32')
    if mk.any(): p[mk] = m.predict_proba(X[mk])[:, 1]
    out[r0:r0 + n] = p.reshape(n, W)
prof = g.profile.copy(); prof.update(dtype='float32', nodata=-1, compress='deflate', predictor=3)
with rasterio.open(OUT / (f'{st}_suitability_cropblind.tif' if BLIND else f'{st}_suitability_raw.tif'), 'w', **prof) as d: d.write(out, 1)
v = out[out >= 0]; print(st, 'cells scored', v.size, 'quantiles 50/90/99/99.9', np.round(np.quantile(v, [.5, .9, .99, .999]), 4))
