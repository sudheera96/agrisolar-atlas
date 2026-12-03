# AgriSolar Atlas v1.0 — code and data tools

Code, analysis pipeline and the AgriSolar Atlas (interactive map, web API and MCP server for AI assistants) for the study:

> Chitipolu, S. S. (2026). *Solar Development on High-Quality Farmland and Agrivoltaic Potential in California and Michigan Using Machine Learning*. University of the Cumberlands.

- **Live atlas:** https://agrisolar-atlas.vercel.app (map at `/`, API docs at `/docs`, MCP endpoint at `/mcp`)
- **Archive DOI:** https://doi.org/10.5281/zenodo.24756067 (Zenodo)

## Contents
- `notebooks/` — **executed notebooks with code, tables and figures together** (open them on GitHub to see the results without running anything): 01 pipeline and data, 02 validation, 03 opportunity vs siting (Figures 3-5), 04 the farmland-map date check (FMMP 2022 vs 2016), 05 transfer and SHAP (Figures 7-8), 06 atlas layers.
- `figures/` and `results/` — the figures and the JSON result files the notebooks read.
- `pipeline/` — numbered Python scripts (01 → 44), run in order (`build_notebooks.py` and `run_nb.py` rebuild the notebooks). `config.py` reads the data folder from the `FVP_DATA` environment variable (default `C:\Research_Data\FoodVsPower\Data`); scripts 28 and 32 also read census-tract covariates from `FVP_P2`. Script 02 is resumable (re-run until DONE). Scripts 33a (Google Earth Engine, JavaScript) and 33b export and evaluate the AlphaEarth satellite-embedding baseline.
- `agrisolar/` — FastAPI app (`app.py`, `api/`), static map (`public/`), precomputed 1 km layers and county summaries (`data/`), Vercel configuration. See `agrisolar/README.md`.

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
