"""Same analysis as 33_rehman_baseline.py, split into resumable units (state x fold x model) so it can run in short
sessions. State kept in Data/processed/_rehman_state.pkl; final output rehman_baseline.json (same format as 33)."""
import json, pickle, sys, time, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from config import RAW, OUT
BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 140; t0 = time.time()
META = ['state', 'y', 'row', 'col', 'x', 'yc', 'solar_year']; DROP = ('solar_principal_ok', 'solar_in_ag_district', 'unzoned', 'np_setback_ft', 'zoning_record_found')
PAR = dict(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=2)
MODELS = ['rf_embeddings', 'lgbm_embeddings', 'lgbm_our_features', 'lgbm_both']
SP = OUT / '_rehman_state.pkl'
S = pickle.load(open(SP, 'rb')) if SP.exists() else {}
def load(st):
    s = pd.read_parquet(OUT / f'{st}_patch_sample.parquet').reset_index(drop=True); s['id'] = np.arange(len(s))
    e = pd.read_csv(RAW / f'gee/agrisolar_emb2017_{st}.csv'); E = [c for c in e.columns if c.startswith('A')]
    m = s.merge(e, on='id', how='inner'); F = [c for c in s.columns if c not in META + ['id'] and c not in DROP and not c.startswith('oedi')]
    blk = (np.floor(m.x / 50000)).astype(int).astype(str) + '_' + (np.floor(m.yc / 50000)).astype(int).astype(str)
    return m, E, F, blk, len(s) - len(m)
for st in ['MI', 'CA']:
    if time.time() - t0 > BUDGET: break
    m, E, F, blk, miss = load(st); y = m.y.values.astype(int)
    S.setdefault(st, {k: np.zeros(len(m)) for k in MODELS}); S.setdefault(st + '_done', set())
    for f, (tr, te) in enumerate(GroupKFold(5).split(m, y, blk)):
        for k in MODELS:
            if (f, k) in S[st + '_done']: continue
            if time.time() - t0 > BUDGET: break
            if k == 'rf_embeddings':
                p = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight='balanced_subsample', n_jobs=2, random_state=0).fit(m.iloc[tr][E], y[tr]).predict_proba(m.iloc[te][E])[:, 1]
            else:
                cols = {'lgbm_embeddings': E, 'lgbm_our_features': F, 'lgbm_both': F + E}[k]
                w = np.where(y[tr] == 1, (y[tr] == 0).sum() / y[tr].sum(), 1.0)
                p = lgb.LGBMClassifier(**PAR).fit(m.iloc[tr][cols], y[tr], sample_weight=w).predict_proba(m.iloc[te][cols])[:, 1]
            S[st][k][te] = p; S[st + '_done'].add((f, k)); pickle.dump(S, open(SP, 'wb'))
            print(st, 'fold', f, k, 'done', round(time.time() - t0), 's', flush=True)
    if len(S[st + '_done']) == 5 * len(MODELS):
        S[st + '_res'] = {'n_cells': int(len(m)), 'missing_embeddings': int(miss), 'n_pos': int(y.sum()), 'base_rate': round(float(y.mean()), 4),
            'n_embedding_bands': len(E), 'n_our_features': len(F),
            **{k: {'AUC': round(roc_auc_score(y, S[st][k]), 3), 'AP': round(average_precision_score(y, S[st][k]), 3)} for k in MODELS}}
        pickle.dump(S, open(SP, 'wb'))
done = {st: S.get(st + '_res') for st in ['MI', 'CA'] if S.get(st + '_res')}
print('PROGRESS', {st: len(S.get(st + '_done', ())) for st in ['MI', 'CA']}, '/20 each')
if len(done) == 2:
    json.dump(done, open(OUT / 'rehman_baseline.json', 'w'), indent=1); print('DONE', json.dumps(done))
