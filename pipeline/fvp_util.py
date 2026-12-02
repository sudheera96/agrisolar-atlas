import numpy as np, rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from config import OUT
def grid(st):
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); return g, g.read(1)
def frac_raster(geoms, g, sub=5, step=400):
    """fraction of each 250 m cell covered by geoms (rasterized on sub x sub subcells)"""
    H, W = g.height, g.width; x0, y1 = g.transform.c, g.transform.f; out = np.zeros((H, W), 'float32')
    shapes = [(s, 1) for s in geoms if s is not None and not s.is_empty]
    if not shapes: return out
    for r0 in range(0, H, step):
        r1 = min(H, r0 + step); T = from_origin(x0, y1 - r0 * 250, 250 / sub, 250 / sub)
        f = rasterize(shapes, out_shape=((r1 - r0) * sub, W * sub), transform=T, fill=0, dtype='uint8')
        out[r0:r1] = f.reshape(r1 - r0, sub, W, sub).mean(axis=(1, 3))
    return out
def write(st, name, arrs, bands, mask):
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); prof = g.profile.copy()
    prof.update(count=len(arrs), dtype='float32', nodata=-9999, compress='deflate', predictor=3)
    with rasterio.open(OUT / f'{st}_{name}.tif', 'w', **prof) as d:
        for i, (a, b) in enumerate(zip(arrs, bands)):
            a = a.astype('float32').copy(); a[mask == 0] = -9999; d.write(a, i + 1); d.set_band_description(i + 1, b)
    m = mask == 1
    print(st, name, {b: round(float(np.nanmean(a[m])), 3) for a, b in zip(arrs, bands)})

def hq_farmland(st, variant='primary'):
    """High-quality farmland fraction per 250 m cell.
    CA: FMMP 2022 Prime + Statewide + Unique (variant 'soil': gNATSGO soil classes instead).
    MI: gNATSGO soil farmland class (prime incl. conditional prime + statewide + unique) on land in agricultural use in 2016
        (CDL crop + fallow + hay/pasture >= 0.5), mirroring FMMP, which maps NRCS soil criteria on farmed land.
        variant 'soil': soil class only (no land-use input; fully independent of the model's predictors);
        variant 'crop_proxy': the earlier provisional definition (annual + perennial crop share)."""
    R = lambda n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
    if st == 'CA' and variant != 'soil':
        return R('ca_fmmp', 1) + R('ca_fmmp', 2) + R('ca_fmmp', 3)
    if variant == 'crop_proxy':
        return R('cdl2016_frac', 1) + R('cdl2016_frac', 2)
    soil = np.clip(R('gnatsgo', 1), 0, 1)
    if variant == 'soil' or st == 'CA':
        return soil
    ag = R('cdl2016_frac', 1) + R('cdl2016_frac', 2) + R('cdl2016_frac', 3) + R('cdl2016_frac', 4)
    return np.where(ag >= 0.5, soil, 0.0).astype('float32')
