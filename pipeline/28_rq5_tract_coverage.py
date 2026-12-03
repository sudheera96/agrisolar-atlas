"""RQ5: tract-level coverage of public data needed for farmland-aware siting, joined to P2 tract data
(CDC PLACES 2025 diagnosed diabetes; USDA food access 2019/2025; rural/urban; low income).
Layers per 2020 tract (0-1):
 L1 farmland_map  : current farmland-quality map exists (CA: county in FMMP 2022 release; MI: none -> 0)
 L2 ordinance     : machine-readable local solar rules (CA: county record in NREL OEDI 2025; MI: area share of tract in a
                    county subdivision with a hand-coded Graham record)
 L3 agv_evidence  : an agrivoltaic field site (InSPIRE, any state) within 50 km of the tract centroid
 Score = mean(L1, L2, L3). Constant layers (substations restricted since 2023 in both states; MI no groundwater-stress layer) noted, not scored.
Comparisons within each state; 95% CIs from a county-cluster bootstrap (2,000 draws)."""
import json, numpy as np, pandas as pd, geopandas as gpd, pyogrio, rasterio
from rasterio.features import rasterize
from scipy.stats import spearmanr
from config import RAW, OUT
P2 = OUT.parents[2] / 'mnt' if False else None
import os
P2DIR = os.path.expanduser('~/mnt/Noriva/diabetes-food-access/data')
if not os.path.exists(P2DIR): P2DIR = r'C:\Users\Public'  # placeholder; set FVP_P2 if run elsewhere
P2DIR = os.environ.get('FVP_P2', P2DIR)
d = pd.read_csv(os.path.join(P2DIR, 'clean/tracts_ca_mi_with_lram.csv'), dtype={'GEOID': str})
tr = pd.concat([gpd.read_file(f"zip://{os.path.join(P2DIR, 'raw', f'cb_2020_{s}_tract_500k.zip')}") for s in ('06', '26')]).to_crs(5070)
tr = tr[['GEOID', 'geometry']]
co = gpd.read_file(f"zip://{RAW}/boundaries/cb_2024_us_county_500k.zip"); co = co[co.STATEFP.isin(['06', '26'])]
key = lambda n: n.lower().replace(' ', '')
fmmp = {l[0].replace('2022', '') for l in pyogrio.list_layers(f"/vsizip/{RAW}/farmland/Important_Farmland_2022_in_progress.zip/Important_Farmland_2022_in_progress.gdb")}
o = pyogrio.read_dataframe(RAW / 'ordinances/Solar Ordinances reVX 2025-12-30.gpkg', read_geometry=False); o = o[o.State == 'California']
ca_co = co[co.STATEFP == '06'].assign(fm=lambda x: x.NAME.map(key).isin(fmmp).astype(float), od=lambda x: x.NAME.isin(o.County).astype(float))
tr['cty'] = tr.GEOID.str[:5]; tr['st'] = tr.GEOID.str[:2]
tr['L1_farmland_map'] = tr.cty.map(ca_co.set_index('GEOID').fm).fillna(0.0)
tr['L2_ordinance'] = tr.cty.map(ca_co.set_index('GEOID').od)
# MI ordinance: area share of tract with zoning_record_found == 1 (250 m grid)
z = rasterio.open(OUT / 'MI_zoning.tif'); rec = z.read(5)
mi = tr[tr.st == '26'].reset_index(drop=True)
ids = rasterize([(g, i + 1) for i, g in enumerate(mi.geometry)], out_shape=rec.shape, transform=z.transform, fill=0, dtype='int32')
ok = ids > 0; n = np.bincount(ids[ok], minlength=len(mi) + 1); k = np.bincount(ids[ok], weights=(rec[ok] == 1), minlength=len(mi) + 1)
share = np.where(n[1:] > 0, k[1:] / np.maximum(n[1:], 1), np.nan)
# tiny tracts with no 250 m cell centre: use centroid value
for i in np.where(n[1:] == 0)[0]:
    c = mi.geometry[i].representative_point(); r, cc = z.index(c.x, c.y)
    share[i] = float(rec[r, cc] == 1) if 0 <= r < rec.shape[0] and 0 <= cc < rec.shape[1] else 0.0
