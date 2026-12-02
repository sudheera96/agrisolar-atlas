import sys, numpy as np, rasterio
from rasterio.warp import reproject, Resampling
from config import RAW
from fvp_util import grid, write
GSA = f"/vsizip/{RAW}/solar_resource/USA_GISdata_LTAy_AvgDailyTotals_GlobalSolarAtlas-v2_GEOTIFF.zip/USA_GISdata_LTAy_AvgDailyTotals_GlobalSolarAtlas-v2_GEOTIFF/western-hemisphere"
for st in sys.argv[1:]:
    g, mask = grid(st); arrs = []
    for v in ['GHI', 'PVOUT', 'TEMP']:
        with rasterio.open(f'{GSA}/{v}.tif') as s:
            d = np.full((g.height, g.width), np.nan, 'float32')
            reproject(rasterio.band(s, 1), d, dst_transform=g.transform, dst_crs=g.crs, resampling=Resampling.bilinear, dst_nodata=np.nan)
            arrs.append(d)
    write(st, 'solar', arrs, ['ghi_kwh_m2_day', 'pvout_kwh_kwp_day', 'temp_c'], mask)
    with rasterio.open(RAW / 'terrain' / f'DEM_3DEP_100m_{st}_mosaic_EPSG5070.tif') as s:
        z = s.read(1).astype('float32'); z[z == -32768] = np.nan
        gy, gx = np.gradient(z, 100.0); slope = np.degrees(np.arctan(np.hypot(gx, gy))); del gy, gx
        el, sl = [np.full((g.height, g.width), np.nan, 'float32') for _ in range(2)]
        for src, dst in [(z, el), (slope, sl)]:
            reproject(src, dst, src_transform=s.transform, src_crs=s.crs, dst_transform=g.transform, dst_crs=g.crs, resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)
    write(st, 'terrain', [el, sl], ['elev_m', 'slope_deg'], mask)
