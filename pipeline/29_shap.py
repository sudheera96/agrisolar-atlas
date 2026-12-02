"""RQ4: SHAP explanations for the primary full models (no zoning), LightGBM TreeExplainer.
Reports mean |SHAP| share by feature and by group, and direction (Spearman of feature value vs SHAP) on a 20,000-row sample."""
import json, numpy as np, pandas as pd, lightgbm as lgb, shap, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from config import OUT
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']
DROP = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
GRP = lambda c: ('land use (CDL 2016)' if c.startswith('cdl16') else 'farmland layers (FMMP, Williamson)' if c.startswith(('fmmp', 'williamson')) else
                 'grid distance' if c.startswith(('d_sub', 'd_line')) else 'solar and climate' if c in ('ghi_kwh_m2_day', 'pvout_kwh_kwp_day', 'temp_c') else
                 'terrain' if c in ('elev_m', 'slope_deg') else 'urban' if 'urban' in c else 'protection' if c.endswith(('_frac',)) else c)
NICE = {'slope_deg': 'Slope', 'pvout_kwh_kwp_day': 'PV output', 'd_line_km': 'Distance to any line', 'd_line230_km': 'Distance to 230 kV+ line', 'elev_m': 'Elevation', 'temp_c': 'Air temperature', 'd_urban_km': 'Distance to urban area', 'ghi_kwh_m2_day': 'Solar irradiance (GHI)', 'fmmp_grazing': 'FMMP grazing land', 'd_sub_km': 'Distance to substation', 'd_sub115_km': 'Distance to 115 kV+ substation', 'cdl16_annual_crop': 'Annual crops (2016)', 'cdl16_forest': 'Forest (2016)', 'cdl16_developed': 'Developed (2016)'}
res = {}; fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), dpi=200)
for ax, st in zip(axs, ['CA', 'MI']):
    df = pd.read_parquet(OUT / f'{st}_train_table.parquet')
    F = [c for c in df.columns if c not in META and c not in DROP and not c.startswith('oedi')]
    w = np.where(df.y == 1, (df.y == 0).sum() / df.y.sum(), 1.0)
    m = lgb.LGBMClassifier(**PAR).fit(df[F], df.y, sample_weight=w)
    rng = np.random.default_rng(7); pos = np.where(df.y == 1)[0]; unl = rng.choice(np.where(df.y == 0)[0], 20000 - len(pos), replace=False)
    X = df.iloc[np.r_[pos, unl]][F]
    sv = shap.TreeExplainer(m).shap_values(X); sv = sv[1] if isinstance(sv, list) else sv
    a = np.abs(sv).mean(0); share = pd.Series(a / a.sum(), F).sort_values(ascending=False)
    direc = {f: round(float(spearmanr(X[f], sv[:, i])[0]), 2) for i, f in enumerate(F) if X[f].std() > 0}
    g = share.groupby(share.index.map(GRP)).sum().sort_values(ascending=False)
    res[st] = {'top10_share': share.head(10).round(3).to_dict(), 'group_share': g.round(3).to_dict(),
               'direction_spearman_value_vs_shap_top10': {f: direc.get(f) for f in share.head(10).index}}
    top = share.head(10)[::-1]
    ax.barh(range(10), top.values * 100, color=[('#b23a2e' if direc.get(f) > 0 else '#3d6f8e') if (direc.get(f) is not None and np.isfinite(direc.get(f)) and abs(direc.get(f)) >= 0.3) else '#9a9a9a' for f in top.index])
    ax.set_yticks(range(10)); ax.set_yticklabels([NICE.get(f, f) for f in top.index], fontsize=9); ax.set_title({'CA': 'California', 'MI': 'Michigan'}[st])
    ax.set_xlabel('Share of mean |SHAP|, %'); ax.spines[['top', 'right']].set_visible(False)
fig.text(0.5, 0.01, 'Red: higher values raise development pressure; blue: higher values lower it; grey: mixed (|rho| < 0.3)', ha='center', fontsize=9)
plt.tight_layout(rect=(0, 0.04, 1, 1)); plt.savefig(OUT.parent.parent / 'figures' / 'shap_top10_CA_MI.png'); plt.close()
json.dump(res, open(OUT / 'shap_results.json', 'w'), indent=1); print(json.dumps(res, indent=1))
