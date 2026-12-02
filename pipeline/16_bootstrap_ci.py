"""95% CIs by spatial block bootstrap (50 km blocks, 1,000 reps) for headline numbers."""
import json, numpy as np, pandas as pd, rasterio, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
exec(open('05_baseline_model.py').read().split('res = {}')[0])
rng = np.random.default_rng(11); B = 1000
blk = lambda x, y: (np.floor(x / 50000)).astype(int) * 100000 + (np.floor(y / 50000)).astype(int)
def boot_ratio(num, den, blocks):
    u, inv = np.unique(blocks, return_inverse=True); N = np.bincount(inv, num, len(u)); Dn = np.bincount(inv, den, len(u))
    r = [N[i].sum() / max(Dn[i].sum(), 1e-9) for i in (rng.integers(0, len(u), len(u)) for _ in range(B))]
    return [round(float(num.sum() / den.sum()), 3), round(float(np.percentile(r, 2.5)), 3), round(float(np.percentile(r, 97.5)), 3)]
R = lambda st, n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
out = {}
for st, df in D.items():
    o = {}; pos = df[df.y == 1]; bp = blk(pos.x.values, pos.yc.values)
    farm = (pos[['cdl16_annual_crop', 'cdl16_perennial_crop', 'cdl16_fallow_idle', 'cdl16_hay_pasture']].sum(axis=1)).values
    o['R1_farmland_share_under_new_solar[est,lo,hi]'] = boot_ratio(farm, np.ones(len(pos)), bp)
    o['R1_annual_crop_share'] = boot_ratio(pos.cdl16_annual_crop.values, np.ones(len(pos)), bp)
    dac = R(st, 'cejst2_dac')[pos.row.values, pos.col.values]; ok = dac >= 0
    o['R7_new_solar_in_DAC'] = boot_ratio((dac[ok] == 1).astype(float), np.ones(ok.sum()), bp[ok])
    # spatial CV predictions -> block-bootstrapped AUC/AP
    feats = [c for c in df.columns if c not in META and c not in ('solar_principal_ok','solar_in_ag_district','unzoned','np_setback_ft','zoning_record_found') and not c.startswith('oedi')]; y = df.y.values; p = np.zeros(len(df)); G = blk(df.x.values, df.yc.values)
    for tr, te in GroupKFold(5).split(df, y, G):
        w = np.where(y[tr] == 1, (y[tr] == 0).sum() / y[tr].sum(), 1.0)
        p[te] = lgb.LGBMClassifier(**PAR).fit(df.iloc[tr][feats], y[tr], sample_weight=w).predict_proba(df.iloc[te][feats])[:, 1]
    u, inv = np.unique(G, return_inverse=True); idx_by = [np.flatnonzero(inv == k) for k in range(len(u))]; aucs, aps = [], []
    for _ in range(300):
        ii = np.concatenate([idx_by[k] for k in rng.integers(0, len(u), len(u))])
        if y[ii].min() == y[ii].max(): continue
        aucs.append(roc_auc_score(y[ii], p[ii])); aps.append(average_precision_score(y[ii], p[ii]))
    o['R3_spatialCV_AUC'] = [round(roc_auc_score(y, p), 3)] + [round(float(v), 3) for v in np.percentile(aucs, [2.5, 97.5])]
    o['R3_spatialCV_AP'] = [round(average_precision_score(y, p), 3)] + [round(float(v), 3) for v in np.percentile(aps, [2.5, 97.5])]
    # R6: share of top-5% class cells on high-quality farmland (classes 1-3 = top 5%)
    cls = R(st, 'classes_v0'); H, W = cls.shape; T = rasterio.open(OUT / f'{st}_grid250_mask.tif').transform
    rr, cc = np.nonzero((cls >= 1) & (cls <= 3)); xs = T.c + (cc + .5) * 250; ys = T.f - (rr + .5) * 250
    o['R6_top5pct_on_HQ_farmland'] = boot_ratio((cls[rr, cc] == 3).astype(float), np.ones(rr.size), blk(xs, ys))
    out[st] = o
json.dump(out, open(OUT / 'bootstrap_ci.json', 'w'), indent=1); print(json.dumps(out, indent=1))
