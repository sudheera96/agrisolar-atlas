"""AgriSolar API data: per-county summaries (250 m) and a 1 km county-index layer, both states.
County: land acres; at-risk / savable / safe acres (top-5% classes); solar built 2017+ acres (>=50% cover cells);
mean full-model and crop-blind pressure percentile; LBNL queue (active, withdrawn, operational MW); tract data coverage score
and adult diabetes prevalence (population-weighted, from rq5_tract_coverage.csv); CA share in critically overdrafted basins."""
import json, zlib, base64, numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from config import RAW, OUT
from fvp_util import frac_raster
AC = 250 * 250 / 4046.86
co_all = gpd.read_file(f"zip://{RAW}/boundaries/cb_2024_us_county_500k.zip")
q = pd.read_csv(RAW / 'queue/LBNL_QueuedUp2026_CA_MI_solar_by_county.csv'); q['fips'] = q.fips.astype(str).str.zfill(5)
tc = pd.read_csv(OUT / 'rq5_tract_coverage.csv', dtype={'GEOID': str}); tc['fips'] = tc.GEOID.str[:5]
p2 = pd.read_csv(__import__('os').path.join(__import__('os').environ.get('FVP_P2', 'data/p2'), 'clean/tracts_ca_mi_with_lram.csv'), dtype={'GEOID': str})[['GEOID', 'POP2020']]
tc = tc.merge(p2, on='GEOID', how='left'); tc['POP2020'] = tc.POP2020.fillna(0).clip(lower=1)
wavg = lambda d, c: float(np.average(d[c], weights=d.POP2020)) if len(d) else None
out = {}
for st, f in [('CA', '06'), ('MI', '26')]:
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); mask = g.read(1) == 1
    co = co_all[co_all.STATEFP == f].to_crs(5070).reset_index(drop=True)
    cid = rasterize([(geom, i + 1) for i, geom in enumerate(co.geometry)], out_shape=mask.shape, transform=g.transform, fill=0, dtype='int32')
    cid = np.where(mask, cid, 0)
    R = lambda n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b)
    cls = R('classes_v0'); cls = np.where(cls == 255, 0, cls)
    frac, yr = R('uspvdb_frac'), R('uspvdb_year'); solar = (frac >= 0.5) & (yr >= 2017)
    def pct(a):
        a = a.astype(np.float32); ok = mask & (a >= 0); qv = np.sort(a[ok]); p = np.full(a.shape, np.nan, np.float32); p[ok] = np.searchsorted(qv, a[ok]) / len(qv) * 100; return p
    pf, pb = pct(R('suitability_raw')), pct(R('suitability_cropblind'))
    od = frac_raster(gpd.read_file(RAW / 'water/CA_CriticallyOverdraftedBasins.geojson').to_crs(5070).geometry, g, sub=2) >= 0.5 if st == 'CA' else np.zeros(mask.shape, bool)
    n = len(co) + 1; cnt = lambda m: np.bincount(cid[m & (cid > 0)], minlength=n)
    land = cnt(mask); c1, c2, c3 = cnt(cls == 1), cnt(cls == 2), cnt(cls == 3); so = cnt(solar); odc = cnt(od & mask)
    def meanp(p):
        ok = (cid > 0) & np.isfinite(p); s = np.bincount(cid[ok], weights=p[ok], minlength=n); k = np.bincount(cid[ok], minlength=n); return np.where(k > 0, s / np.maximum(k, 1), np.nan)
    mf, mb = meanp(pf), meanp(pb)
    rows = []
    for i, r in co.iterrows():
        k = i + 1; fips = r.GEOID; qq = q[q.fips == fips]; tt = tc[tc.fips == fips]
        rows.append({'fips': fips, 'county': r.NAME, 'land_acres': round(land[k] * AC), 'at_risk_acres': round(c3[k] * AC), 'savable_acres': round(c2[k] * AC),
                     'safe_acres': round(c1[k] * AC), 'solar_built_2017_2023_acres': round(so[k] * AC),
                     'mean_pressure_pct': None if np.isnan(mf[k]) else round(float(mf[k]), 1), 'mean_physical_pct': None if np.isnan(mb[k]) else round(float(mb[k]), 1),
                     'overdrafted_share_of_land': round(float(odc[k] / max(land[k], 1)), 3) if st == 'CA' else None,
                     'queue_active_mw': int(qq.active_mw.sum()), 'queue_withdrawn_mw': int(qq.wd_mw.sum()), 'queue_operational_mw': int(qq.op_mw.sum()), 'queue_requests': int(qq.n.sum()),
                     'tracts': int(len(tt)), 'data_coverage_score': None if tt.empty else round(wavg(tt, 'score'), 3),
                     'adult_diabetes_pct': None if tt.empty else round(wavg(tt, 'diab'), 1)})
    out[st] = sorted(rows, key=lambda x: -x['at_risk_acres'])
    # 1 km county index (mode of 4x4 block, 0 = none)
    B = 4; H, W = cid.shape; h, w = H // B, W // B; blk = cid[:h * B, :w * B].reshape(h, B, w, B).transpose(0, 2, 1, 3).reshape(h, w, 16)
    mode = np.zeros((h, w), np.uint8)
    for j in range(1, n): pass
    cnts = np.stack([(blk == j).sum(-1) for j in range(n)], -1); cnts[..., 0] = 0; mode = np.where(cnts.max(-1) > 0, cnts.argmax(-1), 0).astype(np.uint8)
    lay = json.load(open(OUT / f'atlas_layers_{st}.json')); assert lay['h'] == h and lay['w'] == w
    lay['layers']['county'] = base64.b64encode(zlib.compress(mode.tobytes(), 9)).decode(); lay['county_fips'] = [None] + list(co.GEOID); lay['county_names'] = [None] + list(co.NAME)
    json.dump(lay, open(OUT / f'api_layers_{st}.json', 'w'))
json.dump(out, open(OUT / 'api_counties.json', 'w'), indent=0)
for st in out: print(st, len(out[st]), out[st][:2])
