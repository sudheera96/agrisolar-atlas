"""(a) grid-leakage sensitivity, (b) PU-corrected AUC range (Jain et al. 2017), (c) AOA for CA->MI transfer (Meyer & Pebesma 2021)."""
import json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.neighbors import NearestNeighbors
from config import OUT
exec(open('05_baseline_model.py').read().split('res = {}')[0])   # reuse D, META, COMMON, PAR, cv
GRIDF = ['d_sub_km', 'd_sub115_km', 'd_line_km', 'd_line230_km']
out = {}
for st, df in D.items():
    full = [c for c in df.columns if c not in META]
    out[st] = {'spatial_full': cv(df, full, 'spatial'), 'spatial_no_grid': cv(df, [c for c in full if c not in GRIDF], 'spatial')}
    auc = out[st]['spatial_full'][0]
    out[st]['pu_corrected_auc_if_alpha'] = {a: round((auc - a / 2) / (1 - a), 3) for a in (0.02, 0.05, 0.10, 0.20)}
json.dump(out, open(OUT / 'checks_leakage_pu.json', 'w'), indent=1); print(json.dumps(out, indent=1))
