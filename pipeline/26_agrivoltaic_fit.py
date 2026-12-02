"""RQ2: which agrivoltaic type fits the land in each decision class (CDL 2025, 30 m pixels).
Fit classes from Laub et al. (2022) shade-response groups + grazing (Andrew et al., 2021) + habitat:
 1 shade-benefit produce (berries, fruity vegetables, fruit)   2 shade-tolerant crops (leafy veg, roots/tubers, C3 cereals)
 3 forage & grazing (hay, alfalfa, pasture/grass)  7 shrub rangeland (CDL 152; grazing possible, not cropland)  4 shade-sensitive crops (corn, soy, dry beans, sorghum, corn/soy double crops)
 5 habitat only (fallow/idle, barren)  6 other ag not in Laub (nuts, cotton, rice, other)  0 non-ag
Decision classes (classes_v0.tif): 1 solar-compatible, 2 agrivoltaic candidate, 3 protect; 0 = rest of state."""
import json, numpy as np, geopandas as gpd, rasterio
from rasterio.windows import Window
from config import RAW, OUT
from fvp_util import frac_raster
FIT = {
 1: [54, 216, 50, 222, 229, 248, 48, 209, 213, 249, 47, 221, 242, 55, 250, 66, 67, 68, 69, 71, 72, 77, 210, 211, 212, 215, 217, 218, 220, 223],
 2: [227, 219, 243, 244, 214, 245, 57, 207, 43, 46, 206, 49, 208, 246, 247, 41, 21, 22, 23, 24, 25, 27, 28, 205, 39, 44],
 3: [36, 37, 58, 59, 60, 176, 224],
 7: [152],
 4: [1, 5, 12, 13, 4, 42, 51, 52, 53, 26, 225, 226, 228, 232, 234, 235, 236, 237, 238, 239, 240, 241, 254, 29, 6, 31, 33, 34, 35, 38],
 5: [61, 131],
 6: [2, 3, 10, 11, 14, 30, 32, 45, 56, 70, 74, 75, 76, 92, 204, 230, 231, 233],
}
lut = np.zeros(256, 'uint8')
for k, v in FIT.items(): lut[v] = k
NAMES = {0: 'non_ag', 1: 'shade_benefit_produce', 2: 'shade_tolerant_crops', 3: 'forage_grazing', 4: 'shade_sensitive_crops', 5: 'habitat_only', 6: 'other_ag', 7: 'shrub_rangeland'}
CLS = {0: 'rest_of_state', 1: 'solar_compatible', 2: 'agrivoltaic_candidate', 3: 'protect'}
res = {}
for st, f in [('MI', '26'), ('CA', '06')]:
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); cls = rasterio.open(OUT / f'{st}_classes_v0.tif').read(1); H, W = cls.shape
    cls = np.where(cls == 255, 0, cls).astype('uint8')
    if st == 'CA':
        co = frac_raster(gpd.read_file(RAW / 'water/CA_CriticallyOverdraftedBasins.geojson').to_crs(5070).geometry, g, sub=3) >= 0.5
    else:
        co = np.zeros((H, W), bool)
    gx0, gy1 = g.transform.c, g.transform.f
    src = rasterio.open(RAW / f'farmland/CDL_2025_{f}.tif'); sx0, sy1, sr = src.transform.c, src.transform.f, src.transform.a
    acc = np.zeros((2, 4, 8), np.int64)   # overdraft(0/1) x decision class x fit class
    for r0 in range(0, src.height, 1500):
        n = min(1500, src.height - r0); a = src.read(1, window=Window(0, r0, src.width, n)); k = lut[a]
        yc = sy1 - (r0 + np.arange(n) + 0.5) * sr; xc = sx0 + (np.arange(src.width) + 0.5) * sr
        gr = np.floor((gy1 - yc) / 250).astype(int); gc = np.floor((xc - gx0) / 250).astype(int)
        R = np.broadcast_to(gr[:, None], a.shape); C = np.broadcast_to(gc[None, :], a.shape)
        ok = (a > 0) & (R >= 0) & (R < H) & (C >= 0) & (C < W)
        rr, cc = R[ok], C[ok]
        np.add.at(acc, (co[rr, cc].astype(int), cls[rr, cc], k[ok]), 1)
    ac = acc * 900 / 4046.86
    out = {}
    for i in range(4):
        tot = ac[:, i, :].sum(0); ag = tot[1:].sum()
        out[CLS[i]] = {NAMES[j]: round(float(tot[j])) for j in range(8)}
        out[CLS[i]]['ag_acres'] = round(float(ag))
        out[CLS[i]]['share_of_ag'] = {NAMES[j]: round(float(tot[j] / ag), 3) for j in range(1, 8)} if ag > 0 else {}
    if st == 'CA':
        od = {}
        for i in range(1, 4):
            t = ac[1, i, :]; ag = t[1:].sum()
            od[CLS[i]] = {'ag_acres': round(float(ag)), **{NAMES[j]: round(float(t[j])) for j in range(1, 8)}}
        out['in_critically_overdrafted_basins'] = od
    res[st] = out
json.dump(res, open(OUT / 'agrivoltaic_fit.json', 'w'), indent=1); print(json.dumps(res, indent=1))
