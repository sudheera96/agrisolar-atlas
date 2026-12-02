"""Step 2: CDL 30 m -> land-use class counts per 250 m grid cell (resumable; run repeatedly until DONE).
Usage: python 02_cdl_fractions.py ST YEAR [seconds_budget]
Output: processed/{ST}_cdl{YEAR}_frac.tif (one band per class, fraction 0-1) """
import sys, time, json, numpy as np, rasterio
from rasterio.windows import Window
import os
from pathlib import Path
from config import RAW, OUT
TMP = Path(os.environ.get('FVP_TMP', os.path.expanduser('~/fvp_tmp'))); TMP.mkdir(exist_ok=True)
ST, YEAR = sys.argv[1], int(sys.argv[2]); BUDGET = float(sys.argv[3]) if len(sys.argv) > 3 else 150
FIPS = {'CA': '06', 'MI': '26'}[ST]
CLASSES = ['annual_crop', 'perennial_crop', 'fallow_idle', 'hay_pasture', 'grass_shrub', 'forest', 'developed', 'water_wetland', 'barren', 'other']
lut = np.full(256, 9, 'uint8')
crop = list(range(1, 61)) + list(range(66, 78)) + list(range(204, 255))
perennial = list(range(66, 78)) + [204, 210, 211, 212, 215, 217, 218, 219, 220, 223]
for c in crop: lut[c] = 0
for c in perennial: lut[c] = 1
lut[61] = 2; lut[[36, 37, 176]] = 3; lut[[152, 64, 65]] = 4; lut[[63, 141, 142, 143]] = 5
lut[[82, 121, 122, 123, 124]] = 6; lut[[83, 87, 111, 112, 190, 195]] = 7; lut[[131]] = 8; lut[0] = 255
g = rasterio.open(OUT / f'{ST}_grid250_mask.tif'); H, W = g.height, g.width; gx0, gy1 = g.transform.c, g.transform.f
C = len(CLASSES); acc_p = TMP / f'_tmp_{ST}_cdl{YEAR}_counts.npy'; st_p = TMP / f'_tmp_{ST}_cdl{YEAR}_state.json'
acc = np.load(acc_p, mmap_mode='r+') if acc_p.exists() else np.lib.format.open_memmap(acc_p, 'w+', 'uint16', (C, H, W))
state = json.load(open(st_p)) if st_p.exists() else {'row': 0}
src = rasterio.open(RAW / 'farmland' / f'CDL_{YEAR}_{FIPS}.tif'); sx0, sy1, sr = src.transform.c, src.transform.f, src.transform.a
t0 = time.time(); step = 1000
while state['row'] < src.height and time.time() - t0 < BUDGET:
    r0 = state['row']; n = min(step, src.height - r0)
    a = src.read(1, window=Window(0, r0, src.width, n))
    cls = lut[a]
    yc = sy1 - (r0 + np.arange(n) + 0.5) * sr; xc = sx0 + (np.arange(src.width) + 0.5) * sr
    gr = np.floor((gy1 - yc) / 250).astype(np.int64); gc = np.floor((xc - gx0) / 250).astype(np.int64)
    R = np.broadcast_to(gr[:, None], a.shape); Cc = np.broadcast_to(gc[None, :], a.shape)
    ok = (cls != 255) & (R >= 0) & (R < H) & (Cc >= 0) & (Cc < W)
    rr, cc, kk = R[ok], Cc[ok], cls[ok].astype(np.int64)
    rmin = rr.min() if rr.size else 0; rmax = rr.max() + 1 if rr.size else 0
    if rr.size:
        idx = (kk * (rmax - rmin) + (rr - rmin)) * W + cc
        cnt = np.bincount(idx, minlength=C * (rmax - rmin) * W).reshape(C, rmax - rmin, W)
        acc[:, rmin:rmax, :] += cnt.astype('uint16')
    state['row'] = r0 + n; json.dump(state, open(st_p, 'w')); acc.flush()
if state['row'] >= src.height:
    tot = acc.sum(axis=0).astype('float32'); frac = np.where(tot > 0, acc / np.maximum(tot, 1), -1).astype('float32')
    mask = g.read(1); frac[:, mask == 0] = -1
    prof = g.profile.copy(); prof.update(count=C, dtype='float32', nodata=-1, compress='deflate', predictor=3)
    with rasterio.open(OUT / f'{ST}_cdl{YEAR}_frac.tif', 'w', **prof) as d:
        d.write(frac);  [d.set_band_description(i + 1, n) for i, n in enumerate(CLASSES)]
    m = mask == 1
    v = m & (tot > 0)
    print('DONE', ST, YEAR, {n: round(float(frac[i][v].mean()), 4) for i, n in enumerate(CLASSES)})
    del acc; acc_p.unlink(); st_p.unlink()
else:
    print('PARTIAL', ST, YEAR, f"row {state['row']}/{src.height}")