tr.loc[tr.st == '26', 'L2_ordinance'] = share
# L3 agrivoltaic evidence within 50 km
iv = pd.read_csv(RAW / 'labels/InSPIRE_AgrivoltaicsMap_2026-11-23.csv')
import re
def parse(c):
    c = str(c)
    if '°' in c:   # degrees-minutes-seconds
        v = []
        for deg, mi, se, h in re.findall(r"(\d+)°\s*(\d+)'\s*([\d.]+)\"?\s*([NSEW])", c):
            x = float(deg) + float(mi) / 60 + float(se) / 3600; v.append(-x if h in 'SW' else x)
        return v if len(v) == 2 else [np.nan, np.nan]
    try: return [float(t) for t in c.split(',')[:2]]
    except ValueError: return [np.nan, np.nan]
ll = pd.DataFrame([parse(c) for c in iv.Coordinates]).dropna()
print('InSPIRE sites parsed', len(ll), 'of', len(iv))
pts = gpd.GeoSeries(gpd.points_from_xy(ll[1], ll[0]), crs=4326).to_crs(5070)
from scipy.spatial import cKDTree
t = cKDTree(np.c_[pts.x, pts.y]); cen = tr.geometry.representative_point()
dist, _ = t.query(np.c_[cen.x, cen.y]); tr['agv_km'] = dist / 1000; tr['L3_agv_evidence'] = (tr.agv_km <= 50).astype(float)
L = ['L1_farmland_map', 'L2_ordinance', 'L3_agv_evidence']; tr['score'] = tr[L].mean(1)
m = d.merge(tr.drop(columns='geometry'), on='GEOID', how='inner')
m['rural'] = (m.area == 'Rural').astype(int); m['low_access'] = ((m.lram_1_10 == 1) | (m.lila_1_10 == 1)).astype(int)
m['high_diab'] = m.high_diab.astype(str).str.lower().eq('true').astype(int)
rng = np.random.default_rng(42)
def diff_ci(x, grp, w, cl, B=2000):
    g1, g0 = grp == 1, grp == 0
    est = np.average(x[g1], weights=w[g1]) - np.average(x[g0], weights=w[g0])
    u = np.unique(cl); idx = {c: np.where(cl == c)[0] for c in u}; bs = []
    for _ in range(B):
        s = np.concatenate([idx[c] for c in rng.choice(u, len(u))]); gg = grp[s]
        if gg.min() == gg.max(): continue
        bs.append(np.average(x[s][gg == 1], weights=w[s][gg == 1]) - np.average(x[s][gg == 0], weights=w[s][gg == 0]))
    return round(est, 3), [round(float(np.percentile(bs, 2.5)), 3), round(float(np.percentile(bs, 97.5)), 3)]
res = {'layers': L, 'n_tracts_joined': int(len(m))}
for st, nm in [('06', 'CA'), ('26', 'MI')]:
    s = m[m.st == st].reset_index(drop=True); w = s.POP2020.clip(lower=1).values; cl = s.cty.values
    r = {'n': int(len(s)), 'pop_weighted_mean': {c: round(float(np.average(s[c], weights=w)), 3) for c in L + ['score']},
         'share_pop_with_layer': {c: round(float(np.average(s[c] >= 0.5, weights=w)), 3) for c in L}}
    for grp in ['rural', 'low_income', 'low_access', 'high_diab']:
        g = s[grp].values
        r[grp] = {'n_in_group': int(g.sum()), 'score_in_group': round(float(np.average(s.score[g == 1], weights=w[g == 1])), 3),
                  'score_other': round(float(np.average(s.score[g == 0], weights=w[g == 0])), 3),
                  'diff_score_[95CI]': diff_ci(s.score.values, g, w, cl),
                  'by_layer_diff': {c: diff_ci(s[c].values, g, w, cl, B=500)[0] for c in L}}
    rho, p = spearmanr(s.score, s.diab); r['spearman_score_vs_diabetes'] = [round(rho, 3), float(f'{p:.2g}')]
    # high-diabetes AND rural
    hr = (s.high_diab == 1) & (s.rural == 1); r['high_diab_rural'] = {'n': int(hr.sum()), 'score': round(float(np.average(s.score[hr], weights=w[hr]) if hr.any() else np.nan), 3)}
    res[nm] = r
m[['GEOID', 'state', 'diab', 'rural', 'low_income', 'low_access', 'high_diab'] + L + ['agv_km', 'score']].to_csv(OUT / 'rq5_tract_coverage.csv', index=False)
json.dump(res, open(OUT / 'rq5_tract_coverage.json', 'w'), indent=1); print(json.dumps(res, indent=1))
