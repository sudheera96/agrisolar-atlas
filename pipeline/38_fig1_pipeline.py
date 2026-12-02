import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
cols=[("1. Ingest","public data","#e8e4da",["Solar sites (USPVDB)","Crop maps (CDL\n2014–16, 2020, 2025)","Sun, terrain, grid, urban","Protected land, farmland,\nsoils, zoning","Queue, agrivoltaic sites,\nwater, equity"]),
("2. Process","250 m grid","#dde7f2",["Grid + state masks\n(9.0 million cells)","Rasterize & aggregate:\nfractions, distances","Labels: ≥50% solar,\nbuilt 2017–2023","Satellite embeddings\n(AlphaEarth 2017)","Training tables\n(positives + unlabeled)"]),
("3. Learn","machine learning","#f0e0de",["Full model\n(observed siting)","Crop-blind model\n(physical opportunity)","Comparison learners:\nlogistic, random forest,\nneural networks","Satellite-embedding\nbaseline","SHAP explanation"]),
("4. Validate","testing","#e2eee2",["Spatial blocks\n25/50/100 km","Temporal:\n2017–20 → 2021–23","Transfer CA → MI\n+ area of applicability","Leakage, PU,\nlabel-threshold checks","Coordinates-only\ncontrol"]),
("5. Outputs","results","#f3eedb",["Farmland overlap;\nat-risk, savable, safe","Cropping before/after\nvs nearby farmland","Agrivoltaic fit\n(shade response, water)","Queue link &\nequity overlay","Data-gap audit +\nAI-collected zoning test"])]
fig,ax=plt.subplots(figsize=(14,7.2),dpi=200); ax.set_xlim(0,14); ax.set_ylim(0,7.2); ax.axis("off")
plt.rcParams["font.family"]="DejaVu Sans"
W=2.4; G=0.42; x0=0.2
for i,(t,s,c,items) in enumerate(cols):
    x=x0+i*(W+G)
    ax.add_patch(FancyBboxPatch((x,0.2),W,6.8,boxstyle="round,pad=0.02,rounding_size=0.15",fc=c,ec="#888",lw=1.2))
    ax.text(x+W/2,6.55,t,ha="center",va="center",fontsize=15,weight="bold")
    ax.text(x+W/2,6.15,s,ha="center",va="center",fontsize=11,style="italic",color="#444")
    for j,it in enumerate(items):
        y=5.25-j*1.07
        ax.add_patch(FancyBboxPatch((x+0.14,y-0.42),W-0.28,0.86,boxstyle="round,pad=0.01,rounding_size=0.08",fc="white",ec="#bbb",lw=1))
        ax.text(x+W/2,y+0.01,it,ha="center",va="center",fontsize=8.8,linespacing=1.15)
    if i<4: ax.annotate("",xy=(x+W+G-0.05,3.6),xytext=(x+W+0.05,3.6),arrowprops=dict(arrowstyle="-|>",color="#555",lw=2))
plt.savefig("fig1_pipeline_v2.png",bbox_inches="tight",facecolor="white"); print("ok")
