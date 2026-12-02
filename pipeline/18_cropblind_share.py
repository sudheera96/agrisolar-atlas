"""Circularity check: share of top-k% land on high-quality farmland using the crop-blind model (no land-use inputs)."""
import json, numpy as np, rasterio
from config import OUT
from fvp_util import hq_farmland
R = lambda st, n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
res = {}
for st in ['CA', 'MI']:
    mask = R(st, 'grid250_mask') == 1; solar = R(st, 'uspvdb_frac'); crop = R(st, 'cdl2016_frac', 1) + R(st, 'cdl2016_frac', 2)
    excl = (~mask) | (R(st, 'cdl2016_frac', 8) > 0.5) | (R(st, 'urban', 1) > 0.5) | (R(st, 'protected', 1) > 0.5) | (R(st, 'terrain', 2) > 10) | (solar > 0)
    q = hq_farmland(st)
    r = {}
    for nm in ['suitability_raw', 'suitability_cropblind']:
        s = R(st, nm); ok = ~excl & (s >= 0); sv = s[ok]; qv = q[ok]; order = np.argsort(-sv, kind='stable')
        r[nm] = {f'top{k}%': round(float((qv[order[:int(len(sv) * k / 100)]] >= 0.5).mean()), 3) for k in (2.5, 5, 10, 20)}
    r['baseline_nonexcluded'] = round(float((q[~excl & mask] >= 0.5).mean()), 3); res[st] = r
json.dump(res, open(OUT / 'cropblind_share.json', 'w'), indent=1); print(json.dumps(res, indent=1))
