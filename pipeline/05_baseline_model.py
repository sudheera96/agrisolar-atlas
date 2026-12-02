"""Baseline PU model (unlabeled treated as negative; scores are relative suitability, AUC is a PU lower bound).
Random 5-fold CV vs spatial block CV (50 km blocks), coordinates-only sanity model, CA<->MI transfer."""
import json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import StratifiedKFold, GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from config import OUT
D = {st: pd.read_parquet(OUT / f'{st}_train_table.parquet') for st in ['CA', 'MI']}
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']
COMMON = [c for c in D['MI'].columns if c in D['CA'].columns and c not in META and c not in ('zoning_record_found',)
          and not c.startswith('oedi') and c not in ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft')]
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
def cv(df, feats, split):
    y = df.y.values; p = np.zeros(len(df))
    if split == 'random': folds = StratifiedKFold(5, shuffle=True, random_state=1).split(df, y)
    else:
        blk = (np.floor(df.x / 50000)).astype(int).astype(str) + '_' + (np.floor(df.yc / 50000)).astype(int).astype(str)
        folds = GroupKFold(5).split(df, y, blk)
    for tr, te in folds:
        w = np.where(y[tr] == 1, (y[tr] == 0).sum() / max(1, y[tr].sum()), 1.0)
        m = lgb.LGBMClassifier(**PAR).fit(df.iloc[tr][feats], y[tr], sample_weight=w); p[te] = m.predict_proba(df.iloc[te][feats])[:, 1]
    return round(roc_auc_score(y, p), 3), round(average_precision_score(y, p), 3)
res = {}
for st, df in D.items():
    full = [c for c in df.columns if c not in META]
    res[st] = {'n_pos': int(df.y.sum()), 'n_unl': int((df.y == 0).sum()), 'prevalence_AP_baseline': round(df.y.mean(), 4)}
    for name, feats in [('full', full), ('common', COMMON), ('coords_only', ['x', 'yc'])]:
        res[st][name] = {'random_cv(AUC,AP)': cv(df, feats, 'random'), 'spatial_cv(AUC,AP)': cv(df, feats, 'spatial')}
    w = np.where(df.y == 1, (df.y == 0).sum() / df.y.sum(), 1.0)
    m = lgb.LGBMClassifier(**PAR, importance_type='gain').fit(df[full], df.y, sample_weight=w)
    imp = pd.Series(m.feature_importances_, full); res[st]['top_features_gain_pct'] = (100 * imp / imp.sum()).sort_values(ascending=False).head(10).round(1).to_dict()
for a, b in [('CA', 'MI'), ('MI', 'CA')]:
    A, B = D[a], D[b]; w = np.where(A.y == 1, (A.y == 0).sum() / A.y.sum(), 1.0)
    m = lgb.LGBMClassifier(**PAR).fit(A[COMMON], A.y, sample_weight=w); p = m.predict_proba(B[COMMON])[:, 1]
    res[f'transfer_{a}_to_{b}(AUC,AP)'] = (round(roc_auc_score(B.y, p), 3), round(average_precision_score(B.y, p), 3))
res['common_features'] = COMMON
json.dump(res, open(OUT / 'baseline_results.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'common_features'}, indent=1))
