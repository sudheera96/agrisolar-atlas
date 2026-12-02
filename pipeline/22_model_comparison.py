"""Alternative learners under the same spatial 50 km block CV (primary features): logistic regression, random forest, LightGBM.
Plus permutation importance (drop in spatial-CV AP when a feature group is shuffled) for LightGBM."""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
exec(open('05_baseline_model.py').read().split('res = {}')[0])
ZON = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
part = sys.argv[1]
out = {}
for st, df in D.items():
    F = [c for c in df.columns if c not in META and c not in ZON and not c.startswith('oedi')]
    G = (np.floor(df.x / 50000)).astype(int) * 100000 + (np.floor(df.yc / 50000)).astype(int); y = df.y.values
    folds = list(GroupKFold(5).split(df, y, G)); X = df[F]
    if part == 'models':
        res = {}
        for name in ['logistic', 'random_forest', 'lightgbm']:
            p = np.zeros(len(df))
            for a, b in folds:
                w = np.where(y[a] == 1, (y[a] == 0).sum() / y[a].sum(), 1.0)
                if name == 'logistic': m = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=2000, class_weight='balanced')).fit(X.iloc[a], y[a])
                elif name == 'random_forest': m = make_pipeline(SimpleImputer(), RandomForestClassifier(n_estimators=200, min_samples_leaf=20, max_features='sqrt', class_weight='balanced_subsample', n_jobs=2, random_state=0)).fit(X.iloc[a], y[a])
                else: m = lgb.LGBMClassifier(**PAR).fit(X.iloc[a], y[a], sample_weight=w)
                p[b] = m.predict_proba(X.iloc[b])[:, 1]
            res[name] = (round(roc_auc_score(y, p), 3), round(average_precision_score(y, p), 3))
        out[st] = res
    else:
        groups = {'land use (CDL 2016)': [c for c in F if c.startswith('cdl16_')], 'slope/elevation': ['slope_deg', 'elev_m'],
                  'solar & climate': ['ghi_kwh_m2_day', 'pvout_kwh_kwp_day', 'temp_c'], 'grid distance': ['d_sub_km', 'd_sub115_km', 'd_line_km', 'd_line230_km'],
                  'urban': ['urban_frac', 'd_urban_km'], 'protected land': ['gap12_frac', 'publicfee_frac', 'ag_easement_frac', 'any_easement_frac']}
        if st == 'CA': groups['CA farmland (FMMP/Williamson)'] = [c for c in F if c.startswith('fmmp_') or c.startswith('williamson_')]
        rng = np.random.default_rng(0); base = []; drops = {k: [] for k in groups}
        for a, b in folds:
            w = np.where(y[a] == 1, (y[a] == 0).sum() / y[a].sum(), 1.0); m = lgb.LGBMClassifier(**PAR).fit(X.iloc[a], y[a], sample_weight=w)
            Xb = X.iloc[b].copy(); yb = y[b]
            if yb.sum() == 0: continue
            ap0 = average_precision_score(yb, m.predict_proba(Xb)[:, 1]); base.append(ap0)
            for k, cols in groups.items():
                Xp = Xb.copy(); idx = rng.permutation(len(Xp))
                for c in cols: Xp[c] = Xp[c].values[idx]
                drops[k].append(ap0 - average_precision_score(yb, m.predict_proba(Xp)[:, 1]))
        tot = sum(max(0, np.mean(v)) for v in drops.values())
        out[st] = {k: {'AP_drop': round(float(np.mean(v)), 3), 'share_pct': round(100 * max(0, np.mean(v)) / tot, 1)} for k, v in sorted(drops.items(), key=lambda kv: -np.mean(kv[1]))}
json.dump(out, open(OUT / f'model_comparison_{part}.json', 'w'), indent=1); print(json.dumps(out, indent=1))
