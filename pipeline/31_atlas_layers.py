"""AgriSolar Atlas v0.1 data: 1 km layers (4x4 blocks of the 250 m grid) for a self-contained web map.
Per 1 km cell: land mask; class (max over block: 3 at risk > 2 savable > 1 safe); full-model pressure percentile (block max, among
non-excluded land); crop-blind percentile; dominant agrivoltaic-fit group of farmland (CDL 2025, 30 m); CA critically overdrafted flag.
Output: atlas_layers_{ST}.json with zlib-compressed base64 uint8 arrays."""
import sys, json, zlib, base64, numpy as np, rasterio, geopandas as gpd
from rasterio.windows import Window
from config import RAW, OUT
from fvp_util import frac_raster
st = sys.argv[1]; f = {'CA': '06', 'MI': '26'}[st]; B = 4
R = lambda n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); mask = g.read(1) == 1; H, W = mask.shape
h, w = H // B, W // B; blk = lambda a: a[:h * B, :w * B].reshape(h, B, w, B)
land = blk(mask).any(axis=(1, 3))
cls = R('classes_v0'); cls = np.where(cls == 255, 0, cls); cls1 = blk(cls).max(axis=(1, 3))
def pct(a):
    a = a.astype(np.float32); v = a[mask & (a >= 0)]; q = np.sort(v)
    p = np.full(a.shape, np.nan, np.float32); ok = mask & (a >= 0); p[ok] = np.searchsorted(q, a[ok]) / len(q) * 100
    pb = blk(np.nan_to_num(p, nan=-1)).max(axis=(1, 3)); return np.where(pb < 0, 255, np.clip(pb, 0, 100)).astype(np.uint8)
pfull, pblind = pct(R('suitability_raw')), pct(R('suitability_cropblind'))
# dominant fit group from CDL 2025 30 m
FIT = {1: [54, 216, 50, 222, 229, 248, 48, 209, 213, 249, 47, 221, 242, 55, 250, 66, 67, 68, 69, 71, 72, 77, 210, 211, 212, 215, 217, 218, 220, 223],
 2: [227, 219, 243, 244, 214, 245, 57, 207, 43, 46, 206, 49, 208, 246, 247, 41, 21, 22, 23, 24, 25, 27, 28, 205, 39, 44],
 3: [36, 37, 58, 59, 60, 176, 224], 4: [1, 5, 12, 13, 4, 42, 51, 52, 53, 26, 225, 226, 228, 232, 234, 235, 236, 237, 238, 239, 240, 241, 254, 29, 6, 31, 33, 34, 35, 38],
 5: [61], 6: [2, 3, 10, 11, 14, 30, 32, 45, 56, 70, 74, 75, 76, 92, 204, 230, 231, 233], 7: [152]}
lut = np.zeros(256, 'uint8')
for k, v in FIT.items(): lut[v] = k
src = rasterio.open(RAW / f'farmland/CDL_2025_{f}.tif'); sx0, sy1, sr = src.transform.c, src.transform.f, src.transform.a
gx0, gy1 = g.transform.c, g.transform.f; acc = np.zeros((8, h, w), np.int32)
for r0 in range(0, src.height, 1500):
    n = min(1500, src.height - r0); a = src.read(1, window=Window(0, r0, src.width, n)); k = lut[a]
    yc = sy1 - (r0 + np.arange(n) + 0.5) * sr; xc = sx0 + (np.arange(src.width) + 0.5) * sr
    gr = np.floor((gy1 - yc) / (250 * B)).astype(int); gc = np.floor((xc - gx0) / (250 * B)).astype(int)
    R2 = np.broadcast_to(gr[:, None], a.shape); C2 = np.broadcast_to(gc[None, :], a.shape)
    ok = (k > 0) & (R2 >= 0) & (R2 < h) & (C2 >= 0) & (C2 < w)
    np.add.at(acc, (k[ok], R2[ok], C2[ok]), 1)
tot = acc[1:].sum(0); fit = np.where(tot >= 0.25 * 16 * (250 / 30) ** 2 * 0.25, acc[1:].argmax(0) + 1, 0).astype(np.uint8)  # dominant group if farmland >= ~6% of cell
if st == 'CA':
    co = frac_raster(gpd.read_file(RAW / 'water/CA_CriticallyOverdraftedBasins.geojson').to_crs(5070).geometry, g, sub=2) >= 0.5
    od = blk(co).mean(axis=(1, 3)) >= 0.5
else: od = np.zeros((h, w), bool)
enc = lambda a: base64.b64encode(zlib.compress(np.ascontiguousarray(a, np.uint8).tobytes(), 9)).decode()
out = {'state': st, 'h': int(h), 'w': int(w), 'cell_m': 1000, 'x0': gx0, 'y1': gy1, 'crs': 'EPSG:5070',
       'layers': {'land': enc(land), 'cls': enc(np.where(land, cls1, 0)), 'pfull': enc(np.where(land, pfull, 255)), 'pblind': enc(np.where(land, pblind, 255)),
                  'fit': enc(np.where(land, fit, 0)), 'od': enc(od & land)}}
json.dump(out, open(OUT / f'atlas_layers_{st}.json', 'w')); print(st, h, w, {k: len(v) for k, v in out['layers'].items()})
