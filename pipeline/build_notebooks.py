"""Builds the executed notebooks in ../notebooks from the pipeline scripts and results files."""
import nbformat as nbf, sys, os, json
from pathlib import Path
HERE=Path(__file__).parent; NB=HERE.parent/'notebooks'; NB.mkdir(exist_ok=True)
def src(f): return (HERE/f).read_text(encoding='utf-8')
def nb(cells):
    n=nbf.v4.new_notebook(); n.metadata['kernelspec']={'name':'python3','display_name':'Python 3','language':'python'}
    n.cells=[nbf.v4.new_markdown_cell(c) if k=='md' else nbf.v4.new_code_cell(c) for k,c in cells]; return n
SETUP='''import os, json, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from pathlib import Path
from IPython.display import Image, display
from config import OUT            # OUT = Data/processed (set FVP_DATA to your data folder)
OLD = OUT.parent/"processed_backup_FMMP2022_2026-12-03"   # every output from before the farmland-map correction
J = lambda name, d=OUT: json.load(open(d/name))
print("results folder:", OUT)'''
T1=[]
# 01 pipeline
nbs={}
nbs['01_pipeline_and_data']=nb([('md','# 1. Pipeline and data\nAgriSolar Atlas: how public data become a 250 m grid, two models per state, validation and outputs. The figure below is **drawn by the code in the cell above it**.'),
 ('code',SETUP),
 ('md','## Pipeline flow chart (Figure 1)'),('code',src('38_fig1_pipeline.py')),('code','Image("fig1_pipeline_v2.png")'),
 ('md','## Grid and labels\nThe model grid, state masks and solar labels (USPVDB array polygons, built 2017-2025).'),
 ('code','''import rasterio
for st in ["CA","MI"]:
    m=rasterio.open(OUT/f"{st}_grid250_mask.tif").read(1)==1
    d=pd.read_parquet(OUT/f"{st}_train_table.parquet")
    print(st,"land cells:",int(m.sum()),"| training table:",len(d),"rows,",int(d.y.sum()),"positives,", d.shape[1],"columns")'''),
 ('code','''d=pd.read_parquet(OUT/"CA_train_table.parquet")
print(d.groupby("solar_year").size().dropna().astype(int).to_frame("solar cells (CA)").T)''')])
nbs['02_validation_and_skill']=nb([('md','# 2. Validation: random vs spatial cross-validation\nRandom folds reward memorising location; 50 km spatial blocks do not. All numbers are read from the pipeline outputs, not typed.'),
 ('code',SETUP),
 ('code','''pc=J("primary_consistency.json"); bc=J("bootstrap_ci.json"); rc=J("reviewer_checks_a_c.json"); bl=J("baseline_results.json")
rows=[]
for st in ["CA","MI"]:
    rows+= [(st,"Random 5-fold CV (AUC, AP)",*pc[st]["random_cv"]),(st,"Spatial 50 km block CV",*pc[st]["spatial_cv"]),
            (st,"  without grid features",*pc[st]["spatial_cv_no_grid"]),(st,"  without project substations",*pc[st]["spatial_cv_no_project_substations"]),
            (st,"Coordinates only, spatial",*bl[st]["coords_only"]["spatial_cv(AUC,AP)"]),
            (st,"Temporal 2017-20 -> 2021-23",rc[st]["temporal_train2017_20_test2021_23"]["AUC"],rc[st]["temporal_train2017_20_test2021_23"]["AP"]),
            (st,"Crop-blind model, spatial",*rc[st]["crop_blind_spatial_cv(AUC,AP)"])]
pd.DataFrame(rows,columns=["state","test","AUC","AP"]).set_index(["state","test"])'''),
 ('md','## Block-size sensitivity and block-bootstrap intervals'),
 ('code','''pd.DataFrame({st:{f"AP @ {k} km blocks":v[1] for k,v in rc[st]["spatial_cv_by_block_km"].items()} for st in ["CA","MI"]})'''),
 ('code','''pd.DataFrame({st:{"AP (point, bootstrap lo, hi)":bc[st]["R3_spatialCV_AP"],"AUC":bc[st]["R3_spatialCV_AUC"]} for st in ["CA","MI"]})'''),
 ('md','## Figure 6'),('code',src('39_fig6_cv.py')),('code','Image("fig6_cv_v2.png")')])
