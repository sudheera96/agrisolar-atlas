# AgriSolar Atlas
MIT license

**Solar Development on High-Quality Farmland and Agrivoltaic Potential in California and Michigan Using Machine Learning**

Code, results and web atlas for the study:

> Chitipolu SS. Solar Development on High-Quality Farmland and Agrivoltaic Potential in California and Michigan Using Machine Learning. University of the Cumberlands, 2026. Manuscript under review; preprint link to be added.

Author: Sri Sudheera Chitipolu, PhD student in Information Technology (Artificial Intelligence specialty), School of Computer and Information Sciences, University of the Cumberlands, Williamsburg, Kentucky, USA · ORCID 0009-0006-9665-6195

Code and data archive (Zenodo): doi:10.5281/zenodo.24756067 · Live atlas: https://agrisolar-atlas.vercel.app (map at `/`, API documentation at `/docs`, MCP endpoint at `/mcp`)

![Study pipeline: ingest public data, build a 250 m grid, learn two models per state, validate, produce outputs](figures/fig1_pipeline.png)

*Figure 1. Study pipeline.*

## What is in this repository
```
agrisolar-atlas/
├── README.md
├── LICENSE
├── notebooks/    6 notebooks, saved with their outputs
├── figures/      paper figures (PNG)
├── results/      20 result files (JSON), one per analysis
├── pipeline/     scripts 01-44, config.py, fvp_util.py
└── agrisolar/    web atlas (public/, api/, data/)
```
| Folder | Contents | Why it is here |
|---|---|---|
| `notebooks/` | `01` grid, solar labels, training tables, land use under new solar (Figure 2); `02` random vs spatial cross-validation, temporal test, block sizes, bootstrap intervals (Figure 6); `03` physical opportunity vs observed siting, decision classes, agrivoltaic fit (Figures 3-5); `04` California farmland-map date check (FMMP 2022 vs 2016) and a model-free rule; `05` California model applied to Michigan, area of applicability, SHAP (Figures 7-8); `06` the 1 km layers behind the web atlas | Read the analysis with its tables and figures, without running anything. Notebooks `02`, `04` and `06` also run from a fresh clone; `01`, `03` and `05` have cells that read the 250 m grid and need the processed data (see How to reproduce) |
| `figures/` | Figures 1-8 of the paper (`fig1` ... `fig8`) | Figure 1 is a drawn diagram; Figures 2-8 are made by code in the notebooks (table below) |
| `results/` | One JSON file per analysis (table below) | The numbers in the paper and the notebooks come from these files |
| `pipeline/` | Numbered Python scripts that build the grid, train the models and write `results/` | Full code from public data to results |
| `agrisolar/` | The web atlas: `public/` (map page), `api/` (web API and MCP server), `data/` (1 km layers, county summaries), `app.py`, `vercel.json`, `requirements.txt`, `DEMO_QUESTIONS.md` | Vercel needs this layout to deploy the atlas |

**Figures.** File names follow the paper's figure numbers.
| Figure | File | Made in |
|---|---|---|
| 1 Pipeline | `fig1_pipeline.png` | drawn diagram (not code) |
| 2 Land use in 2016 under new solar | `fig2_land_use_under_solar.png` | notebook 01 |
| 3 Share of top 5% on high-quality farmland | `fig3_share_hq_farmland.png` | notebook 03 |
| 4 Agrivoltaic fit by crop group | `fig4_agrivoltaic_fit.png` | notebook 03 |
| 5 At-risk, savable and safe land | `fig5_classes_CA_MI.png` | notebook 03 |
| 6 Random vs spatial cross-validation | `fig6_cv.png` | notebook 02 |
| 7 California model applied to Michigan | `fig7_transfer_aoa.png` | notebook 05 |
| 8 SHAP explanation | `fig8_shap_CA_MI.png` | notebook 05 |

**Pipeline scripts by number.** 01-03e grid, labels, land use and covariates; 04 training table; 05-06 baseline models, leakage and applicability checks; 07-08 maps and decision classes; 09-21 robustness checks, queue and equity overlays, bootstrap intervals; 22-30b learner comparison, label thresholds, crops, agrivoltaic fit, tract coverage, SHAP, neural networks; 31-32 atlas and API data; 33-34 satellite-embedding baseline and soil-based farmland class; 35-37 farmland-definition and multi-year land-use checks; 39-40 figures; 41-44 farmland-map date check, 2016 farmland layer, model-free rule, embedding check.

