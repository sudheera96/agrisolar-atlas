"""Reviewer item #19: CDL classes shift between years. Re-label land under new (2017+) solar with a 3-year rule.
Needs processed/{ST}_cdl{2014,2015,2016}_frac.tif (run: python 02_cdl_fractions.py ST 2014 / 2015 first; raw files
Data/raw/farmland/CDL_2014_{06,26}.tif and CDL_2015_{06,26}.tif from NASS CropScape).
Farmed = annual + perennial crop + fallow + hay/pasture >= 0.5 (as in fvp_util.hq_farmland). Compares 2016-only vs
farmed in >= 2 of 2014-2016 vs farmed in all 3 years. Output processed/multiyear_cdl.json."""
import json, numpy as np, rasterio
from config import OUT
FARM = [0, 1, 2, 3]; res = {}
for st in ['CA', 'MI']:
    m = rasterio.open(OUT / f'{st}_grid250_mask.tif').read(1) == 1
    frac = rasterio.open(OUT / f'{st}_uspvdb_frac.tif').read(1); yr = rasterio.open(OUT / f'{st}_uspvdb_year.tif').read(1)
    new = m & (frac >= 0.5) & (yr >= 2017)
    farmed = {}
    for y in (2014, 2015, 2016):
        with rasterio.open(OUT / f'{st}_cdl{y}_frac.tif') as s: farmed[y] = sum(s.read(b + 1)[new] for b in FARM) >= 0.5
    k = farmed[2014].astype(int) + farmed[2015] + farmed[2016]
    a_crop = {}
    for y in (2014, 2015, 2016):
        with rasterio.open(OUT / f'{st}_cdl{y}_frac.tif') as s: a_crop[y] = s.read(1)[new] >= 0.5
    res[st] = {'new_solar_cells': int(new.sum()),
        'farmed_2016_only': round(float(farmed[2016].mean()), 3),
        'farmed_2_of_3_years': round(float((k >= 2).mean()), 3),
        'farmed_all_3_years': round(float((k == 3).mean()), 3),
        'annual_crop_2016': round(float(a_crop[2016].mean()), 3),
        'annual_crop_2_of_3': round(float(((a_crop[2014].astype(int) + a_crop[2015] + a_crop[2016]) >= 2).mean()), 3),
        'class_agreement_2015_vs_2016_farmed': round(float((farmed[2015] == farmed[2016]).mean()), 3)}
    print(st, res[st], flush=True)
json.dump(res, open(OUT / 'multiyear_cdl.json', 'w'), indent=1)
# Michigan primary farmland-quality definition uses 2016 land use; recompute with the 3-year rule.
import fvp_util
st = 'MI'; m = rasterio.open(OUT / f'{st}_grid250_mask.tif').read(1) == 1
frac = rasterio.open(OUT / f'{st}_uspvdb_frac.tif').read(1); yr = rasterio.open(OUT / f'{st}_uspvdb_year.tif').read(1)
new = m & (frac >= 0.5) & (yr >= 2017)
soil = np.clip(rasterio.open(OUT / f'{st}_gnatsgo.tif').read(1), 0, 1)[new]
fy = {}
for y in (2014, 2015, 2016):
    with rasterio.open(OUT / f'{st}_cdl{y}_frac.tif') as s: fy[y] = sum(s.read(b + 1)[new] for b in FARM) >= 0.5
k = fy[2014].astype(int) + fy[2015] + fy[2016]
hq16 = float(((soil >= 0.5) & fy[2016]).mean()); hq3 = float(((soil >= 0.5) & (k >= 2)).mean())
hq_util = float((fvp_util.hq_farmland('MI')[new] >= 0.5).mean())
res['MI']['hq_farmland_under_new_solar_2016_rule'] = round(hq16, 3); res['MI']['hq_farmland_under_new_solar_2of3_rule'] = round(hq3, 3); res['MI']['hq_check_fvp_util'] = round(hq_util, 3)
print('MI hq', hq16, hq3, hq_util)
json.dump(res, open(OUT / 'multiyear_cdl.json', 'w'), indent=1)