nbs['03_opportunity_vs_siting']=nb([('md','# 3. Physical opportunity vs observed siting\n*Crop-blind* model = physical opportunity (no land use or farmland inputs). *Full* model = observed siting. The question: how much of the top-5% land is high-quality farmland?'),
 ('code',SETUP),
 ('code','''cs=J("cropblind_share.json"); fs=J("farmland_definition_sensitivity.json"); bc=J("bootstrap_ci.json")
print("California, share of top land on high-quality farmland (FMMP 2016):")
pd.DataFrame(cs["CA"]).T if "CA" in cs else pd.DataFrame(cs)'''),
 ('code','''t=pd.DataFrame({"Background":[fs["CA"]["primary"]["baseline"],fs["MI"]["primary"]["baseline"]],
 "Physical opportunity (crop-blind)":[fs["CA"]["primary"]["suitability_cropblind_top5"],fs["MI"]["primary"]["suitability_cropblind_top5"]],
 "Observed siting (full)":[fs["CA"]["primary"]["suitability_raw_top5"],fs["MI"]["primary"]["suitability_raw_top5"]]},index=["California","Michigan"])
(t*100).round(1)'''),
 ('md','## Figure 3 (drawn here from the numbers above)'),
 ('code','''import matplotlib.pyplot as plt
cats=["Background\\n(all non-excluded land)","Physical opportunity\\n(crop-blind model)","Where solar is actually going\\n(full model)"]
ca=(t.loc["California"]*100).values; mi=(t.loc["Michigan"]*100).values
fig,ax=plt.subplots(figsize=(10,5.2)); x=np.arange(3); w=.36
b1=ax.bar(x-w/2,ca,w,color="#2f6f9f",label="California (FMMP 2016 Prime/Statewide/Unique)"); b2=ax.bar(x+w/2,mi,w,color="#8b2e2b",label="Michigan (NRCS soils on farmland)")
for bs in (b1,b2):
    for b in bs: ax.text(b.get_x()+b.get_width()/2,b.get_height()+1,f"{b.get_height():.1f}%",ha="center")
ax.set_xticks(x); ax.set_xticklabels(cats); ax.set_ylim(0,80); ax.set_ylabel("% of top-5% land on high-quality farmland"); ax.spines[["top","right"]].set_visible(False); ax.legend(frameon=False,loc="upper left")
plt.tight_layout(); plt.savefig(OUT.parents[1]/"figures"/"fig3_share_hq_farmland_v3.png",dpi=150); plt.show()'''),
 ('md','## Decision classes: at risk, savable, safe (Figures 5 and 4)\nThe script below makes both figures.'),
 ('code',src('27_figs_v06.py')),('code','Image(str(OUT.parents[1]/"figures"/"classes_v06_CA_MI.png"))'),
 ('code','''cl=J("classes_v0_summary.json")
pd.DataFrame({st:{k:cl[st][k]["acres"] for k in ["solar_ok","agrivoltaic_candidate","protect_high_quality_farmland"]} for st in ["CA","MI"]}).rename(index={"solar_ok":"Safe","agrivoltaic_candidate":"Savable","protect_high_quality_farmland":"At risk"})'''),
 ('md','## Agrivoltaic fit of at-risk and savable farmland'),
 ('code','''af=J("agrivoltaic_fit.json")
rows={}
for st in ["CA","MI"]:
    for cls,nm in (("protect","at risk"),("agrivoltaic_candidate","savable")):
        if cls in af[st]: rows[f"{st} {nm}"]={k:round(v*100,1) for k,v in af[st][cls]["share_of_ag"].items()}
pd.DataFrame(rows)'''),
 ('code','Image(str(OUT.parents[1]/"figures"/"rq2_agrivoltaic_fit.png"))')])
