"""How well does LLM-collected ordinance data (NREL OEDI 2025, INFRA-COMPASS) agree with hand-coded data (Graham Sustainability Institute, Aug 2024) in Michigan?
Join on 10-digit county-subdivision FIPS. Compare (1) whether principal-use solar is regulated/allowed, (2) non-participating property-line setback."""
import json, numpy as np, pandas as pd, pyogrio
from config import RAW, OUT
o = pyogrio.read_dataframe(RAW / 'ordinances/Solar Ordinances reVX 2025-12-30.gpkg', read_geometry=False); o = o[o.State == 'Michigan'].copy()
o['fips10'] = o.FIPS.astype(str).str.zfill(10); o['Value'] = pd.to_numeric(o.Value, errors='coerce'); o['Ordinance Year'] = pd.to_numeric(o['Ordinance Year'], errors='coerce')
z = pd.read_csv(RAW / 'ordinances/graham/Energy Zoning data download-aug-22-2024.csv', encoding='latin1', low_memory=False); z = z[z.State == 'Michigan'].copy()
z['fips10'] = z['Jurisdiction 10-digit FIPS'].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(10)
z['pu'] = z['Solar: Principal-Use'].astype(str).str.strip(); z['np_ft'] = pd.to_numeric(z['Setback: Non-participating property line (feet)'], errors='coerce')
juris = o.groupby('fips10').agg(name=('Subdivision', 'first'), year=('Ordinance Year', 'max')).reset_index()
pl = o[(o['Feature Type'] == 'Property Line') & (o['Value Type'] == 'Meters')].groupby('fips10').Value.max() * 3.28084
juris['oedi_pl_ft'] = juris.fips10.map(pl)
m = juris.merge(z[['fips10', 'NAME', 'pu', 'np_ft', 'Who Has Zoning Jurisdiction', 'Date of Last Verification']], on='fips10', how='left')
res = {'oedi_MI_jurisdictions': int(len(juris)), 'matched_to_handcoded': int(m.NAME.notna().sum()),
       'handcoded_principal_use_for_OEDI_jurisdictions': m.pu.fillna('no record').replace({'': 'blank', 'nan': 'blank'}).value_counts().to_dict()}
both = m.dropna(subset=['oedi_pl_ft', 'np_ft'])
diff = (both.oedi_pl_ft - both.np_ft).abs(); rel = diff / both.np_ft.replace(0, np.nan)
res['setback_pairs'] = int(len(both)); res['setback_within_5ft'] = round(float((diff <= 5).mean()), 3); res['setback_within_10pct'] = round(float((rel <= 0.10).mean()), 3)
res['setback_median_abs_diff_ft'] = round(float(diff.median()), 1)
res['oedi_larger_share'] = round(float((both.oedi_pl_ft > both.np_ft + 5).mean()), 3); res['oedi_smaller_share'] = round(float((both.oedi_pl_ft < both.np_ft - 5).mean()), 3)
res['oedi_ordinance_year_range'] = [int(juris.year.min()), int(juris.year.max())]
res['handcoded_MI_jurisdictions_with_principal_use_yes'] = int((z.pu == 'Yes').sum())
res['share_of_handcoded_yes_found_by_oedi'] = round(float(z[z.pu == 'Yes'].fips10.isin(juris.fips10).mean()), 3)
both[['fips10', 'name', 'NAME', 'oedi_pl_ft', 'np_ft']].to_csv(OUT / 'MI_llm_vs_handcoded_setbacks.csv', index=False)
json.dump(res, open(OUT / 'llm_vs_handcoded.json', 'w'), indent=1); print(json.dumps(res, indent=1))
