"""Embeddings check excluding solar cells built 2017-2018 (their sites may already show in 2017 imagery). California only (Michigan unchanged).
Same folds/features as 33b_rehman_baseline_resumable.py; writes rehman_baseline_excl_2017_18_CA.json."""
import json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from config import RAW, OUT
META=['state','y','row','col','x','yc','solar_year']; DROP=('solar_principal_ok','solar_in_ag_district','unzoned','np_setback_ft','zoning_record_found')
PAR=dict(n_estimators=400,learning_rate=0.05,num_leaves=31,min_child_samples=50,subsample=0.8,subsample_freq=1,colsample_bytree=0.8,verbose=-1,n_jobs=2)
s=pd.read_parquet(OUT/'CA_patch_sample.parquet').reset_index(drop=True); s['id']=np.arange(len(s))
e=pd.read_csv(RAW/'gee/agrisolar_emb2017_CA.csv'); E=[c for c in e.columns if c.startswith('A')]
m=s.merge(e,on='id'); excl=(m.y==1)&m.solar_year.isin([2017,2018]); print('excluded positives:',int(excl.sum()))
m=m[~excl].reset_index(drop=True); F=[c for c in s.columns if c not in META+['id'] and c not in DROP and not c.startswith('oedi')]
y=m.y.values.astype(int); blk=(np.floor(m.x/50000)).astype(int).astype(str)+'_'+(np.floor(m.yc/50000)).astype(int).astype(str); res={}
for name,cols in (('lgbm_our_features',F),('lgbm_both',F+E)):
    p=np.zeros(len(m))
    for tr,te in GroupKFold(5).split(m,y,blk):
        w=np.where(y[tr]==1,(y[tr]==0).sum()/y[tr].sum(),1.0); p[te]=lgb.LGBMClassifier(**PAR).fit(m.iloc[tr][cols],y[tr],sample_weight=w).predict_proba(m.iloc[te][cols])[:,1]
    res[name]={'AUC':round(roc_auc_score(y,p),3),'AP':round(average_precision_score(y,p),3)}; print(name,res[name],flush=True)
json.dump(res,open(OUT/'rehman_baseline_excl_2017_18_CA.json','w'),indent=1)
