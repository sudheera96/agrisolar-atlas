"""Reviewer-driven checks.
(a) Temporal hold-out: train on solar built 2017-2020 (grid data from ~2021 matches), predict cells built 2021-2023.
(b) Circularity: 'crop-blind' model (no CDL land-use features) -> does the top-5% still fall on high-quality farmland?
(c) Block-size sensitivity for spatial CV (25, 50, 100 km)."""
import json, numpy as np, pandas as pd, lightgbm as lgb, rasterio
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
exec(open('05_baseline_model.py').read().split('res = {}')[0])
ZON = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
def feats_of(df, drop=()):
    return [c for c in df.columns if c not in META and c not in ZON and not c.startswith('oedi') and not any(c.startswith(d) for d in drop)]
def fit(X, y):
    w = np.where(y == 1, (y == 0).sum() / max(1, y.sum()), 1.0); return lgb.LGBMClassifier(**PAR).fit(X, y, sample_weight=w)
out = {}
for st, df in D.items():
    o = {}; F = feats_of(df)
    # (a) temporal: positives 2017-2020 train; 2021+ test; unlabeled split by 50 km blocks to keep test areas unseen? -> use all unlabeled randomly split 50/50
    rng = np.random.default_rng(3); unl = df[df.y == 0]; msk = rng.random(len(unl)) < 0.5
    tr = pd.concat([df[(df.y == 1) & (df.solar_year <= 2020)], unl[msk]]); te = pd.concat([df[(df.y == 1) & (df.solar_year >= 2021)], unl[~msk]])
    m = fit(tr[F], tr.y.values); p = m.predict_proba(te[F])[:, 1]
    o['temporal_train2017_20_test2021_23'] = {'n_pos_train': int(tr.y.sum()), 'n_pos_test': int(te.y.sum()), 'AUC': round(roc_auc_score(te.y, p), 3), 'AP': round(average_precision_score(te.y, p), 3), 'base_rate': round(float(te.y.mean()), 4)}
    # (c) block size
    o['spatial_cv_by_block_km'] = {}
    for km in (25, 50, 100):
        G = (np.floor(df.x / (km * 1000))).astype(int) * 100000 + (np.floor(df.yc / (km * 1000))).astype(int); y = df.y.values; pp = np.zeros(len(df))
        for a, b in GroupKFold(5).split(df, y, G): pp[b] = fit(df.iloc[a][F], y[a]).predict_proba(df.iloc[b][F])[:, 1]
        o['spatial_cv_by_block_km'][km] = (round(roc_auc_score(y, pp), 3), round(average_precision_score(y, pp), 3))
    # (b) crop-blind model spatial CV skill
    Fb = feats_of(df, drop=('cdl16_',) + (('fmmp_', 'williamson_') if st == 'CA' else ()))
    G = (np.floor(df.x / 50000)).astype(int) * 100000 + (np.floor(df.yc / 50000)).astype(int); y = df.y.values; pp = np.zeros(len(df))
    for a, b in GroupKFold(5).split(df, y, G): pp[b] = fit(df.iloc[a][Fb], y[a]).predict_proba(df.iloc[b][Fb])[:, 1]
    o['crop_blind_spatial_cv(AUC,AP)'] = (round(roc_auc_score(y, pp), 3), round(average_precision_score(y, pp), 3)); o['crop_blind_features'] = Fb
    out[st] = o
json.dump(out, open(OUT / 'reviewer_checks_a_c.json', 'w'), indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'crop_blind_features'} for k, v in out.items()}, indent=1))
