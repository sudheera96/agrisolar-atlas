"""California farmland rerun with FMMP 2016 (Dec 3, 2026). NOT RUN: the cloud shell cannot reach the California DOC site.
Step 0 (Sri, in a browser): download the statewide 'California Important Farmland: 2016' shapefile ZIP from
  https://lab.data.ca.gov/dataset/california-important-farmland-2016  and save as  <Data>/raw/farmland/Important_Farmland_2016.zip
Step 1: python 42_fmmp2016_rerun_README.py     -> writes <Data>/processed/CA_ca_fmmp2016.tif (same 5 bands as CA_ca_fmmp.tif)
Step 2: back up CA_ca_fmmp.tif as CA_ca_fmmp_2022.tif; copy CA_ca_fmmp2016.tif to CA_ca_fmmp.tif.
Step 3: rerun in order: 04_build_table.py CA, 07_predict_map.py (full and crop-blind), 08_classes.py, 16_bootstrap_ci.py, 18_cropblind_share.py,
  35_farmland_definition_sensitivity.py, 21_primary_consistency.py (check each script's usage line first; untested here).
Step 4: compare with RESULTS_LOG.md: CA top-5% on high-quality farmland (full 24.5%, crop-blind 40.5%, background 17.5%), new solar on FMMP 7.2%, AP 0.365.
Also run 41_fmmp_vintage_checks.py cv again; if the AP drop from removing FMMP disappears with the 2016 map, the 2022 dating was the cause."""
import zipfile, numpy as np, pandas as pd, pyogrio
from config import RAW
from fvp_util import grid, write, frac_raster
g, mask = grid('CA'); zp = RAW / 'farmland' / 'Important_Farmland_2016.zip'
names = [n for n in zipfile.ZipFile(zp).namelist() if n.lower().endswith('.shp')]
frames = []
for n in names:
    f = pyogrio.read_dataframe(f'/vsizip/{zp}/{n}')
    col = next(c for c in f.columns if c.lower() in ('polygon_ty', 'polygon_type', 'fmmp_class', 'farmland_ty'))
    f = f.rename(columns={col: 'polygon_ty'})[['polygon_ty', 'geometry']].to_crs(5070); frames.append(f)
f = pd.concat(frames); f['polygon_ty'] = f.polygon_ty.astype(str).str.strip().str.upper(); f = f[f.polygon_ty.isin(['P', 'S', 'U', 'L', 'G'])]
print('classes', f.polygon_ty.value_counts().to_dict())
write('CA', 'ca_fmmp2016', [frac_raster(f[f.polygon_ty == c].geometry, g, sub=4) for c in 'PSULG'], ['fmmp_prime', 'fmmp_statewide', 'fmmp_unique', 'fmmp_local', 'fmmp_grazing'], mask)
