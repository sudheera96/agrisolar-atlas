"""Fruit, vegetable and nut land (CDL 2025, 30 m) inside the top-5% decision classes, and statewide, per state.
Classes (classes_v0.tif): 1 solar-compatible, 2 agrivoltaic candidate, 3 protect."""
import sys, json, time, numpy as np, rasterio
from rasterio.windows import Window
from config import RAW, OUT
FRUITVEG = [12, 43, 47, 48, 49, 50, 53, 54, 55, 57, 206, 207, 208, 209, 213, 214, 216, 219, 221, 222, 227, 229, 242, 243, 244, 245, 246, 247, 248, 249, 250,  # vegetables & berries
            66, 67, 68, 69, 71, 72, 77, 210, 211, 212, 215, 217, 218, 220, 223]   # fruit
NUTS = [74, 75, 76, 204]
lut = np.zeros(256, 'uint8'); lut[FRUITVEG] = 1; lut[NUTS] = 2
res = {}
for st, f in [('MI', '26'), ('CA', '06')]:
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); cls = rasterio.open(OUT / f'{st}_classes_v0.tif').read(1); H, W = cls.shape
    gx0, gy1 = g.transform.c, g.transform.f
    src = rasterio.open(RAW / f'farmland/CDL_2025_{f}.tif'); sx0, sy1, sr = src.transform.c, src.transform.f, src.transform.a
    acc = np.zeros((4, 3), np.int64)   # class 0..3 x (other, fruitveg, nuts)
    for r0 in range(0, src.height, 1500):
        n = min(1500, src.height - r0); a = src.read(1, window=Window(0, r0, src.width, n)); k = lut[a]
        yc = sy1 - (r0 + np.arange(n) + 0.5) * sr; xc = sx0 + (np.arange(src.width) + 0.5) * sr
        gr = np.floor((gy1 - yc) / 250).astype(int); gc = np.floor((xc - gx0) / 250).astype(int)
        R = np.broadcast_to(gr[:, None], a.shape); C = np.broadcast_to(gc[None, :], a.shape)
        ok = (a > 0) & (R >= 0) & (R < H) & (C >= 0) & (C < W)
        c = cls[R[ok], C[ok]]; c = np.where(c == 255, 0, c)
        np.add.at(acc, (c, k[ok]), 1)
    ac = acc * 900 / 4046.86
    names = {0: 'rest_of_state', 1: 'solar_compatible', 2: 'agrivoltaic_candidate', 3: 'protect'}
    res[st] = {names[i]: {'fruit_veg_acres': round(float(ac[i, 1])), 'nut_acres': round(float(ac[i, 2]))} for i in range(4)}
    res[st]['statewide'] = {'fruit_veg_acres': round(float(ac[:, 1].sum())), 'nut_acres': round(float(ac[:, 2].sum()))}
    res[st]['share_of_state_fruitveg_in_top5'] = round(float(ac[1:, 1].sum() / ac[:, 1].sum()), 3)
    res[st]['share_of_state_nuts_in_top5'] = round(float(ac[1:, 2].sum() / max(ac[:, 2].sum(), 1)), 3)
json.dump(res, open(OUT / 'produce_in_classes.json', 'w'), indent=1); print(json.dumps(res, indent=1))
