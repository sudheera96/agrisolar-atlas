"""Elkan & Noto (2008) PU correction. Train an UNWEIGHTED classifier s(x)=P(labeled|x) with spatial-block CV;
c = mean s(x) over held-out positives (label frequency); P(y=1|x) = s(x)/c. Estimate hidden suitable share among unlabeled cells.
Also a 'spy' check (Liu et al. 2003): 10% of positives hidden in the unlabeled set."""
import json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
exec(open('05_baseline_model.py').read().split('res = {}')[0])
GROUPS = lambda df: (np.floor(df.x / 50000)).astype(int).astype(str) + '_' + (np.floor(df.yc / 50000)).astype(int).astype(str)
out = {}
for st, df in D.items():
    feats = [c for c in df.columns if c not in META and c not in ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft')]
    rng = np.random.default_rng(7); y = df.y.values.copy(); spy = np.zeros(len(df), bool)
    pi = np.flatnonzero(y == 1); spy[rng.choice(pi, int(0.1 * len(pi)), replace=False)] = True; s_lab = y.copy(); s_lab[spy] = 0
    s = np.zeros(len(df))
    for tr, te in GroupKFold(5).split(df, s_lab, GROUPS(df)):
        m = lgb.LGBMClassifier(**PAR).fit(df.iloc[tr][feats], s_lab[tr]); s[te] = m.predict_proba(df.iloc[te][feats])[:, 1]
    lab_pos = (s_lab == 1)
    c = float(s[lab_pos].mean()); p = np.clip(s / c, 0, 1)
    unl = (s_lab == 0) & ~spy
    out[st] = {'label_frequency_c': round(c, 4),
               'est_suitable_share_of_unlabeled(mean P)': round(float(p[unl].mean()), 4),
               'est_unlabeled_cells_with_P>0.5': round(float((p[unl] > 0.5).mean()), 4),
               'spy_recall_at_P>0.5': round(float((p[spy] > 0.5).mean()), 3),
               'spy_median_P': round(float(np.median(p[spy])), 3), 'unlabeled_median_P': round(float(np.median(p[unl])), 5),
               'AUC_spies_vs_unlabeled': round(roc_auc_score(np.r_[np.ones(spy.sum()), np.zeros(unl.sum())], np.r_[s[spy], s[unl]]), 3)}
json.dump(out, open(OUT / 'pu_elkan_noto.json', 'w'), indent=1); print(json.dumps(out, indent=1))
