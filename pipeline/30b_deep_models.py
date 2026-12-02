"""RQ4: deep models vs gradient boosting under the same spatial 50 km block CV (5 folds), primary features (no zoning).
Models: LightGBM (tabular), MLP (tabular), CNN (9x9-cell multi-band patch, 2.25 km context) + tabular branch.
Sample: all positives + random unlabeled (CA 60,000; MI 50,000). Run in the cloud workspace (PyTorch CPU)."""
import sys, json, time, numpy as np, pandas as pd, lightgbm as lgb, torch, torch.nn as nn
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
torch.set_num_threads(2); torch.manual_seed(0); np.random.seed(0)
D = sys.argv[1]; OUTJ = sys.argv[2]
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']; DROP = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
class MLP(nn.Module):
    def __init__(s, k): super().__init__(); s.f = nn.Sequential(nn.Linear(k, 128), nn.ReLU(), nn.Dropout(0.2), nn.Linear(128, 64), nn.ReLU(), nn.Dropout(0.2), nn.Linear(64, 1))
    def forward(s, t, p=None): return s.f(t).squeeze(1)
class CNN(nn.Module):
    def __init__(s, k, b):
        super().__init__()
        s.c = nn.Sequential(nn.Conv2d(b, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.MaxPool2d(2),
                            nn.Conv2d(64, 64, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d(1), nn.Flatten())
        s.t = nn.Sequential(nn.Linear(k, 64), nn.ReLU())
        s.h = nn.Sequential(nn.Dropout(0.2), nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1))
    def forward(s, t, p): return s.h(torch.cat([s.c(p), s.t(t)], 1)).squeeze(1)
def fit_nn(model, Ttr, Ptr, ytr, Tte, Pte, epochs):
    pw = torch.tensor((ytr == 0).sum() / max(1, ytr.sum()), dtype=torch.float32)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4); lossf = nn.BCEWithLogitsLoss(pos_weight=pw)
    Tt, yt = torch.tensor(Ttr), torch.tensor(ytr, dtype=torch.float32); Pt = torch.tensor(Ptr) if Ptr is not None else None
    n = len(yt)
    for ep in range(epochs):
        model.train(); perm = torch.randperm(n)
        for i in range(0, n, 512):
            b = perm[i:i + 512]; opt.zero_grad()
            l = lossf(model(Tt[b], Pt[b] if Pt is not None else None), yt[b]); l.backward(); opt.step()
    model.eval(); out = []
    with torch.no_grad():
        Te = torch.tensor(Tte); Pe = torch.tensor(Pte) if Pte is not None else None
        for i in range(0, len(Te), 4096): out.append(torch.sigmoid(model(Te[i:i + 4096], Pe[i:i + 4096] if Pe is not None else None)).numpy())
    return np.concatenate(out)
res = {}
for st in ['MI', 'CA']:
    s = pd.read_parquet(f'{D}/{st}_patch_sample.parquet'); z = np.load(f'{D}/{st}_patches9.npz'); P = np.nan_to_num(z['P'].astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0).reshape(len(s), -1, 9, 9)
    F = [c for c in s.columns if c not in META and c not in DROP and not c.startswith('oedi')]
    X = s[F].astype(np.float32).values; y = s.y.values.astype(int)
    blk = (np.floor(s.x / 50000)).astype(int).astype(str) + '_' + (np.floor(s.yc / 50000)).astype(int).astype(str)
    pred = {m: np.zeros(len(s)) for m in ['lightgbm', 'mlp', 'cnn']}; t0 = time.time()
    for k, (tr, te) in enumerate(GroupKFold(5).split(X, y, blk)):
        w = np.where(y[tr] == 1, (y[tr] == 0).sum() / y[tr].sum(), 1.0)
        pred['lightgbm'][te] = lgb.LGBMClassifier(**PAR).fit(s.iloc[tr][F], y[tr], sample_weight=w).predict_proba(s.iloc[te][F])[:, 1]
        mu, sd = np.nanmean(X[tr], 0), np.nanstd(X[tr], 0) + 1e-6; Xtr, Xte = np.nan_to_num((X[tr] - mu) / sd).astype(np.float32), np.nan_to_num((X[te] - mu) / sd).astype(np.float32)
        pred['mlp'][te] = fit_nn(MLP(len(F)), Xtr, None, y[tr], Xte, None, 20)
        pred['cnn'][te] = fit_nn(CNN(len(F), P.shape[1]), Xtr, P[tr], y[tr], Xte, P[te], 12)
        print(st, 'fold', k, round(time.time() - t0), 's', flush=True)
    res[st] = {'n_pos': int(y.sum()), 'n_unl': int((y == 0).sum()), 'base_rate': round(float(y.mean()), 4),
               **{m: {'AUC': round(roc_auc_score(y, p), 3), 'AP': round(average_precision_score(y, p), 3)} for m, p in pred.items()}}
    print(st, res[st], flush=True)
    json.dump(res, open(OUTJ, 'w'), indent=1)
