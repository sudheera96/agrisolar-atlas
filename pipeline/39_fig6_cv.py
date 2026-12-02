import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
# Values from Table 5 (primary fold assignment)
vals={"CA full model":(0.982,0.365),"MI full model":(0.931,0.257),"CA coordinates only":(0.915,0.182),"MI coordinates only":(0.863,0.210)}
cols={"CA full model":"#2b6f97","MI full model":"#7d2b27","CA coordinates only":"#8bb9d6","MI coordinates only":"#d39a91"}
fig,ax=plt.subplots(figsize=(6.5,3.0),dpi=200); x=np.arange(2); w=0.2
for k,(n,v) in enumerate(vals.items()):
    b=ax.bar(x+(k-1.5)*w,v,w,label=n,color=cols[n])
    for xi,vi in zip(x+(k-1.5)*w,v): ax.text(xi,vi+0.015,f"{vi:.2f}",ha="center",fontsize=7)
ax.set_xticks(x); ax.set_xticklabels(["Random CV","Spatial block CV (50 km)"]); ax.set_ylabel("Average precision"); ax.set_ylim(0,1.08)
ax.spines[["top","right"]].set_visible(False); ax.legend(ncol=2,fontsize=7,frameon=False,loc="upper right")
plt.tight_layout(); plt.savefig("fig6_cv_v2.png",facecolor="white"); print("ok")
