"""CEJST 2.0 disadvantaged-community (DAC) overlay: where existing solar and v0 classes fall vs state land."""
import io, json, zipfile, numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from config import RAW, OUT
z = zipfile.ZipFile(RAW / 'equity/CEJST_v1_UrbanInstitute_data.zip'); inner = zipfile.ZipFile(io.BytesIO(z.read('data/cejst_tract.zip')))
c = pd.read_csv(inner.open('cjest_data.csv'), dtype=str, usecols=['Census tract 2010 ID', 'Identified as disadvantaged'])
c['dac'] = c['Identified as disadvantaged'].str.lower().eq('true').astype(float)
R = lambda st, n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
res = {}
for st, f in [('CA', '06'), ('MI', '26')]:
    t = gpd.read_file(f"zip://{RAW}/equity/tl_2010_{f}_tract10.zip").to_crs(5070).merge(c, left_on='GEOID10', right_on='Census tract 2010 ID', how='left')
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif')
    dac = rasterize([(geom, v) for geom, v in zip(t.geometry, t.dac.fillna(-1))], out_shape=(g.height, g.width), transform=g.transform, fill=-1, dtype='float32')
    prof = g.profile.copy(); prof.update(dtype='float32', nodata=-1, compress='deflate')
    with rasterio.open(OUT / f'{st}_cejst2_dac.tif', 'w', **prof) as d: d.write(dac, 1)
    mask = R(st, 'grid250_mask') == 1; frac = R(st, 'uspvdb_frac'); yr = R(st, 'uspvdb_year'); cls = R(st, 'classes_v0')
    v = mask & (dac >= 0); sh = lambda m: round(float((dac[m & v] == 1).mean()), 3)
    res[st] = {'tracts_DAC_share': round(float(t.dac.mean()), 3), 'land_area_in_DAC': sh(mask), 'solar_2017plus_cells_in_DAC': sh((frac >= 0.5) & (yr >= 2017)),
               'solar_any_year_cells_in_DAC': sh(frac >= 0.5), 'class_solar_ok_in_DAC': sh(cls == 1), 'class_agrivoltaic_in_DAC': sh(cls == 2), 'class_protect_in_DAC': sh(cls == 3)}
json.dump(res, open(OUT / 'equity_overlay.json', 'w'), indent=1); print(json.dumps(res, indent=1))