**Result files.** Each file is the saved output of one analysis, so a number can be traced from the paper to a file to the script that wrote it.
| File | Contents | Script |
|---|---|---|
| `baseline_results.json` | Full and crop-blind model skill, coordinates-only baseline, both states | 05 |
| `primary_consistency.json` | Random vs spatial CV; without grid features; without project substations | 21 |
| `reviewer_checks_a_c.json` | Spatial CV by block size (25, 50, 100 km), temporal test | 17 |
| `bootstrap_ci.json` | Bootstrap 95% intervals for skill and farmland shares | 16 |
| `cropblind_share.json` | Share of the top 5% on high-quality farmland: full model, crop-blind model, background | 18 |
| `classes_v0_summary.json` | At-risk, savable and safe land: area and capacity | 08 |
| `agrivoltaic_fit.json` | Crop groups by shade response, grazing and habitat | 26 |
| `farmland_definition_sensitivity.json` | Results under alternative farmland definitions | 35 |
| `model_comparison_models.json`, `model_comparison_importance.json` | Logistic, random forest and LightGBM skill; permutation importance by predictor group | 22 |
| `shap_results.json` | SHAP values by predictor group | notebook 05 (script 29) |
| `pu_elkan_noto.json` | Positive-unlabeled correction check | 14 |
| `ca_water_overlay.json` | Savable and at-risk land in critically overdrafted basins | 12 |
| `rehman_baseline.json`, `rehman_baseline_excl_2017_18_CA.json` | Satellite-embedding baseline; same excluding solar built 2017-18 | 33, 44 |
| `deep_results_CA_fmmp2016.json` | LightGBM, MLP and CNN on the same California sample | 30b |
| `rule_based_opportunity.json` | Model-free rule (sun, slope, distance to lines): top-5% shares | 43 |
| `fmmp_vintage_checks.json` | Spatial CV with and without the layers dated after most solar, for the 2022 and 2016 maps | 41 |
| `fmmp_map_coverage.json` | Share of new solar on mapped high-quality farmland, 2022 vs 2016 map | notebook 04 |
| `fmmp2022_first_run.json` | California numbers from the first run (2022 map), kept for the comparison | notebook 04 |

## How to reproduce
```
conda create -n agrisolar --override-channels -c conda-forge python=3.10 pandas numpy scipy scikit-learn lightgbm shap geopandas rasterio pyarrow matplotlib jupyterlab
conda activate agrisolar
pip install torch          # only for script 30b (neural networks)
```
1. Download the public source files listed under **Data sources** below into a data folder with `raw/` and `processed/` inside, and set `FVP_DATA` to that folder (`pipeline/config.py` reads it).
2. Run the scripts in `pipeline/` in numeric order. Script 02 is resumable (re-run until it prints DONE). Scripts 28 and 32 also read census-tract covariates from `FVP_P2`. Script 33 evaluates the AlphaEarth satellite-embedding baseline from embeddings exported with Google Earth Engine.
3. Open the notebooks in `notebooks/` and Run All (notebooks `02`, `04` and `06` run directly from a clone; `01`, `03` and `05` read the processed grid from `FVP_DATA`). Expected values:
   - Notebook 02: spatial 50 km cross-validation AUC / AP of 0.935 / 0.306 (California) and 0.910 / 0.257 (Michigan).
   - Notebook 03: share of the top 5% of land on high-quality farmland, background / physical opportunity / observed siting: California 17.8% / 42.0% / 30.1%; Michigan 24.7% / 48.9% / 66.2%.
   - Notebook 04: share of California's new solar (2017–2025) on mapped important farmland: 21.9% with the 2016 map, 7.2% with the 2022 map.
4. Run the web atlas locally: `pip install fastapi uvicorn`, then `uvicorn api.index:app --port 8000` inside `agrisolar/`, and open `http://localhost:8000/docs`.

