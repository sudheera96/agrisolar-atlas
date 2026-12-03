"""California farmland-layer vintage checks.
(1) County-coverage proxy: share of cells cropped in 2016 with NO FMMP 2022 class mapped .
(2) Cropped-in-2016 cells: share on FMMP high-quality (P+S+U>=0.5) and on Williamson Act, solar cells vs unlabeled sample.
(3) Spatial-CV skill of the full model with and without the post-dated layers (FMMP 2022, Williamson Act 2025). Run: python 41_fmmp_vintage_checks.py [cv]"""
import sys, json, numpy as np, pandas as pd
from config import OUT
df = pd.read_parquet(OUT / __import__('os').environ.get('FVP_TABLE','CA_train_table.parquet'))
F = ['fmmp_prime', 'fmmp_statewide', 'fmmp_unique', 'fmmp_local', 'fmmp_grazing']
df['fm_any'] = df[F].sum(axis=1); df['hq'] = df[F[:3]].sum(axis=1) >= 0.5
df['crop16'] = (df.cdl16_annual_crop + df.cdl16_perennial_crop) >= 0.5; df['wa'] = df.williamson_active > 0
res = {}
c = df[df.crop16]
res['n_cropped2016_cells_in_sample'] = int(len(c))
res['cropped2016_with_no_FMMP2022_class_pct'] = round(100 * float((c.fm_any <= 0.01).mean()), 1)
res['all_cells_with_no_FMMP2022_class_pct'] = round(100 * float((df.fm_any <= 0.01).mean()), 1)
for name, g in (('solar_cells', c[c.y == 1]), ('unlabeled_sample', c[c.y == 0])):
    res[name] = {'n': int(len(g)), 'FMMP_hq_pct': round(100 * float(g.hq.mean()), 1), 'no_FMMP_class_pct': round(100 * float((g.fm_any <= 0.01).mean()), 1), 'Williamson_pct': round(100 * float(g.wa.mean()), 1)}
print(json.dumps(res, indent=1))
if len(sys.argv) > 1 and sys.argv[1] == 'cv':
    import lightgbm as lgb
    from sklearn.model_selection import GroupKFold
    from sklearn.metrics import roc_auc_score, average_precision_score
    META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year', 'fm_any', 'hq', 'crop16', 'wa']
    ZON = ('oedi2025_county_ordinance', 'oedi2025_prohibited_districts')
    PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
    base = [x for x in df.columns if x not in META and x not in ZON]
    V = {'full (primary)': base, 'drop FMMP 2022': [x for x in base if not x.startswith('fmmp_')], 'drop Williamson 2025': [x for x in base if not x.startswith('williamson_')], 'drop both (keep 2016 land use)': [x for x in base if not x.startswith(('fmmp_', 'williamson_'))]}
    y = df.y.values; blk = (np.floor(df.x / 50000)).astype(int).astype(str) + '_' + (np.floor(df.yc / 50000)).astype(int).astype(str); out = {}
    only = sys.argv[2] if len(sys.argv) > 2 else None
    for k, fs in V.items():
        if only and not k.startswith(only): continue
        p = np.zeros(len(df))
        for tr, te in GroupKFold(5).split(df, y, blk):
            w = np.where(y[tr] == 1, (y[tr] == 0).sum() / max(1, y[tr].sum()), 1.0)
            p[te] = lgb.LGBMClassifier(**PAR).fit(df.iloc[tr][fs], y[tr], sample_weight=w).predict_proba(df.iloc[te][fs])[:, 1]
        out[k] = {'n_features': len(fs), 'AUC': round(roc_auc_score(y, p), 3), 'AP': round(average_precision_score(y, p), 3)}; print(k, out[k], flush=True)
    # one results file; each run is stored under the farmland map it used (set FVP_MAP=map_2022 or map_2016)
    f = OUT / 'fmmp_vintage_checks.json'; allres = json.load(open(f)) if f.exists() else {}
    m = allres.setdefault(__import__('os').environ.get('FVP_MAP', 'map_2016'), {'diagnostics': res, 'spatial_cv_50km': {}})
    m['diagnostics'] = res; m['spatial_cv_50km'].update(out); json.dump(allres, open(f, 'w'), indent=1)
