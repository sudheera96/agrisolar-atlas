"""Step 1: 250 m analysis grid (EPSG:5070) for CA and MI, state mask, USPVDB solar fraction per cell.
Outputs: Data/processed/{ST}_grid250_mask.tif, {ST}_uspvdb_frac.tif, {ST}_uspvdb_year.tif"""
import numpy as np, geopandas as gpd, rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from config import RAW, OUT
RES = 250
states = gpd.read_file(f"zip://{RAW}/boundaries/cb_2024_us_state_500k.zip").to_crs(5070)
pv = gpd.read_file(f"zip://{RAW}/labels/uspvdbSHP.zip").to_crs(5070)
for st, fips in [('MI', '26'), ('CA', '06')]:
    geom = states[states.STATEFP == fips].geometry.iloc[0]
    x0, y0, x1, y1 = geom.bounds
    x0, y0 = np.floor(x0 / RES) * RES, np.floor(y0 / RES) * RES
    x1, y1 = np.ceil(x1 / RES) * RES, np.ceil(y1 / RES) * RES
    W, H = int((x1 - x0) / RES), int((y1 - y0) / RES)
    T = from_origin(x0, y1, RES, RES)
    prof = dict(driver='GTiff', width=W, height=H, count=1, crs='EPSG:5070', transform=T, compress='deflate', tiled=True)
    mask = rasterize([(geom, 1)], out_shape=(H, W), transform=T, fill=0, dtype='uint8')
    with rasterio.open(OUT / f'{st}_grid250_mask.tif', 'w', dtype='uint8', nodata=0, **prof) as d: d.write(mask, 1)
    # solar fraction: rasterize at 25 m (10x10 subcells) then average
    s = pv[pv.p_state == st]
    sub = 10; Ts = from_origin(x0, y1, RES / sub, RES / sub)
    frac = np.zeros((H, W), 'float32'); year = np.zeros((H, W), 'int16')
    step = 200  # rows of coarse cells per chunk to keep memory low
    for r0 in range(0, H, step):
        r1 = min(H, r0 + step)
        Tc = from_origin(x0, y1 - r0 * RES, RES / sub, RES / sub)
        fine = rasterize([(g, 1) for g in s.geometry], out_shape=((r1 - r0) * sub, W * sub), transform=Tc, fill=0, dtype='uint8')
        frac[r0:r1] = fine.reshape(r1 - r0, sub, W, sub).mean(axis=(1, 3))
        yr = rasterize([(g, int(y)) for g, y in zip(s.geometry, s.p_year.fillna(0))], out_shape=((r1 - r0) * sub, W * sub), transform=Tc, fill=0, dtype='int16')
        year[r0:r1] = yr.reshape(r1 - r0, sub, W, sub).max(axis=(1, 3))
    frac[mask == 0] = -1
    with rasterio.open(OUT / f'{st}_uspvdb_frac.tif', 'w', dtype='float32', nodata=-1, **prof) as d: d.write(frac, 1)
    with rasterio.open(OUT / f'{st}_uspvdb_year.tif', 'w', dtype='int16', nodata=0, **prof) as d: d.write(year, 1)
    n_cells = int(mask.sum()); pos = int(((frac >= 0.5) & (mask == 1)).sum()); anyc = int(((frac > 0) & (mask == 1)).sum())
    print(st, f'grid {W}x{H}, land cells {n_cells:,}, sites {len(s)}, cells >=50% solar {pos:,}, cells any solar {anyc:,}, solar km2 {frac[frac>0].sum()*RES*RES/1e6:.1f}')
