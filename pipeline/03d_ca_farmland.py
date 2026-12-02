"""CA only. part=fmmp: FMMP 2022 fractions (P,S,U,L,G). part=wa: Williamson Act 2025 (active, nonrenewal)."""
import sys, pandas as pd, pyogrio
from config import RAW
from fvp_util import grid, write, frac_raster
g, mask = grid('CA'); part = sys.argv[1]
if part == 'fmmp':
    fp = f"/vsizip/{RAW}/farmland/Important_Farmland_2022_in_progress.zip/Important_Farmland_2022_in_progress.gdb"
    f = pd.concat([pyogrio.read_dataframe(fp, layer=l[0], columns=['polygon_ty']).to_crs(5070) for l in pyogrio.list_layers(fp)])
    f = f[f.polygon_ty.isin(['P', 'S', 'U', 'L', 'G'])]
    write('CA', 'ca_fmmp', [frac_raster(f[f.polygon_ty == c].geometry, g, sub=4) for c in 'PSULG'], ['fmmp_prime', 'fmmp_statewide', 'fmmp_unique', 'fmmp_local', 'fmmp_grazing'], mask)
else:
    wp = f"/vsizip/{RAW}/farmland/WA_Enrollnent_2025.zip/WA_Enrollment_2025.gdb"
    w = pd.concat([pyogrio.read_dataframe(wp, layer=l[0], columns=['WA_Type']).to_crs(5070) for l in pyogrio.list_layers(wp)])
    t = w.WA_Type.fillna('').str.upper().str.strip(); nonren = t.isin(['NONRENEWAL', 'NRENEWAL'])
    write('CA', 'ca_williamson', [frac_raster(w[~nonren & (t != '')].geometry, g, sub=3), frac_raster(w[nonren].geometry, g, sub=3)], ['williamson_active', 'williamson_nonrenewal'], mask)
