"""Leakage test: drop substations within 2 km of any solar site built 2017+ (could be project substations), recompute distance, re-run spatial CV."""
import json, numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt as edt
from config import RAW, OUT
exec(open('05_baseline_model.py').read().split('res = {}')[0])
sub = gpd.read_file(RAW / 'grid' / 'HIFLD_Substations_CA_MI_2021ver.geojson').to_crs(5070)
sub = sub[sub.STATUS.fillna('').str.upper().str.contains('SERVICE')]
pv = gpd.read_file(f"zip://{RAW}/labels/uspvdbSHP.zip").to_crs(5070); pv = pv[pv.p_year >= 2017]
near = sub.geometry.apply(lambda p: False)
buf = pv.buffer(2000).union_all()
near = sub.intersects(buf)
out = {}
for st, df in D.items():
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); s = sub[(sub.STATE == st) & ~near]
    out[st] = {'substations_total': int((sub.STATE == st).sum()), 'dropped_within_2km_of_2017plus_solar': int(((sub.STATE == st) & near).sum())}
    for col, sel in [('d_sub_km', s), ('d_sub115_km', s[s.MAX_VOLT >= 115])]:
        r = rasterize([(x, 1) for x in sel.geometry], out_shape=(g.height, g.width), transform=g.transform, fill=0, dtype='uint8', all_touched=True)
        d = (edt(r == 0) * 0.25).astype('float32'); df[col] = d[df.row.values, df.col.values]
    full = [c for c in df.columns if c not in META]
    out[st]['spatial_cv_no_project_substations(AUC,AP)'] = cv(df, full, 'spatial')
    out[st]['mean_d_sub_km_pos_vs_unl'] = [round(float(df.loc[df.y == 1, 'd_sub_km'].mean()), 2), round(float(df.loc[df.y == 0, 'd_sub_km'].mean()), 2)]
json.dump(out, open(OUT / 'checks_substation_leakage.json', 'w'), indent=1); print(json.dumps(out, indent=1))
