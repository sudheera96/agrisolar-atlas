"""Reviewer item #21: population-weighted version of the CEJST equity overlay (11_equity_overlay.py was area-weighted).
CEJST 2.0 is defined on 2010 tracts only, so 2010 tracts are kept (no 2020 DAC designation exists).
Outputs Data/processed/equity_popweight.json."""
import io, json, zipfile, numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from config import RAW, OUT
z = zipfile.ZipFile(RAW / 'equity/CEJST_v1_UrbanInstitute_data.zip'); inner = zipfile.ZipFile(io.BytesIO(z.read('data/cejst_tract.zip')))
c = pd.read_csv(inner.open('cjest_data.csv'), dtype=str, usecols=['Census tract 2010 ID', 'Identified as disadvantaged', 'Total population'])
c['dac'] = c['Identified as disadvantaged'].str.lower().eq('true').astype(int); c['pop'] = pd.to_numeric(c['Total population'], errors='coerce').fillna(0)
res = {}
for st, f in [('CA', '06'), ('MI', '26')]:
    t = gpd.read_file(f"zip://{RAW}/equity/tl_2010_{f}_tract10.zip").to_crs(5070).merge(c, left_on='GEOID10', right_on='Census tract 2010 ID', how='inner').reset_index(drop=True)
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif')
    tid = rasterize([(geom, i) for i, geom in enumerate(t.geometry)], out_shape=(g.height, g.width), transform=g.transform, fill=-1, dtype='int32')
    mask = g.read(1) == 1
    frac = rasterio.open(OUT / f'{st}_uspvdb_frac.tif').read(1); yr = rasterio.open(OUT / f'{st}_uspvdb_year.tif').read(1)
    new = mask & (frac >= 0.5) & (yr >= 2017) & (tid >= 0)
    ncell = np.bincount(tid[new], minlength=len(t)); t['new_solar_cells'] = ncell
    host = t[t.new_solar_cells > 0]
    P = t['pop'].sum()
    res[st] = {'tracts': int(len(t)), 'tracts_with_new_solar': int(len(host)),
        'population_share_in_DAC': round(float(t.loc[t.dac == 1, 'pop'].sum() / P), 3),
        'tract_share_DAC': round(float(t.dac.mean()), 3),
        'host_tracts_share_DAC': round(float(host.dac.mean()), 3),
        'population_in_host_tracts_share_DAC': round(float(host.loc[host.dac == 1, 'pop'].sum() / host['pop'].sum()), 3),
        'new_solar_cells_share_DAC': round(float(host.loc[host.dac == 1, 'new_solar_cells'].sum() / host.new_solar_cells.sum()), 3)}
    print(st, res[st], flush=True)
json.dump(res, open(OUT / 'equity_popweight.json', 'w'), indent=1)
