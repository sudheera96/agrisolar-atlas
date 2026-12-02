"""Label-threshold sensitivity: positives = cells with >=25% / 50% / 75% solar cover (built 2017+).
Reports pre-installation land use and spatial-CV skill (primary features) for each threshold."""
import json, sys, numpy as np, pandas as pd, rasterio, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from config import OUT
st = sys.argv[1]
P = lambda n: OUT / f'{st}_{n}.tif'
frac = rasterio.open(P('uspvdb_frac')).read(1); yr = rasterio.open(P('uspvdb_year')).read(1)
base = pd.read_parquet(OUT / f'{st}_train_table.parquet'); unl = base[base.y == 0]
ZON = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']; F = [c for c in base.columns if c not in META and c not in ZON and not c.startswith('oedi')]
layers = ['cdl2016_frac', 'solar', 'terrain', 'gridinfra', 'urban', 'protected'] + (['ca_fmmp', 'ca_williamson'] if st == 'CA' else [])
arrs = {}
for L in layers:
    with rasterio.open(P(L)) as s:
        for b in range(1, s.count + 1): arrs[(f'cdl16_{s.descriptions[b-1]}' if L.startswith('cdl') else s.descriptions[b-1])] = (L, b)
T = rasterio.open(P('grid250_mask')).transform
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
out = {}
for thr in (0.25, 0.5, 0.75):
    rr, cc = np.nonzero((frac >= thr) & (yr >= 2017))
    pos = pd.DataFrame({'row': rr, 'col': cc, 'y': 1.0}); pos['x'] = T.c + (pos.col + .5) * 250; pos['yc'] = T.f - (pos.row + .5) * 250
    for f, (L, b) in arrs.items():
        if f in F: pos[f] = rasterio.open(P(L)).read(b)[rr, cc]
    pos = pos.replace(-9999, np.nan)
    df = pd.concat([pos[['y', 'x', 'yc'] + F], unl[['y', 'x', 'yc'] + F]], ignore_index=True)
    farm = pos[['cdl16_annual_crop', 'cdl16_perennial_crop', 'cdl16_fallow_idle', 'cdl16_hay_pasture']].sum(axis=1).mean()
    G = (np.floor(df.x / 50000)).astype(int) * 100000 + (np.floor(df.yc / 50000)).astype(int); y = df.y.values; p = np.zeros(len(df))
    for a, b in GroupKFold(5).split(df, y, G):
        w = np.where(y[a] == 1, (y[a] == 0).sum() / y[a].sum(), 1.0); p[b] = lgb.LGBMClassifier(**PAR).fit(df.iloc[a][F], y[a], sample_weight=w).predict_proba(df.iloc[b][F])[:, 1]
    out[f'>={int(thr*100)}%'] = {'pos_cells': int(len(pos)), 'farmland_share_pre_install': round(float(farm), 3), 'annual_crop_share': round(float(pos.cdl16_annual_crop.mean()), 3),
                                'spatial_cv(AUC,AP)': (round(roc_auc_score(y, p), 3), round(average_precision_score(y, p), 3))}
json.dump(out, open(OUT / f'{st}_label_threshold.json', 'w'), indent=1); print(st, json.dumps(out))
