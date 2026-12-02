"""v0 decision classes on the top-5% most solar-suitable non-excluded land.
1 Solar-OK (little farmland)  2 Agrivoltaic candidate (mid farmland / pasture / grazing)  3 Protect: high-quality farmland
Farmland quality (fvp_util.hq_farmland): CA = FMMP Prime+Statewide+Unique; MI = NRCS gNATSGO prime/statewide/unique soils on farmed land."""
import sys, json, numpy as np, rasterio
from config import OUT
from fvp_util import hq_farmland
R = lambda st, n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
res = {}
for st in ['CA', 'MI']:
    mask = R(st, 'grid250_mask') == 1; s = R(st, 'suitability_raw'); solar = R(st, 'uspvdb_frac')
    crop = R(st, 'cdl2016_frac', 1) + R(st, 'cdl2016_frac', 2); fallow = R(st, 'cdl2016_frac', 3); hay = R(st, 'cdl2016_frac', 4)
    water = R(st, 'cdl2016_frac', 8); urban = R(st, 'urban', 1); gap = R(st, 'protected', 1); slope = R(st, 'terrain', 2)
    excl = (~mask) | (water > 0.5) | (urban > 0.5) | (gap > 0.5) | (slope > 10) | (solar > 0)
    ok = ~excl & (s >= 0); thr = np.quantile(s[ok], 0.95); top = ok & (s >= thr)
    if st == 'CA':
        hq = (R(st, 'ca_fmmp', 1) + R(st, 'ca_fmmp', 2) + R(st, 'ca_fmmp', 3)) >= 0.5
        midfarm = ((crop + fallow) >= 0.25) | (hay >= 0.5) | (R(st, 'ca_fmmp', 5) >= 0.5) | (R(st, 'ca_fmmp', 4) >= 0.5)
    else:
        hq = hq_farmland(st) >= 0.5; midfarm = ((crop + fallow) >= 0.25) | (hay >= 0.5)
    cls = np.zeros(mask.shape, 'uint8'); cls[top] = 1; cls[top & midfarm & ~hq] = 2; cls[top & hq] = 3
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); prof = g.profile.copy(); prof.update(dtype='uint8', nodata=255, compress='deflate')
    c2 = cls.copy(); c2[~mask] = 255
    with rasterio.open(OUT / f'{st}_classes_v0.tif', 'w', **prof) as d: d.write(c2, 1)
    acres = lambda m: float(m.sum()) * 15.4441   # 250 m cell = 15.44 acres
    r = {}
    for k, nm in [(1, 'solar_ok'), (2, 'agrivoltaic_candidate'), (3, 'protect_high_quality_farmland')]:
        a = acres(cls == k); r[nm] = {'acres': round(a), 'GW_at_Bolinger_0.29MWdc_per_acre': round(a * 0.29 / 1000, 1), 'GW_at_AFT_6.3ac_per_MW': round(a / 6.3 / 1000, 1)}
    r['top5pct_threshold'] = round(float(thr), 4); r['excluded_share_of_state'] = round(float(excl[mask].mean()), 3)
    r['share_of_top5pct_on_high_quality_farmland'] = round(float((top & hq).sum() / top.sum()), 3)
    res[st] = r
json.dump(res, open(OUT / 'classes_v0_summary.json', 'w'), indent=1); print(json.dumps(res, indent=1))
