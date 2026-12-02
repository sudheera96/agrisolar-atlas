"""Recompute random-CV, no-grid and project-substation checks with the PRIMARY feature set (no zoning, no OEDI flags)."""
import json, numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt as edt
from config import RAW, OUT
exec(open('05_baseline_model.py').read().split('res = {}')[0])
ZON = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
GRIDF = ['d_sub_km', 'd_sub115_km', 'd_line_km', 'd_line230_km']
out = {}
for st, df in D.items():
    F = [c for c in df.columns if c not in META and c not in ZON and not c.startswith('oedi')]
    out[st] = {'random_cv': cv(df, F, 'random'), 'spatial_cv': cv(df, F, 'spatial'), 'spatial_cv_no_grid': cv(df, [c for c in F if c not in GRIDF], 'spatial')}
sub = gpd.read_file(RAW / 'grid' / 'HIFLD_Substations_CA_MI_2021ver.geojson').to_crs(5070); sub = sub[sub.STATUS.fillna('').str.upper().str.contains('SERVICE')]
pv = gpd.read_file(f"zip://{RAW}/labels/uspvdbSHP.zip").to_crs(5070); near = sub.intersects(pv[pv.p_year >= 2017].buffer(2000).union_all())
for st, df in D.items():
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); s = sub[(sub.STATE == st) & ~near]; d2 = df.copy()
    for col, sel in [('d_sub_km', s), ('d_sub115_km', s[s.MAX_VOLT >= 115])]:
        r = rasterize([(x, 1) for x in sel.geometry], out_shape=(g.height, g.width), transform=g.transform, fill=0, dtype='uint8', all_touched=True)
        d2[col] = (edt(r == 0) * 0.25).astype('float32')[d2.row.values, d2.col.values]
    F = [c for c in df.columns if c not in META and c not in ZON and not c.startswith('oedi')]
    out[st]['spatial_cv_no_project_substations'] = cv(d2, F, 'spatial')
json.dump(out, open(OUT / 'primary_consistency.json', 'w'), indent=1); print(json.dumps(out))
