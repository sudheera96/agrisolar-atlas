"""Zoning features.
MI: hand-coded Graham Sustainability Institute database (Aug 2024; via Owusu-Obeng et al. Zenodo) joined to 2024 county subdivisions.
CA: NREL OEDI 2025 (LLM-collected) county ordinances only -> presence flags (CA data are sparse: see RQ5)."""
import numpy as np, pandas as pd, geopandas as gpd, pyogrio
from rasterio.features import rasterize
from config import RAW
from fvp_util import grid, write
def burn(gdf, col, g, fill=-1):
    return rasterize([(geom, float(v)) for geom, v in zip(gdf.geometry, gdf[col])], out_shape=(g.height, g.width), transform=g.transform, fill=fill, dtype='float32')
# ---------- Michigan ----------
g, mask = grid('MI')
z = pd.read_csv(RAW / 'ordinances/graham/Energy Zoning data download-aug-22-2024.csv', encoding='latin1', low_memory=False)
z = z[z.State == 'Michigan'].copy(); s = lambda c: z[c].astype(str).str.strip()
z['fips10'] = z['Jurisdiction 10-digit FIPS'].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(10)
z['cty'] = z['County FIPS'].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(5)
yn = lambda c: s(c).map({'Yes': 1.0, 'No': 0.0}).fillna(-1.0)   # -1 = blank/silent/unknown
z['pu'] = yn('Solar: Principal-Use'); z['ag_pu'] = yn('Is principal-use solar allowed (by any process) in dominant ag district?')
z['allowed'] = yn('Is solar allowed at all in jurisdiction?')
z['np_setback_ft'] = pd.to_numeric(z['Setback: Non-participating property line (feet)'], errors='coerce')
z['who'] = s('Who Has Zoning Jurisdiction')
cs = gpd.read_file(f"zip://{RAW}/boundaries/cb_2024_26_cousub_500k.zip").to_crs(5070)
cs = cs.merge(z[['fips10', 'pu', 'ag_pu', 'allowed', 'np_setback_ft', 'who', 'cty']], left_on='GEOID', right_on='fips10', how='left')
cty = z[z['Jurisdiction Type'].str.lower() == 'county'].set_index('cty')
use_cty = cs.who.eq('County') & cs.cty.isin(cty.index)
for c in ['pu', 'ag_pu', 'allowed', 'np_setback_ft']:
    cs.loc[use_cty, c] = cs.loc[use_cty, 'cty'].map(cty[c]).values
cs['unzoned'] = cs.who.eq('Unzoned').astype(float); cs['matched'] = cs.fips10.notna().astype(float)
cs['solar_ok'] = np.select([cs.unzoned == 1, cs.pu == 1, cs.pu == 0], [1.0, 1.0, 0.0], -1.0)  # 1 allowed/unzoned, 0 silent-or-no (de facto ban), -1 unknown
cs['np_setback_ft'] = cs.np_setback_ft.fillna(-1)
arrs = [burn(cs, c, g) for c in ['solar_ok', 'ag_pu', 'unzoned', 'np_setback_ft', 'matched']]
write('MI', 'zoning', arrs, ['solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found'], mask)
print('MI cousubs', len(cs), 'matched', int(cs.matched.sum()), 'solar_ok', cs.solar_ok.value_counts().to_dict())
# ---------- California ----------
g, mask = grid('CA')
o = pyogrio.read_dataframe(RAW / 'ordinances/Solar Ordinances reVX 2025-12-30.gpkg', read_geometry=False)
o = o[o.State == 'California']
co = gpd.read_file(f"zip://{RAW}/boundaries/cb_2024_us_county_500k.zip"); co = co[co.STATEFP == '06'].to_crs(5070)
co['has_ord'] = co.NAME.isin(o.County).astype(float)
co['prohib'] = co.NAME.isin(o[o['Feature Type'].isin(['Prohibited Use Districts', 'Prohibitions'])].County).astype(float)
write('CA', 'zoning', [burn(co, 'has_ord', g, 0), burn(co, 'prohib', g, 0)], ['oedi2025_county_ordinance', 'oedi2025_prohibited_districts'], mask)
print('CA counties with OEDI-2025 solar ordinance:', int(co.has_ord.sum()), 'of', len(co), sorted(o.County.unique()))
