"""Sample training table. Positives = cells >=50% solar built 2017+ (pre-period land use from CDL 2016, avoids leakage).
Unlabeled = random land cells with no solar (excludes 0<frac<0.5 and pre-2017 solar), water/wetland >90% removed."""
import sys, numpy as np, pandas as pd, rasterio
from config import OUT
st = sys.argv[1]; N_UNL = int(sys.argv[2]); rng = np.random.default_rng(42)
P = lambda n: OUT / f'{st}_{n}.tif'
mask = rasterio.open(P('grid250_mask')).read(1); frac = rasterio.open(P('uspvdb_frac')).read(1); yr = rasterio.open(P('uspvdb_year')).read(1)
with rasterio.open(P('cdl2016_frac')) as s: water = s.read(8); bn = list(s.descriptions)
land = (mask == 1) & (water < 0.9) & (water >= 0)
pos = land & (frac >= 0.5) & (yr >= 2017)
unl_pool = np.flatnonzero((land & (frac == 0)).ravel())
unl = rng.choice(unl_pool, size=min(N_UNL, unl_pool.size), replace=False)
idx = np.concatenate([np.flatnonzero(pos.ravel()), unl]); lab = np.r_[np.ones(pos.sum()), np.zeros(unl.size)]
H, W = mask.shape; T = rasterio.open(P('grid250_mask')).transform
df = pd.DataFrame({'state': st, 'y': lab, 'row': idx // W, 'col': idx % W})
df['x'] = T.c + (df.col + 0.5) * 250; df['yc'] = T.f - (df.row + 0.5) * 250
df['solar_year'] = yr.ravel()[idx]
layers = ['cdl2016_frac', 'solar', 'terrain', 'gridinfra', 'urban', 'protected', 'zoning'] + (['ca_fmmp', 'ca_williamson'] if st == 'CA' else [])
for L in layers:
    with rasterio.open(P(L)) as s:
        for b in range(1, s.count + 1):
            name = s.descriptions[b - 1] or f'{L}_{b}'
            df[(f'cdl16_{name}' if L.startswith('cdl') else name)] = s.read(b).ravel()[idx]
df = df.replace(-9999, np.nan)
df.to_parquet(OUT / f'{st}_train_table.parquet', index=False)
print(st, 'rows', len(df), 'positives', int(df.y.sum()), 'unlabeled', int((df.y == 0).sum()), 'cols', df.shape[1])
print(df.groupby('y')[['cdl16_annual_crop', 'cdl16_fallow_idle', 'slope_deg', 'd_sub_km', 'd_line_km', 'ghi_kwh_m2_day', 'urban_frac', 'gap12_frac']].mean().round(3).T)
