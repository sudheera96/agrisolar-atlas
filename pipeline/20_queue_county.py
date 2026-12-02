"""Interconnection-queue pressure and withdrawals by county (LBNL Queued Up 2026, data through 2025) vs county land attributes.
Spearman correlations (descriptive, county-level; n small)."""
import json, numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from scipy.stats import spearmanr
from config import RAW, OUT
q = pd.read_csv(RAW / 'queue/LBNL_QueuedUp2026_CA_MI_solar_by_county.csv', dtype={'fips': str})
co = gpd.read_file(f"zip://{RAW}/boundaries/cb_2024_us_county_500k.zip")
res = {}
for st, sf in [('CA', '06'), ('MI', '26')]:
    g = rasterio.open(OUT / f'{st}_grid250_mask.tif'); c = co[co.STATEFP == sf].to_crs(5070).reset_index(drop=True)
    cid = rasterize([(geom, i + 1) for i, geom in enumerate(c.geometry)], out_shape=(g.height, g.width), transform=g.transform, fill=0, dtype='int32').ravel()
    R = lambda n, b=1: rasterio.open(OUT / f'{st}_{n}.tif').read(b).ravel()
    cls = R('classes_v0'); crop = R('cdl2016_frac', 1) + R('cdl2016_frac', 2); land = R('grid250_mask') == 1
    n = len(c) + 1
    cnt = lambda m: np.bincount(cid[m], minlength=n)[1:]
    top = cnt((cls >= 1) & (cls <= 3)); prot = cnt(cls == 3); landc = cnt(land)
    cropw = np.bincount(cid[land], weights=crop[land], minlength=n)[1:]
    df = pd.DataFrame({'fips': (sf + c.COUNTYFP).values, 'name': c.NAME.values, 'top5_cells': top, 'protect_share_of_top5': np.where(top > 0, prot / np.maximum(top, 1), np.nan), 'crop_share': cropw / np.maximum(landc, 1)})
    if st == 'MI':
        z = R('zoning', 1); zc = np.bincount(cid[land & (z >= 0)], weights=(z[land & (z >= 0)] == 0).astype(float), minlength=n)[1:]; zn = cnt(land & (z >= 0))
        df['zoning_silent_or_no_share'] = zc / np.maximum(zn, 1)
    q2 = q[q.state == st].copy(); q2['fips'] = q2.fips.str.zfill(5)
    m = df.merge(q2, on='fips', how='left').fillna({'n': 0, 'mw': 0, 'wd_n': 0, 'wd_mw': 0, 'op_mw': 0, 'active_mw': 0})
    m['wd_rate'] = np.where(m.n > 0, m.wd_n / m.n.replace(0, np.nan), np.nan)
    m.to_csv(OUT / f'{st}_county_queue_join.csv', index=False)
    r = {'counties': len(m), 'counties_with_requests': int((m.n > 0).sum()), 'requests': int(m.n.sum()), 'withdrawn_share_requests': round(float(m.wd_n.sum() / m.n.sum()), 3),
         'active_GW': round(float(m.active_mw.sum()) / 1000, 1), 'operational_GW_via_queue': round(float(m.op_mw.sum()) / 1000, 2)}
    def sp(a, b, mk):
        mk = mk & m[a].notna() & m[b].notna(); rr = spearmanr(m.loc[mk, a], m.loc[mk, b]); return (round(float(rr.correlation), 3), round(float(rr.pvalue), 3), int(mk.sum()))
    hasq = m.n >= 3
    r['spearman_active_MW_vs_crop_share'] = sp('active_mw', 'crop_share', m.n >= 0)
    r['spearman_withdraw_rate_vs_crop_share(n>=3)'] = sp('wd_rate', 'crop_share', hasq)
    r['spearman_withdraw_rate_vs_protect_share(n>=3)'] = sp('wd_rate', 'protect_share_of_top5', hasq)
    if st == 'MI': r['spearman_withdraw_rate_vs_zoning_silent_share(n>=3)'] = sp('wd_rate', 'zoning_silent_or_no_share', hasq); r['spearman_active_MW_vs_protect_share'] = sp('active_mw', 'protect_share_of_top5', m.n >= 0)
    res[st] = r
json.dump(res, open(OUT / 'queue_county_results.json', 'w'), indent=1); print(json.dumps(res, indent=1))