nbs['04_fmmp_vintage_check']=nb([('md','# 4. Check: was the California farmland map newer than the solar?\nThe first California runs used the **2022** FMMP farmland map, which was drawn *after* most of the solar was built, so land that had already become solar could drop out of it. This notebook compares the **2022** and **2016** maps. Everything in `processed_backup_FMMP2022_2026-12-03/` is the earlier run.'),
 ('code',SETUP),
 ('code','''rows=[("Spatial CV AP, full model",J("baseline_results.json",OLD)["CA"]["full"]["spatial_cv(AUC,AP)"][1],J("baseline_results.json")["CA"]["full"]["spatial_cv(AUC,AP)"][1]),
 ("Bootstrap spatial CV AP",J("bootstrap_ci.json",OLD)["CA"]["R3_spatialCV_AP"][0],J("bootstrap_ci.json")["CA"]["R3_spatialCV_AP"][0]),
 ("Top-5% on high-quality farmland, full model",J("cropblind_share.json",OLD)["CA"]["suitability_raw"]["top5%"],J("cropblind_share.json")["CA"]["suitability_raw"]["top5%"]),
 ("Top-5% on high-quality farmland, crop-blind",J("cropblind_share.json",OLD)["CA"]["suitability_cropblind"]["top5%"],J("cropblind_share.json")["CA"]["suitability_cropblind"]["top5%"]),
 ("Permutation importance of farmland layers (% share)",J("model_comparison_importance.json",OLD)["CA"]["CA farmland (FMMP/Williamson)"]["share_pct"],J("model_comparison_importance.json")["CA"]["CA farmland (FMMP/Williamson)"]["share_pct"])]
pd.DataFrame(rows,columns=["metric","FMMP 2022 (post-dates solar)","FMMP 2016"]).set_index("metric")'''),
 ('md','## Which solar cells are missing from each map?'),
 ('code','''import rasterio
R=lambda n,b=1: rasterio.open(OUT/n).read(b)
fr=R("CA_uspvdb_frac.tif"); yr=R("CA_uspvdb_year.tif"); crop=(R("CA_cdl2016_frac.tif",1)+R("CA_cdl2016_frac.tif",2))>=0.5
out={}
for lab,f in (("FMMP 2022","CA_ca_fmmp_2022.tif"),("FMMP 2016","CA_ca_fmmp2016.tif")):
    q=sum(R(f,b) for b in (1,2,3)); anyc=sum(R(f,b) for b in range(1,6))
    m=(fr>=0.5)&(yr>=2017)&(yr<=2025); mc=m&crop
    out[lab]={"new solar cells":int(m.sum()),"share on high-quality FMMP (%)":round(100*float((q[m]>=0.5).mean()),1),
              "cropped-2016 solar cells with no FMMP class (%)":round(100*float((anyc[mc]<=0.01).mean()),1)}
pd.DataFrame(out)'''),
 ('md','## A model-free check (no labels, no farmland map)\nTop 5% by a simple score (high sun, gentle slope, short distance to lines); script `43_rule_based_opportunity.py`.'),
 ('code','pd.DataFrame(J("rule_based_opportunity.json")).T if isinstance(J("rule_based_opportunity.json"),dict) else J("rule_based_opportunity.json")'),
 ('md','## Conclusion\nWith the correctly dated map the farmland layer adds little to model skill (AP 0.307 vs 0.304 without it), and California\'s overlap between the best solar land and high-quality farmland is **larger**, not smaller.')])
nbs['05_transfer_and_explanations']=nb([('md','# 5. Transfer to Michigan and SHAP explanations'),('code',SETUP),
 ('md','## Figure 7: California model applied to Michigan (grey = outside the area of applicability)'),('code',src('40_fig7_transfer.py')),('code','Image(str(OUT.parents[1]/"figures"/"fig7_transfer_aoa_v2.png"))'),
 ('md','## SHAP (Figure 8)'),('code',src('29_shap.py')),('code','Image(str(OUT.parents[1]/"figures"/"shap_top10_CA_MI.png"))'),
 ('code','sh=J("shap_results.json"); (pd.DataFrame({st:sh[st]["group_share"] for st in ["CA","MI"]})*100).round(1)')])
nbs['06_atlas_layers']=nb([('md','# 6. AgriSolar Atlas layers (what the web map and API serve)\n1 km summaries of the 250 m results.'),('code',SETUP),
 ('code','''import zlib, base64, matplotlib.pyplot as plt
a=J("atlas_layers_CA.json"); print({k:v for k,v in a.items() if k!="layers"}, list(a["layers"]))'''),
 ('code','''def dec(s,shape,dt="uint8"): return np.frombuffer(zlib.decompress(base64.b64decode(s)),dtype=dt).reshape(shape)
h,w=a["shape"] if "shape" in a else (a["h"],a["w"])
cls=dec(a["layers"]["cls"],(h,w)); print("1 km cells:",cls.size,"| at risk:",int((cls==3).sum()),"savable:",int((cls==2).sum()),"safe:",int((cls==1).sum()))
fig,ax=plt.subplots(figsize=(5,6)); ax.imshow(np.ma.masked_equal(cls,0),cmap=plt.matplotlib.colors.ListedColormap(["#9ab5c6","#e3b341","#b5372f"]),vmin=1,vmax=3); ax.axis("off"); ax.set_title("California classes (1 km)"); plt.show()'''),
 ('code','pd.DataFrame(J("api_counties.json")["CA"]).sort_values("at_risk_acres",ascending=False).head(10)[["county","land_acres","at_risk_acres","savable_acres","safe_acres"]]')])
for k,v in nbs.items(): nbf.write(v,NB/f'{k}.ipynb'); print('wrote',k)
