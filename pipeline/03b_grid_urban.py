import sys, numpy as np, geopandas as gpd
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt as edt
from config import RAW
from fvp_util import grid, write, frac_raster
sub = gpd.read_file(RAW / 'grid' / 'HIFLD_Substations_CA_MI_2021ver.geojson').to_crs(5070)
sub = sub[sub.STATUS.fillna('').str.upper().str.contains('SERVICE')]
uac = gpd.read_file(f"zip://{RAW}/boundaries/tl_2024_us_uac20.zip").to_crs(5070)
def dist_km(geoms, g):
    r = rasterize([(x, 1) for x in geoms], out_shape=(g.height, g.width), transform=g.transform, fill=0, dtype='uint8', all_touched=True)
    return (edt(r == 0) * 0.25).astype('float32') if r.any() else np.full((g.height, g.width), np.nan, 'float32')
for st in sys.argv[1:]:
    g, mask = grid(st)
    ln = gpd.read_file(RAW / 'grid' / f'HIFLD_TransmissionLines_{st}bbox_Dec2021.geojson').to_crs(5070)
    ln = ln[~ln.STATUS.fillna('').str.upper().str.contains('NOT|INACTIVE|PROPOSED|UNDER CONST')]
    s = sub[sub.STATE == st]
    v = ln.VOLTAGE.where(ln.VOLTAGE > 0)
    arrs = [dist_km(s.geometry, g), dist_km(s[s.MAX_VOLT >= 115].geometry, g), dist_km(ln.geometry, g), dist_km(ln[v >= 230].geometry, g)]
    write(st, 'gridinfra', arrs, ['d_sub_km', 'd_sub115_km', 'd_line_km', 'd_line230_km'], mask)
    xb = g.bounds; u = uac.cx[xb.left:xb.right, xb.bottom:xb.top]
    uf = frac_raster(u.geometry, g, sub=5)
    write(st, 'urban', [uf, (edt(uf < 0.5) * 0.25).astype('float32')], ['urban_frac', 'd_urban_km'], mask)
    print(st, 'substations', len(s), 'lines', len(ln))
