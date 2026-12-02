"""MI zoning is a 2024 snapshot but solar was built 2017-23 (and PA 233 shifted >=50 MW siting to the state from Nov 2024).
Checks: (1) where do built solar cells sit by 2024 zoning status; (2) does adding zoning change spatial-CV skill."""
import json, numpy as np, pandas as pd
exec(open('05_baseline_model.py').read().split('res = {}')[0])
df = D['MI']; Z = ['solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft']
full = [c for c in df.columns if c not in META]
lab = {1.0: 'allowed_or_unzoned', 0.0: 'silent_or_no', -1.0: 'unknown'}
pos = df[df.y == 1]; unl = df[df.y == 0]
out = {'solar_cells_by_2024_zoning': pos.solar_principal_ok.map(lab).value_counts(normalize=True).round(3).to_dict(),
       'unlabeled_cells_by_2024_zoning': unl.solar_principal_ok.map(lab).value_counts(normalize=True).round(3).to_dict(),
       'solar_cells_unzoned_share': round(float((pos.unzoned == 1).mean()), 3),
       'spatial_cv_with_zoning': cv(df, full, 'spatial'), 'spatial_cv_without_zoning': cv(df, [c for c in full if c not in Z], 'spatial')}
json.dump(out, open(OUT / 'mi_zoning_timing.json', 'w'), indent=1); print(json.dumps(out, indent=1))
