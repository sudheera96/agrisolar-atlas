"""CA: do fallowed land, existing solar, and v0 classes sit in SGMA high/medium-priority or critically overdrafted basins?"""
import json, numpy as np, geopandas as gpd, rasterio
from rasterio.features import rasterize
from config import RAW, OUT
from fvp_util import frac_raster
g = rasterio.open(OUT / 'CA_grid250_mask.tif'); R = lambda n, b=1: rasterio.open(OUT / f'CA_{n}.tif').read(b)
b = gpd.read_file(RAW / 'water/CA_SGMA2019_BasinPrioritization.geojson').to_crs(5070); pcol = [c for c in b.columns if c.endswith('.Priority')][0]
hm = frac_raster(b[b[pcol].isin(['High', 'Medium'])].geometry, g, sub=3) >= 0.5
co = frac_raster(gpd.read_file(RAW / 'water/CA_CriticallyOverdraftedBasins.geojson').to_crs(5070).geometry, g, sub=3) >= 0.5
mask = R('grid250_mask') == 1; frac = R('uspvdb_frac'); yr = R('uspvdb_year'); cls = R('classes_v0'); fallow = R('cdl2016_frac', 3); crop = R('cdl2016_frac', 1) + R('cdl2016_frac', 2)
sh = lambda m, w: round(float(w[m].mean()), 3)
res = {}
for nm, w in [('SGMA_high_medium', hm), ('critically_overdrafted', co)]:
    res[nm] = {'state_land': sh(mask, w), 'cropland_cells(crop>=0.5)': sh(mask & (crop >= 0.5), w), 'fallow_cells(fallow>=0.5)': sh(mask & (fallow >= 0.5), w),
               'solar_2017plus': sh((frac >= 0.5) & (yr >= 2017), w), 'class_solar_ok': sh(cls == 1, w), 'class_agrivoltaic': sh(cls == 2, w), 'class_protect': sh(cls == 3, w)}
json.dump(res, open(OUT / 'ca_water_overlay.json', 'w'), indent=1); print(json.dumps(res, indent=1))
