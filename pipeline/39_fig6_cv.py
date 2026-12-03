import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np, json
from config import OUT
# Values come straight from the pipeline outputs (primary_consistency.json, baseline_results.json, model checks), not typed by hand
pc=json.load(open(OUT/"primary_consistency.json")); bl=json.load(open(OUT/"baseline_results.json"))
vals={"CA full model":(pc["CA"]["random_cv"][1],pc["CA"]["spatial_cv"][1]),"MI full model":(pc["MI"]["random_cv"][1],pc["MI"]["spatial_cv"][1]),
      "CA coordinates only":tuple(bl["CA"]["coords_only"]["random_cv(AUC,AP)"][1:2]+bl["CA"]["coords_only"]["spatial_cv(AUC,AP)"][1:2]),
      "MI coordinates only":tuple(bl["MI"]["coords_only"]["random_cv(AUC,AP)"][1:2]+bl["MI"]["coords_only"]["spatial_cv(AUC,AP)"][1:2])}
cols={"CA full model":"#2b6f97","MI full model":"#7d2b27","CA coordinates only":"#8bb9d6","MI coordinates only":"#d39a91"}
fig,ax=plt.subplots(figsize=(6.5,3.0),dpi=200); x=np.arange(2); w=0.2
for k,(n,v) in enumerate(vals.items()):
    b=ax.bar(x+(k-1.5)*w,v,w,label=n,color=cols[n])
    for xi,vi in zip(x+(k-1.5)*w,v): ax.text(xi,vi+0.015,f"{vi:.2f}",ha="center",fontsize=7)
ax.set_xticks(x); ax.set_xticklabels(["Random CV","Spatial block CV (50 km)"]); ax.set_ylabel("Average precision"); ax.set_ylim(0,1.08)
ax.spines[["top","right"]].set_visible(False); ax.legend(ncol=2,fontsize=7,frameon=False,loc="upper right")
plt.tight_layout(); plt.savefig("fig6_cv_v2.png",facecolor="white"); print("ok")
