"""Share of top-k% most suitable (non-excluded) land on high-quality farmland, across thresholds."""
import json, numpy as np, rasterio
from config import OUT
from fvp_util import hq_farmland
R = lambda st, n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
res = {}
for st in ['CA', 'MI']:
    mask = R(st, 'grid250_mask') == 1; s = R(st, 'suitability_raw'); solar = R(st, 'uspvdb_frac')
    crop = R(st, 'cdl2016_frac', 1) + R(st, 'cdl2016_frac', 2)
    excl = (~mask) | (R(st, 'cdl2016_frac', 8) > 0.5) | (R(st, 'urban', 1) > 0.5) | (R(st, 'protected', 1) > 0.5) | (R(st, 'terrain', 2) > 10) | (solar > 0)
    ok = ~excl & (s >= 0); sv = s[ok]
    q = hq_farmland(st)
    qv = q[ok]; order = np.argsort(-sv, kind='stable')
    res[st] = {}
    for k in (2.5, 5, 10, 20):
        n = int(len(sv) * k / 100); top = order[:n]
        res[st][f'top{k}%'] = {f'hq>={t}': round(float((qv[top] >= t).mean()), 3) for t in (0.25, 0.5, 0.75)}
    res[st]['state_land_baseline'] = {f'hq>={t}': round(float((qv >= t).mean()), 3) for t in (0.25, 0.5, 0.75)}
json.dump(res, open(OUT / 'threshold_sensitivity.json', 'w'), indent=1); print(json.dumps(res, indent=1))
