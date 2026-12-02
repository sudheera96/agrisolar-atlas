"""Exact crops replaced: CDL 2016 pixel counts inside USPVDB array polygons built 2017+ (30 m pixels, acres)."""
import json, numpy as np, geopandas as gpd, rasterio, rasterio.mask
from config import RAW, OUT
NAMES = {1:'Corn',2:'Cotton',3:'Rice',4:'Sorghum',5:'Soybeans',6:'Sunflower',21:'Barley',22:'Durum wheat',23:'Spring wheat',24:'Winter wheat',26:'Dbl crop WinWht/Soy',27:'Rye',28:'Oats',36:'Alfalfa',37:'Other hay',42:'Dry beans',43:'Potatoes',49:'Onions',53:'Peas',54:'Tomatoes',61:'Fallow/idle cropland',66:'Cherries',67:'Peaches',68:'Apples',69:'Grapes',72:'Citrus',74:'Pecans',75:'Almonds',76:'Walnuts',77:'Pears',204:'Pistachios',211:'Olives',212:'Oranges',225:'Dbl crop WinWht/Corn',236:'Dbl crop WinWht/Sorghum',176:'Grassland/pasture',152:'Shrubland',121:'Developed open',122:'Developed low',131:'Barren',141:'Deciduous forest',142:'Evergreen forest',190:'Woody wetlands',195:'Herbaceous wetlands',111:'Open water',59:'Sod/grass seed',58:'Clover/wildflowers',44:'Other crops',47:'Misc vegs & fruits',205:'Triticale',229:'Pumpkins',12:'Sweet corn',13:'Pop/orn corn',214:'Broccoli',227:'Lettuce',208:'Garlic',221:'Strawberries',217:'Pomegranates',218:'Nectarines',220:'Plums',33:'Safflower',41:'Sugarbeets',31:'Canola'}
pv = gpd.read_file(f"zip://{RAW}/labels/uspvdbSHP.zip"); pv = pv[pv.p_year >= 2017]
res = {}
for st, f in [('MI', '26'), ('CA', '06')]:
    src = rasterio.open(RAW / f'farmland/CDL_2016_{f}.tif'); s = pv[pv.p_state == st].to_crs(src.crs)
    h = np.zeros(256, np.int64)
    for geom in s.geometry:
        try:
            a, _ = rasterio.mask.mask(src, [geom], crop=True, nodata=0, filled=True); h += np.bincount(a.ravel(), minlength=256)
        except ValueError: pass
    h[0] = 0; ac = h * 900 / 4046.86; tot = ac.sum()
    top = {NAMES.get(i, f'code{i}'): round(float(ac[i])) for i in np.argsort(-ac)[:20] if ac[i] > 0}
    res[st] = {'sites_2017plus': int(len(s)), 'total_array_acres': round(float(tot)), 'top_classes_acres': top}
json.dump(res, open(OUT / 'crops_under_solar_2016.json', 'w'), indent=1); print(json.dumps(res, indent=1))
