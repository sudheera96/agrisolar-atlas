"""California farmland layer from the 2016 FMMP map.
Input : Data/raw/farmland/Important_Farmland_2016.zip (statewide shapefile, 'California Important Farmland: 2016', CNRA GIS Open Data).
Output: Data/processed/CA_ca_fmmp2016.tif, five bands on the 250 m grid: prime, statewide, unique, local, grazing (share of cell).
Why   : the 2022 FMMP map post-dates most solar built from 2017, so cells that became solar can drop out of it. See notebooks/04_fmmp_vintage_check.ipynb.
To use it as the model layer: keep the 2022 raster as CA_ca_fmmp_2022.tif, copy this output to CA_ca_fmmp.tif, then rerun scripts 04, 07 (full and cropblind),
08, 18, 35, 16, 05 and 21 in that order."""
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
