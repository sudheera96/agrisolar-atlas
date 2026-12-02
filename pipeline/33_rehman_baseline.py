"""RQ4: embedding baseline in the spirit of Rehman et al. (2026): AlphaEarth Satellite Embedding V1 (2017, 64 bands, 10 m
averaged to our 250 m cells in Earth Engine) as the only predictors, versus our public-data features, on the same cells and the
same spatial 50 km block folds as 30b_deep_models.py. Models: random forest (as in Rehman et al.) and LightGBM on embeddings;
LightGBM on our features; LightGBM on both. Inputs: Data/raw/gee/agrisolar_emb2017_{ST}.csv (Earth Engine export)."""
import json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from config import RAW, OUT
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']; DROP = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
res = {}
for st in ['MI', 'CA']:
    s = pd.read_parquet(OUT / f'{st}_patch_sample.parquet').reset_index(drop=True); s['id'] = np.arange(len(s))
    e = pd.read_csv(RAW / f'gee/agrisolar_emb2017_{st}.csv'); E = [c for c in e.columns if c.startswith('A')]
    m = s.merge(e, on='id', how='inner'); miss = len(s) - len(m)
    F = [c for c in s.columns if c not in META + ['id'] and c not in DROP and not c.startswith('oedi')]
    y = m.y.values.astype(int)
    blk = (np.floor(m.x / 50000)).astype(int).astype(str) + '_' + (np.floor(m.yc / 50000)).astype(int).astype(str)
    pred = {k: np.zeros(len(m)) for k in ['rf_embeddings', 'lgbm_embeddings', 'lgbm_our_features', 'lgbm_both']}
    for tr, te in GroupKFold(5).split(m, y, blk):
        w = np.where(y[tr] == 1, (y[tr] == 0).sum() / y[tr].sum(), 1.0)
        rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight='balanced_subsample', n_jobs=2, random_state=0).fit(m.iloc[tr][E], y[tr])
        pred['rf_embeddings'][te] = rf.predict_proba(m.iloc[te][E])[:, 1]
        for k, cols in [('lgbm_embeddings', E), ('lgbm_our_features', F), ('lgbm_both', F + E)]:
            pred[k][te] = lgb.LGBMClassifier(**PAR).fit(m.iloc[tr][cols], y[tr], sample_weight=w).predict_proba(m.iloc[te][cols])[:, 1]
    res[st] = {'n_cells': int(len(m)), 'missing_embeddings': int(miss), 'n_pos': int(y.sum()), 'base_rate': round(float(y.mean()), 4),
               **{k: {'AUC': round(roc_auc_score(y, p), 3), 'AP': round(average_precision_score(y, p), 3)} for k, p in pred.items()}}
    print(st, res[st], flush=True)
json.dump(res, open(OUT / 'rehman_baseline.json', 'w'), indent=1)
