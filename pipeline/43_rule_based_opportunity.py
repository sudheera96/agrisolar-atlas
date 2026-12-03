"""Rule-based opportunity check (Dec 3, 2026): does a simple suitability rule (no model, no siting labels) give the same
overlap with high-quality farmland as the crop-blind model? Sample-based: uses the random unlabeled sample in the train table.
Score = z(GHI) - z(slope) - z(log distance to any transmission line). Same exclusions as the main analysis where available."""
import json, numpy as np, pandas as pd
from config import OUT
from fvp_util import hq_farmland
res = {}
for st in ('CA', 'MI'):
    df = pd.read_parquet(OUT / f'{st}_train_table.parquet'); df = df[df.y == 0].copy()
    hq = hq_farmland(st); df['hq'] = hq[df.row.values.astype(int), df.col.values.astype(int)] >= 0.5
    ok = (df.cdl16_water_wetland <= 0.5) & (df.urban_frac <= 0.5) & (df.gap12_frac <= 0.5) & (df.slope_deg <= 10)
    d = df[ok].copy(); z = lambda s: (s - s.mean()) / s.std()
    d['score'] = z(d.ghi_kwh_m2_day) - z(d.slope_deg) - z(np.log1p(d.d_line_km))
    top = d.score >= d.score.quantile(0.95); bg = float(d.hq.mean())
    blk = (np.floor(d.x / 50000)).astype(int).astype(str) + '_' + (np.floor(d.yc / 50000)).astype(int).astype(str)
    ids = blk.unique(); groups = {b: g.index.values for b, g in d.groupby(blk)}; rng = np.random.default_rng(7); boots = []
    for _ in range(300):
        pick = rng.choice(ids, len(ids)); ix = np.concatenate([groups[b] for b in pick]); s = d.loc[ix]
        t = s.score >= s.score.quantile(0.95); boots.append(float(s.hq[t].mean()))
    res[st] = {'n_cells_after_exclusions': int(len(d)), 'background_hq_pct': round(100 * bg, 1), 'rule_top5_hq_pct': round(100 * float(d.hq[top].mean()), 1), 'rule_top5_ci_pct': [round(100 * np.percentile(boots, 2.5), 1), round(100 * np.percentile(boots, 97.5), 1)], 'ratio_to_background': round(float(d.hq[top].mean()) / bg, 2)}
print(json.dumps(res, indent=1)); json.dump(res, open(OUT / 'rule_based_opportunity.json', 'w'), indent=1)
