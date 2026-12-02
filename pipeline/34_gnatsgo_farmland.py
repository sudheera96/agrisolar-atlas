"""Farmland quality from the official NRCS soil survey (gNATSGO, Oct 2026 release), both states.
part=table ST: map-unit farmland class (mapunit.farmlndcl) and NCCPI v3 (component-weighted mean of cointerp.interphr,
               mrulename 'NCCPI - National Commodity Crop Productivity Index (Ver 3.0)', ruledepth 0) -> Data/processed/gnatsgo_mu_{ST}.csv
part=grid ST:  map-unit raster (10 m, EPSG:5070) read at 40 m via overviews, aggregated to the 250 m grid -> {ST}_gnatsgo.tif
  bands: hq_frac (prime incl. conditional prime + statewide + unique importance), prime_all_frac ("All areas are prime farmland" only),
         nccpi (area-weighted mean, 0-1), soil_valid_frac
High-quality definition mirrors California FMMP (Prime + Statewide + Unique), which is itself based on NRCS soil criteria;
"Farmland of local importance" is excluded, as FMMP Local is."""
import sys, sqlite3, numpy as np, pandas as pd, rasterio
from rasterio.windows import Window
from config import RAW, OUT
from fvp_util import grid, write
part, st = sys.argv[1], sys.argv[2]
G = RAW / f'farmland/gNATSGO_{st}'
if part == 'table':
    c = sqlite3.connect(G / f'gNATSGO_{st}.gpkg')
    mu = pd.read_sql('select mukey, farmlndcl from mapunit', c)
    comp = pd.read_sql('select mukey, cokey, comppct_r from component', c)
    nc = pd.read_sql("select cokey, interphr from cointerp where mrulename = 'NCCPI - National Commodity Crop Productivity Index (Ver 3.0)' and ruledepth = 0", c)
    x = comp.merge(nc, on='cokey', how='inner').dropna(subset=['interphr', 'comppct_r'])
    x['w'] = x.comppct_r * x.interphr
    n = x.groupby('mukey').agg(w=('w', 'sum'), p=('comppct_r', 'sum')); n['nccpi'] = n.w / n.p
    f = mu.farmlndcl.fillna('').str.lower()
    mu['cls'] = np.select([f.eq('all areas are prime farmland'), f.str.startswith('prime farmland'), f.str.contains('statewide'), f.str.contains('unique'), f.str.contains('local')], [1, 2, 3, 4, 5], 0)
    mu = mu.merge(n[['nccpi']], left_on='mukey', right_index=True, how='left')
    mu[['mukey', 'cls', 'nccpi', 'farmlndcl']].to_csv(OUT / f'gnatsgo_mu_{st}.csv', index=False)
    print(st, len(mu), mu.cls.value_counts().to_dict(), 'nccpi non-null', int(mu.nccpi.notna().sum()))
else:
    mu = pd.read_csv(OUT / f'gnatsgo_mu_{st}.csv').sort_values('mukey'); keys = mu.mukey.values.astype(np.int64)
    hq = np.isin(mu.cls.values, [1, 2, 3, 4]); pa = mu.cls.values == 1; nv = mu.nccpi.values
    g, mask = grid(st); H, W = mask.shape; gx0, gy1 = g.transform.c, g.transform.f
    src = rasterio.open(G / f'muraster_10m_{st}.tif'); D = 4; res = src.res[0] * D
    cnt = np.zeros(H * W, np.int64); chq = np.zeros(H * W, np.int64); cpa = np.zeros(H * W, np.int64); snc = np.zeros(H * W); knc = np.zeros(H * W, np.int64)
    step = 4000
    for r0 in range(0, src.height, step):
        n = min(step, src.height - r0); oh, ow = int(np.ceil(n / D)), int(np.ceil(src.width / D))
        a = src.read(1, window=Window(0, r0, src.width, n), out_shape=(oh, ow)).astype(np.int64)
        yc = src.transform.f - (r0 + (np.arange(oh) + 0.5) * D) * src.res[1]; xc = src.transform.c + (np.arange(ow) + 0.5) * res
        gr = np.floor((gy1 - yc) / 250).astype(np.int64); gc = np.floor((xc - gx0) / 250).astype(np.int64)
        R = np.broadcast_to(gr[:, None], a.shape); C = np.broadcast_to(gc[None, :], a.shape)
        ok = (a > 0) & (R >= 0) & (R < H) & (C >= 0) & (C < W)
        if not ok.any(): continue
        av = a[ok]; idx = np.searchsorted(keys, av); idx = np.clip(idx, 0, len(keys) - 1); found = keys[idx] == av
        cell = (R[ok] * W + C[ok])[found]; idx = idx[found]
        cnt += np.bincount(cell, minlength=H * W); chq += np.bincount(cell, weights=hq[idx], minlength=H * W).astype(np.int64)
        cpa += np.bincount(cell, weights=pa[idx], minlength=H * W).astype(np.int64)
        v = nv[idx]; okn = np.isfinite(v); snc += np.bincount(cell[okn], weights=v[okn], minlength=H * W); knc += np.bincount(cell[okn], minlength=H * W)
    full = (250 / res) ** 2
    with np.errstate(invalid='ignore', divide='ignore'):
        hqf = np.where(cnt > 0, chq / cnt, np.nan); paf = np.where(cnt > 0, cpa / cnt, np.nan); ncm = np.where(knc > 0, snc / knc, np.nan); vf = np.minimum(cnt / full, 1)
    arrs = [x.reshape(H, W).astype('float32') for x in (hqf, paf, ncm, vf)]
    write(st, 'gnatsgo', arrs, ['hq_frac', 'prime_all_frac', 'nccpi', 'soil_valid_frac'], mask)
    m = mask == 1; print(st, 'cells with soil data', round(float(np.mean(vf.reshape(H, W)[m] > 0.5)), 3), 'mean hq', round(float(np.nanmean(arrs[0][m])), 3), 'mean nccpi', round(float(np.nanmean(arrs[2][m])), 3))
