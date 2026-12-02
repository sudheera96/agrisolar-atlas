"""Sensitivity of the farmland-overlap results to the definition of high-quality farmland (fvp_util.hq_farmland variants).
primary (CA FMMP; MI gNATSGO soils on farmed land), soil (gNATSGO soil class only, both states), crop_proxy (MI earlier provisional).
Reports share of the top 5% (full and crop-blind models) on high-quality farmland, and the non-excluded baseline."""
import json, numpy as np, rasterio
from config import OUT
from fvp_util import hq_farmland
R = lambda st, n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
res = {}
for st in ['CA', 'MI']:
    mask = R(st, 'grid250_mask') == 1; solar = R(st, 'uspvdb_frac')
    excl = (~mask) | (R(st, 'cdl2016_frac', 8) > 0.5) | (R(st, 'urban', 1) > 0.5) | (R(st, 'protected', 1) > 0.5) | (R(st, 'terrain', 2) > 10) | (solar > 0)
    S = {nm: R(st, nm) for nm in ['suitability_raw', 'suitability_cropblind']}
    res[st] = {}
    for v in (['primary', 'soil'] + (['crop_proxy'] if st == 'MI' else [])):
        q = hq_farmland(st, v); r = {'baseline': round(float((q[~excl & mask] >= 0.5).mean()), 3)}
        for nm, s in S.items():
            ok = ~excl & (s >= 0); thr = np.quantile(s[ok], 0.95); top = ok & (s >= thr); r[nm + '_top5'] = round(float((q[top] >= 0.5).mean()), 3)
        res[st][v] = r
json.dump(res, open(OUT / 'farmland_definition_sensitivity.json', 'w'), indent=1); print(json.dumps(res, indent=1))
