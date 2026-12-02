"""Full-grid AOA for the CA->MI transfer model (no climate features). Resumable: run until DONE.
Writes MI_transfer_CAmodel.tif (score, -1 outside state) and MI_transfer_AOA.tif (1 inside, 0 outside)."""
import os, sys, time, pickle, numpy as np, pandas as pd, rasterio, lightgbm as lgb
from pathlib import Path
from rasterio.windows import Window
from sklearn.neighbors import NearestNeighbors
from sklearn.metrics import pairwise_distances
exec(open('05_baseline_model.py').read().split('res = {}')[0])
TMP = Path(os.path.expanduser('~/fvp_tmp')); TMP.mkdir(exist_ok=True); stp = TMP / 'aoa_state.pkl'
CLIM = ['ghi_kwh_m2_day', 'pvout_kwh_kwp_day', 'temp_c', 'elev_m']; F = [c for c in COMMON if c not in CLIM]
if stp.exists(): S = pickle.load(open(stp, 'rb'))
else:
    A = D['CA']; w = np.where(A.y == 1, (A.y == 0).sum() / A.y.sum(), 1.0)
    m = lgb.LGBMClassifier(**PAR, importance_type='gain').fit(A[F], A.y, sample_weight=w)
    imp = m.feature_importances_ / m.feature_importances_.sum(); mu, sd = A[F].mean(), A[F].std().replace(0, 1)
    tr = A.sample(20000, random_state=0); Ztr = ((tr[F] - mu) / sd).fillna(0).values * imp
    nn = NearestNeighbors(n_neighbors=2).fit(Ztr); dtr, _ = nn.kneighbors(Ztr)
    rng = np.random.default_rng(0); dbar = pairwise_distances(Ztr[rng.choice(len(Ztr), 2000, replace=False)]).mean(); DI = dtr[:, 1] / dbar
    q1, q3 = np.percentile(DI, [25, 75]); thr = DI[DI <= q3 + 1.5 * (q3 - q1)].max()
    g = rasterio.open(OUT / 'MI_grid250_mask.tif')
    S = dict(m=m, imp=imp, mu=mu, sd=sd, nn=nn, dbar=dbar, thr=thr, row=0, H=g.height, W=g.width,
             score=np.full((g.height, g.width), -1, 'float32'), aoa=np.full((g.height, g.width), 255, 'uint8'))
layers = ['cdl2016_frac', 'terrain', 'gridinfra', 'urban', 'protected']
src = {L: rasterio.open(OUT / f'MI_{L}.tif') for L in layers}; g = rasterio.open(OUT / 'MI_grid250_mask.tif')
t0 = time.time(); step = 100
while S['row'] < S['H'] and time.time() - t0 < float(sys.argv[1] if len(sys.argv) > 1 else 140):
    r0 = S['row']; n = min(step, S['H'] - r0); win = Window(0, r0, S['W'], n); cols = {}
    for L, s in src.items():
        for b in range(1, s.count + 1):
            nm = s.descriptions[b - 1]; cols[f'cdl16_{nm}' if L.startswith('cdl') else nm] = s.read(b, window=win).ravel()
    X = pd.DataFrame(cols)[F].replace(-9999, np.nan); mk = g.read(1, window=win).ravel() == 1
    sc = np.full(X.shape[0], -1, 'float32'); ao = np.full(X.shape[0], 255, 'uint8')
    if mk.any():
        sc[mk] = S['m'].predict_proba(X[mk])[:, 1]
        Z = ((X[mk] - S['mu']) / S['sd']).fillna(0).values * S['imp']; d, _ = S['nn'].kneighbors(Z, n_neighbors=1)
        ao[mk] = (d[:, 0] / S['dbar'] <= S['thr']).astype('uint8')
    S['score'][r0:r0 + n] = sc.reshape(n, S['W']); S['aoa'][r0:r0 + n] = ao.reshape(n, S['W']); S['row'] = r0 + n
if S['row'] >= S['H']:
    prof = g.profile.copy()
    p1 = prof.copy(); p1.update(dtype='float32', nodata=-1, compress='deflate')
    with rasterio.open(OUT / 'MI_transfer_CAmodel.tif', 'w', **p1) as d: d.write(S['score'], 1)
    p2 = prof.copy(); p2.update(dtype='uint8', nodata=255, compress='deflate')
    with rasterio.open(OUT / 'MI_transfer_AOA.tif', 'w', **p2) as d: d.write(S['aoa'], 1)
    a = S['aoa'][S['aoa'] != 255]; print('DONE share of MI land inside CA AOA:', round(float(a.mean()), 3)); stp.unlink(missing_ok=True)
else:
    pickle.dump(S, open(stp, 'wb')); print('PARTIAL row', S['row'], '/', S['H'])
