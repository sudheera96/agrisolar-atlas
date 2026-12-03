# AgriSolar Atlas v1.0 — code and data tools

Code, analysis pipeline and the AgriSolar Atlas (interactive map, web API and MCP server for AI assistants) for the study:

> Chitipolu, S. S. (2026). *Solar Development on High-Quality Farmland and Agrivoltaic Potential in California and Michigan Using Machine Learning*. University of the Cumberlands.

- **Live atlas:** https://agrisolar-atlas.vercel.app (map at `/`, API docs at `/docs`, MCP endpoint at `/mcp`)
- **Archive DOI:** https://doi.org/10.5281/zenodo.24756067 (Zenodo)

## How the analysis works

![Pipeline: ingest public data, build a 250 m grid, learn two models per state, validate, produce outputs](figures/fig1_pipeline_v2.png)

*Figure 1. The pipeline. The figure is drawn by `pipeline/38_fig1_pipeline.py` and shown, with its code, in `notebooks/01_pipeline_and_data.ipynb`.*

## What is in this repository (start here)
| Folder | What it is | Who it is for |
|---|---|---|
| `notebooks/` | **Start here.** Six executed notebooks: each shows the code and, right below it, the table or figure it produced. Open them on GitHub; nothing needs to be run. | Readers and reviewers |
| `figures/` | The paper's figures as image files | Anyone |
| `results/` | The result numbers (JSON) that the notebooks and figures read | Anyone checking a number |
| `pipeline/` | The numbered scripts (01 to 44) that do the real work: build the grid, train models, make results. Run in order to reproduce everything from the raw data. | Anyone re-running the study |
| `agrisolar/` | The web app: interactive map, API and MCP server | Users of the atlas |

**Notebook vs script:** a script (`.py`) does one job and writes files. A notebook (`.ipynb`) shows code, results and figures together on one page, so it reads like a lab report. The notebooks use the scripts' outputs and are rebuilt with `pipeline/build_notebooks.py`.

Pipeline notes: `config.py` reads the data folder from the `FVP_DATA` environment variable (default `C:\Research_Data\FoodVsPower\Data`); scripts 28 and 32 also read census-tract covariates from `FVP_P2`. Script 02 is resumable (re-run until DONE). Scripts 33a (Google Earth Engine, JavaScript) and 33b export and evaluate the AlphaEarth satellite-embedding baseline.

## Farmland map date
California's farmland layer is the 2016 FMMP map. The 2022 map was drawn after most of the solar was built and inflated California accuracy (AP 0.369 vs 0.306); notebook 04 shows the comparison.

## Data
All inputs are public or available on request; the paper's Table 1 lists each source, version and access date. Raw data (~21 GB) are not redistributed. Model labels are USPVDB solar sites built 2017–2025.

## Run
```
pip install numpy pandas geopandas rasterio scipy scikit-learn lightgbm shap pyarrow torch fastapi matplotlib
export FVP_DATA=/path/to/Data
python pipeline/01_grid_and_labels.py   # then the remaining scripts in numeric order
```
Results are written to `Data/processed/` (JSON and GeoTIFF). Run the atlas locally with `uvicorn api.index:app` inside `agrisolar/`.

## Caveats
Screening information, not site decisions (spatial cross-validation average precision 0.306 in California and 0.257 in Michigan). Development pressure measures resemblance to past siting, not physical suitability.

## AI use
Analysis code was written with the assistance of Claude (Anthropic); every output was checked by the author.

## Licence
Code: MIT (see LICENSE). Precomputed atlas layers: CC BY 4.0.
