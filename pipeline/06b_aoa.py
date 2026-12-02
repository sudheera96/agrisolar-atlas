"""(a) grid-leakage sensitivity, (b) PU-corrected AUC range (Jain et al. 2017), (c) AOA for CA->MI transfer (Meyer & Pebesma 2021)."""
import json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.neighbors import NearestNeighbors
from config import OUT
exec(open('05_baseline_model.py').read().split('res = {}')[0])   # reuse D, META, COMMON, PAR, cv
GRIDF = ['d_sub_km', 'd_sub115_km', 'd_line_km', 'd_line230_km']
import sys
CLIM = ['ghi_kwh_m2_day', 'pvout_kwh_kwp_day', 'temp_c', 'elev_m']
if len(sys.argv) > 1 and sys.argv[1] == 'noclim': COMMON = [c for c in COMMON if c not in CLIM]
out = {}
# AOA: CA model -> MI
A, B = D['CA'], D['MI']; w = np.where(A.y == 1, (A.y == 0).sum() / A.y.sum(), 1.0)
m = lgb.LGBMClassifier(**PAR, importance_type='gain').fit(A[COMMON], A.y, sample_weight=w)
imp = m.feature_importances_ / m.feature_importances_.sum()
mu, sd = A[COMMON].mean(), A[COMMON].std().replace(0, 1)
Z = lambda X: ((X[COMMON] - mu) / sd).fillna(0).values * imp
rng = np.random.default_rng(0); tr = A.sample(30000, random_state=0); Ztr = Z(tr)
nn = NearestNeighbors(n_neighbors=2).fit(Ztr); dtr, _ = nn.kneighbors(Ztr)
from sklearn.metrics import pairwise_distances
si = rng.choice(len(Ztr), 2000, replace=False); dbar = pairwise_distances(Ztr[si]).mean()
DI_tr = dtr[:, 1] / dbar
q1, q3 = np.percentile(DI_tr, [25, 75]); thr = DI_tr[DI_tr <= q3 + 1.5 * (q3 - q1)].max()   # outlier-removed max (published AOA rule)
dB, _ = nn.kneighbors(Z(B), n_neighbors=1); DI_B = dB[:, 0] / dbar; inA = DI_B <= thr
p = m.predict_proba(B[COMMON])[:, 1]
def sc(mk): return (round(roc_auc_score(B.y[mk], p[mk]), 3), round(average_precision_score(B.y[mk], p[mk]), 3), int(B.y[mk].sum()), int(mk.sum())) if B.y[mk].nunique() > 1 else None
out['AOA_CA_to_MI_' + (sys.argv[1] if len(sys.argv) > 1 else 'all')] = {'threshold_DI': round(float(thr), 3), 'share_MI_sample_inside_AOA': round(float(inA.mean()), 3),
    'share_MI_solar_cells_inside_AOA': round(float(inA[B.y.values == 1].mean()), 3),
    'inside(AUC,AP,npos,n)': sc(inA), 'outside(AUC,AP,npos,n)': sc(~inA), 'base_rate_inside': round(float(B.y[inA].mean()), 4)}
out['features'] = COMMON; json.dump(out, open(OUT / f"checks_aoa_{sys.argv[1] if len(sys.argv) > 1 else 'all'}.json", 'w'), indent=1); print(json.dumps(out, indent=1))