Versions used: Python 3.10.12, pandas 2.3.3, NumPy 2.2.6, SciPy 1.15.3, scikit-learn 1.7.2, LightGBM 4.7.0, SHAP 0.49.1, GeoPandas 1.1.4, rasterio 1.4.4, matplotlib 3.10.9, PyArrow 25.0.1, PyTorch 2.15.0 (script 30b).

## Data sources
All inputs are public; raw files are not redistributed (about 21 GB). Full references are in the paper.
| Layer | Source | Vintage |
|---|---|---|
| Solar installations (labels) | [USPVDB](https://doi.org/10.1038/s41597-023-02644-8), U.S. Large-Scale Solar Photovoltaic Database (Fujita et al., 2023) | April 2026 |
| Interconnection queue | [LBNL Queued Up](https://emp.lbl.gov/queues) (Rand et al., 2026) | through 2025 |
| Agrivoltaic sites | [InSPIRE agrivoltaics map](https://openei.org/wiki/InSPIRE/Agrivoltaics_Map), NREL (now National Laboratory of the Rockies) | accessed 2026-11-23 |
| Land use and crops | [USDA NASS Cropland Data Layer](https://www.nass.usda.gov/Research_and_Science/Cropland/) | 2014-2016, 2020, 2025 |
| Crop yields | USDA NASS, Michigan annual crop summary 2023; California Agricultural Statistics Review 2022-2023 (CDFA and USDA NASS) | 2023 |
| Solar resource, climate | [Global Solar Atlas 2.0](https://globalsolaratlas.info) (Solargis and World Bank Group), CC BY 4.0 | long-term average |
| Terrain | USGS 3D Elevation Program | 2026 service |
| Grid | [HIFLD archive](https://source.coop/seerai/hifld) (Seer AI): substations, transmission lines | c. 2021 |
| Urban areas | U.S. Census Bureau TIGER/Line 2024, 2020 Census urban areas | 2020 |
| Protected land | [PAD-US 4.1](https://doi.org/10.5066/P96WBCHS), USGS Gap Analysis Project | 2024-2025 |
| Soil farmland class | [gNATSGO](https://nrcs.app.box.com/v/soils), USDA NRCS (prime, statewide, unique importance) | October 2026 release |
| California farmland | [FMMP Important Farmland **2016**](https://gis.data.cnra.ca.gov/datasets/cadoc::california-important-farmland-2016-2), California Department of Conservation | 2016 |
| California farmland contracts | Williamson Act enrollment, California Department of Conservation | 2025 |
| Zoning, Michigan | Graham Sustainability Institute ordinance data, via [Owusu-Obeng et al. (2025)](https://doi.org/10.5281/zenodo.14983655) | August 2024 |
| Zoning, California and Michigan | [NREL U.S. solar siting regulation and zoning ordinances](https://doi.org/10.25984/3363739), Open Energy Data Initiative (LLM-collected) | December 2025 |
| Disadvantaged communities | [Climate and Economic Justice Screening Tool 2.0](https://screening-tools.com/climate-economic-justice-screening-tool), restored copy (Public Environmental Data Partners) | December 2024 |
| Food access, income, rural status | USDA ERS [Food Access Research Atlas](https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation) | 2025 / 2019 |
| Groundwater, California | [DWR SGMA basin prioritization](https://data.cnra.ca.gov); critically overdrafted basins | 2019 |
| Satellite embeddings | Google AlphaEarth Foundations annual embeddings, via Google Earth Engine | 2017 |

## Key definitions
- **Grid:** 250 m cells for California and Michigan (8.97 million cells). Positives are cells with at least 50% solar cover built 2017–2025 (USPVDB); unlabeled cells are a random sample of land without solar.
- **Full model:** gradient-boosted trees (LightGBM) on all predictors; it describes where solar was actually built (observed siting).
- **Crop-blind model:** the same model without land-use and farmland inputs; it describes physical opportunity (sun, slope, grid, urban form, protection).
- **High-quality farmland:** California, FMMP 2016 Prime + Statewide + Unique (≥0.5 of the cell); Michigan, NRCS gNATSGO prime, statewide or unique soils on land farmed in 2016. A soil-only definition is reported for both states.
- **Top 5%:** the 5% of non-excluded land (not water, urban, protected, steeper than 10°, or already solar) ranked highest by a model.
- **At risk / savable / safe:** within the top 5%, high-quality farmland / other farmland where dual use could keep farming / little farmland.
- **Spatial cross-validation:** folds are 50 km blocks, so test cells are far from training cells. AP is average precision.
- **Agrivoltaic fit:** crop groups by shade response (Laub et al., 2022), grazing and habitat, from the 2025 Cropland Data Layer.

## Notes
- Screening information, not site decisions. The models measure resemblance to past siting, not physical suitability alone.
- California farmland uses the FMMP **2016** map. The 2022 map was drawn after most solar was built and raised California accuracy (AP 0.369 against 0.306); notebook 04 shows the comparison. The Williamson Act layer is from 2025.
- Satellite embeddings are from 2017; the neural networks were trained once (one seed) on a subsample.
- A 1 km atlas square shows the highest class inside it, so square counts overstate class area.
- Raw data (about 21 GB) are not redistributed; every source is public. No human participants or private data were used.

## Versions
- **v1.0 (Nov 2026):** first release.
- **v1.1 (Dec 2026):** California farmland layer changed from the 2022 to the 2016 FMMP map and every California result rerun; executed notebooks, figures and results added; new checks 41–44; atlas and API data regenerated.

## Web atlas: API, MCP and deployment
| Endpoint | Example |
|---|---|
| `/api/point?lat=&lon=` | `/api/point?lat=42.10&lon=-84.95` gives class, crop group, pressure, county |
| `/api/county?name=&state=` | `/api/county?name=Fresno` |
| `/api/counties?state=&by=&n=` | `/api/counties?state=MI&by=queue_active_mw&n=5` |
| `/api/find?lat=&lon=&radius_km=&land_class=&crop_group=` | `/api/find?lat=36.8&lon=-120.4&radius_km=40&land_class=at_risk&crop_group=produce` |
| `/api/state?state=` | `/api/state?state=CA` |
| `/api/about` | methods, sources, caveats |

MCP tools (Model Context Protocol, for AI assistants): `point_lookup`, `county_summary`, `rank_counties`, `find_land`, `state_summary`, `about`, served as stateless Streamable HTTP at `/mcp`. `DEMO_QUESTIONS.md` has five example questions with the tool calls and outputs. To connect Claude to a deployment: Settings, Connectors, Add custom connector, URL `https://<your-project>.vercel.app/mcp`. For Claude Desktop on one computer, add `api/local_mcp.py` as an MCP server in `claude_desktop_config.json`.

Deploy (free Vercel Hobby plan, personal and non-commercial): import `agrisolar/` as a project with framework preset "Other", or run `vercel --prod` inside it. Search engines are blocked by `robots.txt`, a `noindex` meta tag and an `X-Robots-Tag` header until the paper is public. To refresh the atlas data, rerun scripts 31 (`CA` and `MI`) and 32, copy `atlas_layers_*.json` to `agrisolar/public/` and `api_layers_*.json` plus `api_counties.json` to `agrisolar/data/`, and redeploy.

## License and attribution
- **Code:** MIT License.
- **Result files, figures and text created for this study:** CC BY 4.0. This is compatible with the inputs, because none of them carries a share-alike or non-commercial term.
- **Source data:** raw files are not redistributed, and each source stays under its provider's terms. Four inputs have a CC BY 4.0 licence that requires credit, which this repository gives here:
  - The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind.
  - HIFLD archive: SeerAI, Inc. (2025), https://source.coop/seerai/hifld.
  - Queued Up data file: Lawrence Berkeley National Laboratory and GridTracker.
  - U.S. Solar Siting Regulation and Zoning Ordinances (2025): NREL (now National Laboratory of the Rockies), Open Energy Data Initiative.
- Global Solar Atlas 2.0 (Solargis and World Bank Group) is CC BY 4.0 as well. The other sources are federal, state or university data used under their published terms; their licences should be checked again before the repository is made public, in particular the California FMMP 2016 map, the Williamson Act layer, the Graham Sustainability Institute zoning data and the CEJST restored copy.
