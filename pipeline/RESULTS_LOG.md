# Pipeline results log
## 2026-11-23: steps 1-2 done (data in C:\Research_Data\FoodVsPower\Data)
- Step 1 `01_grid_and_labels.py`: 250 m grid (EPSG:5070). CA 6,557,108 cells, MI 2,414,548. Solar cells (>=50% USPVDB array): CA 8,065, MI 619.
- Step 2 `02_cdl_fractions.py`: CDL 2016/2020/2025 -> 10 land-use fractions per cell (resumable).
- **First finding (pre-installation land use, cells >=50% solar built 2017+, CDL 2016):**
  - Michigan (618 cells): 85.2% annual cropland, 3.9% hay/pasture, 1.0% fallow -> ~90% farmland.
  - California (4,836 cells): 12.5% annual crop, 2.0% perennial, **20.4% fallow/idle**, 13.7% hay/grass-pasture, 40.6% grass/shrub, 7.0% barren -> ~35% cropland incl. fallow (49% incl. pasture).
  - Reading: MI solar goes onto working row-crop land; CA solar favors idle/fallowed and range land (consistent with Stid 2025 water-retirement story). Exactly the CA-vs-MI contrast the paper needs.
- QA notes: CDL 2025 MI shows class shifts vs 2020 (perennial and fallow pixels roughly halved, grass/pasture 176 doubled) -> use multi-year CDL, not a single year. "hay_pasture" includes CDL 176 grassland/pasture, which overstates CA farmland; report annual+perennial+fallow separately.
- Next: distance to substation/transmission, slope, GHI/PVOUT, PAD-US exclusion, urban areas, zoning join, FMMP; then baseline PU model.

## 2026-11-23: steps 3-5 done
- Step 3 features (250 m): solar (GSA GHI/PVOUT/temp), terrain (3DEP slope/elev), grid (dist. to substation all/>=115 kV, line all/>=230 kV), urban (2020 UA frac, dist), protected (PAD-US GAP1-2, public fee, ag/any easements), CA farmland (FMMP 2022 P/S/U/L/G; Williamson Act 2025 active 15% of state = ~15M ac, checks out), zoning.
- Zoning: MI hand-coded Graham db (Aug 2024) matched 1,520/1,540 county subdivisions; 809 silent/no (de facto ban), 601 allowed or unzoned. **CA: OEDI-2025 (LLM) has solar ordinances for only 14 of 58 counties; MI has 183 jurisdictions in OEDI vs 1,856 in the hand-coded db.** -> RQ5 data-coverage row.
- Step 4 table: CA 4,836 pos / 200k unlabeled; MI 618 / 100k. Positives = >=50% solar, built 2017+; features from 2016 land use (no leakage from panels in CDL).
- Step 5 baseline (LightGBM, unlabeled-as-negative PU baseline; AUC/AP are PU lower bounds):

| | Random CV AUC / AP | Spatial 50-km block CV AUC / AP | Coords-only random / spatial AP |
|---|---|---|---|
| CA full | 0.999 / 0.982 | 0.929 / 0.369 | 0.915 / 0.182 |
| MI full | 0.998 / 0.941 | 0.934 / 0.308 | 0.863 / 0.210 |
| Transfer CA->MI (common features) | | AUC 0.799, AP 0.023 (base rate 0.006) | |
| Transfer MI->CA | | AUC 0.769, AP 0.087 (base rate 0.024) | |

- Reading: (1) random CV is badly optimistic: a coordinates-only model scores AP 0.92 under random CV, proving spatial leakage (supports Ploton 2020 / Meyer 2022 in our own data). (2) Top driver CA = slope (36% gain); MI = 2016 annual cropland (44%) then substation distance (14%): in MI "flat, open, near the grid" means row-crop farmland. (3) Transfer works on ranking (AUC ~0.8) but precision collapses -> AOA analysis needed.
- Caveats to fix: substations/lines (2021) may include ones built FOR the solar sites (leakage) -> sensitivity run without grid features or with pre-2017 infrastructure; zoning is 2024 status vs 2017-2023 builds (temporal mismatch, MI PA 233 changed rules in 2024); PU-corrected metrics still to compute.
- Next: (a) leakage sensitivity, (b) PU correction (Elkan-Noto / spy), (c) AOA mask for MI transfer, (d) map predictions + farmland/agrivoltaic classes.

## 2026-11-23: steps 6-8 done
- 06a grid-leakage sensitivity (spatial CV AUC/AP): CA full 0.929/0.369 vs no-grid 0.924/0.376 (no effect). **MI full 0.934/0.308 vs no-grid 0.870/0.175** -> MI relies on grid distance; must test whether substations were built for the solar (rebuild distances excluding substations within 2 km of 2017+ sites).
- PU bound (Jain et al. 2017): AUC_PN = (AUC_PU - a/2)/(1-a) is only valid while a < 2(1-AUC_PU) ~ 0.14, so hidden "suitable-but-unbuilt" share of unlabeled cells is bounded < ~14%; corrected AUC 0.94-0.98 for a = 0.02-0.10.
- 06b AOA CA->MI (Meyer & Pebesma 2021, outlier-removed max DI): **with climate features, 0% of Michigan is inside California's area of applicability.** Without climate features (GHI, PVOUT, temp, elev): 73.7% of MI inside, 82.4% of MI solar cells inside; transfer inside AOA AUC 0.894, AP 0.067 (10x base rate 0.0069). -> Design decision: transfer model uses land/grid/protection features only; climate enters as within-state control.
- 07 full-state predictions written (CA 6.56M cells, MI 2.41M).
- 08 v0 classes on top-5% suitable, non-excluded land (excl. water/urban/GAP1-2/slope>10/existing solar):
  - CA: Solar-OK 924k ac, Agrivoltaic 933k ac, Protect 632k ac (25% of top-5% on FMMP P/S/U).
  - **MI: Solar-OK 122k ac, Agrivoltaic 243k ac, Protect 941k ac (72% of top-5% on row-crop farmland; PROVISIONAL until AFT PVR).**
  - Capacity (Bolinger midpoint 0.29 MWdc/ac; AFT 6.3 ac/MW sensitivity): CA Solar-OK 268 / 147 GW; MI Solar-OK 35 / 19 GW.
- Figure: figures/classes_v0_CA_MI.png
- Caveats: MI suitability scores are tiny in absolute terms (top-5% threshold 0.0002) -> classes are rank-based; MI farmland quality proxy = 2016 crop share; v0 thresholds arbitrary -> sensitivity analysis later.

## 2026-11-23: steps 9-12 done (pipeline/figures moved to C:\Research_Data\FoodVsPower)
- 09 substation leakage (drop substations within 2 km of 2017+ solar: CA 393/3,517, MI 57/1,861; strict test): spatial CV CA 0.939/0.408, **MI 0.930/0.281** (vs 0.934/0.308). Grid proximity is a real pre-existing driver, not project substations. Positives still nearer substations (MI 5.7 vs 8.5 km; CA 9.4 vs 16.5 km).
- 10 threshold sensitivity, share of top-k% suitable land on high-quality farmland (hq>=0.25/0.5/0.75): MI top 2.5-20%: 38-87% vs 17-33% state baseline; CA 16-40% vs 16-19% baseline. **MI finding robust: 2-3x baseline at every threshold.**
- 11 equity (CEJST 2.0 DAC, area-weighted): **CA 2017+ solar 77.8% in DAC tracts vs 58.4% of land; MI 9.1% vs 38.5%.** Opposite patterns. CA Solar-OK class 75.6% DAC; MI Solar-OK 37.8%.
- 12 CA water (SGMA): 2017+ solar 31.4% in critically overdrafted basins vs 8.7% of land (3.6x); 33.4% in high/medium-priority basins vs 17.2%. Protect class 78% in critically overdrafted basins -> CA's best farmland is also where SGMA will force fallowing.

## 2026-11-23: steps 13-16 done
- 13 MI zoning timing: built solar cells by 2024 zoning: 77.5% allowed/unzoned, 7.8% silent/no, 14.7% unknown (other land: 42.2% / 49.5% / 8.3%). Spatial CV without zoning 0.915/0.262 vs with 0.934/0.308. Because ordinances may have been adopted in response to projects (reverse causality) and PA 233 changed rules in 2024, **primary MI model = no zoning; zoning = sensitivity.**
- 14 PU (Elkan-Noto + 10% spies, spatial CV): label frequency c = 0.080 (CA), 0.083 (MI); est. suitable-but-unbuilt share of unlabeled land 1.1% (CA), 0.16% (MI); spy AUC (hidden real sites vs unlabeled) 0.946 CA, 0.936 MI = PU-robust skill estimate. SCAR assumption violated by spatial clustering -> treat c-based probabilities as indicative only.
- 15 full-grid AOA (CA model, no climate) on MI: 71.6% of MI land inside. Outside = Upper Peninsula + northern Lower Peninsula forest. Figure figures/MI_transfer_AOA_v0.png (shows grid-distance halos).
- 16 block-bootstrap 95% CIs (50 km blocks, 1,000 reps; AUC/AP 300 reps):
  | | CA est [95% CI] | MI est [95% CI] |
  |---|---|---|
  | Farmland under new solar | 0.486 [0.255, 0.753] | 0.903 [0.879, 0.918] |
  | Annual row-crop share | 0.125 [0.045, 0.233] | 0.852 [0.784, 0.883] |
  | New solar in DAC tracts | 0.778 [0.569, 0.931] (land 0.584) | 0.091 [0.025, 0.169] (land 0.385) |
  | Spatial-CV AUC | 0.928 [0.894, 0.963] | 0.934 [0.889, 0.963] |
  | Spatial-CV AP | 0.389 [0.235, 0.547] | 0.305 [0.145, 0.433] |
  | Top-5% on HQ farmland | 0.254 [0.171, 0.337] | 0.721 [0.666, 0.760] |
  - **Honest reading: CA DAC over-representation is NOT significant (CI includes the 0.584 land share); MI under-representation IS. CA vs MI farmland contrasts are significant (non-overlapping CIs).**
- Re-ran 07/08/10/11/12/16 with PRIMARY models (no zoning features in either state). Top-5% on HQ farmland: CA 24.5% [16.6-32.3], MI 73.5% [67.9-77.5]. Classes CA 952k / 927k / 610k ac; MI 131k / 215k / 960k ac. CA Protect 79.7% in critically overdrafted basins. Threshold sensitivity (cut 0.5) MI top 2.5-20%: 80/74/63/49% vs 25% baseline.

## 2026-11-24: reviewer-driven checks (17-19)
- Temporal hold-out (train 2017-20 builds, test 2021-23): CA AUC 0.939, AP 0.532 (base 0.030; 1,789 train / 3,047 test cells). MI AUC 0.665, AP 0.076 (base 0.011) with only 66 training cells: **552 of Michigan's 618 solar cells were built 2021 or later**.
- Spatial-CV block size (AUC/AP): CA 25 km 0.927/0.497, 50 km 0.930/0.399, 100 km 0.912/0.316; MI 0.896/0.417, 0.912/0.261, 0.840/0.074. Skill falls with larger blocks, sharply for MI.
- **Circularity check (crop-blind model, no CDL/FMMP/Williamson inputs):** spatial CV CA 0.922/0.275, MI 0.896/0.147. Top-5% share on high-quality farmland: CA 40.5% (full model 24.5%; baseline 17.5%), MI 46.5% (full 73.5%; baseline 24.6%). -> Physically suitable land overlaps farmland ~2x baseline in BOTH states; the CA-MI contrast comes from where developers actually build (CA avoids prime farmland, MI targets cropland). Reframes main message.
- Crops replaced (CDL 2016 pixels inside 2017+ USPVDB arrays): MI 59 sites, 10,471 array acres: soybeans 4,301, corn 4,134, winter wheat 606 (86% corn/soy/wheat). CA 462 sites, 74,292 acres: shrubland 30,367, fallow 14,381, grassland/pasture 7,025, barren 5,324, winter wheat 5,123, alfalfa 2,235.
- MI grain forgone per year (2023 NASS state yields corn 168, soy 46, wheat 83 bu/ac; FDC kcal): ~24,400 t grain, ~92.9 billion kcal/yr = gross energy of ~127,000 person-years at 2,000 kcal/day (most MI corn/soy goes to feed, ethanol or export; this is caloric content, not food supply).
- Interconnection queue (LBNL Queued Up 2026, data through 2025, transmission-level requests only; solar incl. hybrids; county aggregates in Data/raw/queue):
  - CA: 1,302 requests; 73.7% withdrawn; active 64.1 GW; operational via queue 14.4 GW. County active MW vs crop share: Spearman 0.42 (p=0.001, n=58).
  - **MI: 313 requests; 46.6% withdrawn; active 25.2 GW vs 0.74 GW operational via queue (34x). County active MW vs crop share 0.70 (p<0.001, n=83); vs Protect share of top-5% land 0.56 (p<0.001).** The pipeline is heading for Michigan's cropland counties.
  - Withdrawal rate is NOT related to farmland share (CA -0.16, MI 0.04; ns). MI withdrawal rate vs share of land under silent/no zoning: -0.39 (p=0.01, n=43; counterintuitive, descriptive only).
- Data-availability timeline (sources: DOE HIFLD-Secure guidance; source.coop HIFLD archive; screening-tools.com/CEJST): HIFLD substations removed from public Spring 2023 (moved to HIFLD Secure); HIFLD Open discontinued Aug 25-26, 2025; CEJST public access ended Jan 22, 2025. All training labels (2017-2023) were built while substation data were public; post-2023 siting cannot be modelled with current public substation data.
- PRIMARY feature set (no zoning/OEDI) consistency (21): CA random 0.999/0.982, spatial 0.933/0.365, no-grid 0.914/0.356, no-project-substations 0.942/0.402. MI random 0.997/0.931, spatial 0.910/0.257, no-grid 0.839/0.132, no-project-substations 0.907/0.250. Block-bootstrap (16, rerun without zoning; different fold assignment): CA AUC 0.930 [0.899-0.968], AP 0.399 [0.248-0.551]; MI AUC 0.912 [0.829-0.958], AP 0.261 [0.166-0.386]. These replace the with-zoning values in v0.3.

## 2026-11-24 (pm): steps 22-24 + CA food
- Learner comparison (spatial 50 km CV, primary features, AUC/AP): CA logistic 0.955/0.399, random forest 0.953/0.387, LightGBM 0.930/0.399; MI logistic 0.963/0.193, RF 0.940/0.241, LightGBM 0.912/0.261. Conclusions do not depend on the learner.
- Permutation importance (share of AP drop, spatial folds): CA slope/elev 25.9%, grid 22.3%, solar/climate 18.8%, CA farmland layers 14.2%, CDL 7.5%, urban 6.0%, protected 5.2%. MI grid 29.7%, CDL land use 26.8%, solar/climate 21.2%, urban 12.5%, slope 9.8%, protected 0%.
- LLM-collected ordinances (OEDI 2025) vs hand-coded (Graham, Aug 2024), Michigan: all 183 OEDI jurisdictions matched by FIPS; hand-coded principal-use status for them: Yes 83, No 85, blank 15. OEDI found 24.4% of the 340 jurisdictions the hand-coded data say allow principal-use solar. Property-line setbacks (48 pairs): 66.7% agree within 5 ft (median abs diff 0 ft); OEDI larger in 22.9%, smaller in 10.4%. Ordinance years in OEDI span 2017-2025, so some disagreement is timing, not error.
- Label threshold (>=25/50/75% solar cover): MI farmland under solar 84.9/90.3/94.7%, spatial AP 0.326/0.261/0.152; CA 48.0/48.6/45.8%, AP 0.416/0.399/0.311. Result robust.
- CA grain (CDFA Ag Statistics Review 2022-23, 2016-22 averages: winter wheat 2.14 t per harvested acre, barley 1.46 t): wheat (winter+durum 5,607 ac) + barley (1,027 ac) under 2017+ CA arrays = upper bound ~13,500 t/yr (~44 billion kcal) if all were grain; but only 29% of CA winter-wheat acres were harvested for grain (2016-22), so likely ~4,000 t. Specialty food crops under CA arrays: tomatoes 677 ac, pistachios 603, almonds 533.
- External consistency: Owusu-Obeng et al. (2025a) found 86% of Great Lakes utility-scale facilities predominantly on agricultural land; our MI estimate 90.3% (85-95% across label thresholds). Gu et al. (2026) national 51.7% on agricultural land; our CA 48.6%.

## 2026-11-24 (late): agrivoltaics back to the plan (RQ2)
- InSPIRE sites: CA 32 = sheep grazing 25, pollinator habitat 5, crop production 3 (small; greens, lettuce, grapes, peppers, basil, tomatoes), greenhouse 1; installed 2014-2024; 1 research site. MI 3 = pollinator habitat 3 (one also goat grazing); 0.2-19 MW. -> Agrivoltaics in practice is grazing/habitat; crop agrivoltaics nearly absent.
- Fruit/veg (and nut) land in CDL 2025 inside top-5% development-pressure land: MI fruit/veg 25,628 ac (protect 23,431; agrivoltaic 1,923; solar-compatible 274) = 9.6% of MI's 267,183 fruit/veg acres. CA fruit/veg 200,504 ac (protect 153,312; agrivoltaic 40,636; solar-compatible 6,556) = 7.3% of 2.75M ac; nuts 178,725 ac (6.7%).

## 2026-11-24 — RQ2 agrivoltaic fit by crop shade response (26_agrivoltaic_fit.py → agrivoltaic_fit.json)
Method: CDL 2025 30 m pixels mapped to Laub et al. (2022) shade groups (benefit: berries/fruity veg/fruit; tolerant: leafy, roots/tubers, C3 cereals; sensitive: maize, grain legumes, corn/soy double crops), plus forage/grazing (hay, alfalfa, pasture; Andrew et al., 2021), habitat-only (fallow/idle, barren), shrub rangeland (CDL 152), other ag (nuts, cotton, rice). Tabulated inside classes_v0 (1 solar-compatible, 2 agrivoltaic candidate/savable, 3 protect/at risk). Share = of ag acres in that class.
| State / class | Ag acres | Shade-benefit produce | Shade-tolerant | Forage/grazing | Shade-sensitive | Habitat | Shrub range | Other |
|---|---|---|---|---|---|---|---|---|
| MI protect (at risk) | 865,718 | 2.1% | 8.5% | 11.5% | **75.3%** | 2.1% | 0.2% | 0.3% |
| MI agrivoltaic (savable) | 153,930 | 0.9% | 4.7% | **57.4%** | 32.6% | 3.3% | 0.9% | 0.2% |
| MI solar-compatible | 30,296 | 0.8% | 1.5% | 56.4% | 13.7% | 15.1% | 12.2% | 0.3% |
| CA protect (at risk) | 560,523 | **20.9%** (117,209 ac) | 13.2% | 16.0% | 8.5% | 10.2% | 1.4% | 29.7% (mostly nuts) |
| CA agrivoltaic (savable) | 742,436 | 5.0% | 6.7% | **50.6%** | 0.7% | 14.9% | 19.2% | 2.8% |
| CA solar-compatible | 821,812 | 0.8% | 0.1% | 2.6% | 0.0% | 19.5% | **76.7%** | 0.2% |
CA critically overdrafted basins: savable 347,258 ag ac (46.8% of CA savable; incl. 25,444 produce, 193,190 forage/hay); protect 452,402 ag ac (80.7% of CA protect; 94,628 produce).
Reading: MI land at risk is three-quarters corn/soy, the crops that lose most under shade (maize ~45% of control yield at 40% shade). Crop agrivoltaics is a weak fix in MI; grazing/forage is the realistic dual use on its savable land. CA at-risk land holds shade-benefit produce and sits mostly in overdrafted basins, where the dryland water benefit (Barron-Gafford et al., 2019) applies.
Caveats: crop groups from a Europe-heavy meta-analysis; one year of CDL; tree fruit grouped as "benefit" though orchards rarely suit arrays; alfalfa counted as forage (water-heavy in CA).

## 2026-11-24 — RQ5 tract-level data coverage (28_rq5_tract_coverage.py → rq5_tract_coverage.json/.csv)
2020 tracts joined to P2 table (CDC PLACES 2025 diabetes; USDA food access; rural/urban; low income): 11,974 tracts (CA 9,070; MI 2,904).
Layers: L1 current farmland-quality map (CA county in FMMP 2022 release; MI none); L2 machine-readable local solar rules (CA OEDI 2025 county record; MI Graham hand-coded record, area share); L3 agrivoltaic field site (InSPIRE) within 50 km. Score = mean. Population-weighted; county-cluster bootstrap CIs.
| | CA | MI |
|---|---|---|
| Pop. share with farmland map | 88.8% | 0% |
| Pop. share with local solar rules | 27.3% | 99.9% |
| Pop. share with agrivoltaic site ≤50 km | 61.8% | 36.4% |
| Mean score | 0.593 | 0.454 |
| Rural − urban score | −0.066 [−0.127, −0.026] | −0.056 [−0.122, 0.039] |
| Low income − other | +0.021 [−0.013, 0.044] | −0.011 [−0.071, 0.025] |
| Low food access − other | +0.014 [−0.038, 0.046] | −0.044 [−0.077, −0.004] |
| High diabetes − other | +0.029 [−0.025, 0.066] | +0.003 [−0.063, 0.037] |
| Spearman score vs diabetes | 0.159 | −0.071 |
Agrivoltaic site within 50 km: CA rural 36.4% vs urban 63.2%; MI rural 24.2% vs urban 42.9% (mean distance CA 78 vs 54 km; MI 93 vs 66 km).
Reading: gaps are set mainly by state (MI: no farmland map anywhere; CA: no machine-readable local rules for ~73% of people). Within states, high-diabetes and low-income tracts are not systematically worse covered; rural and (MI) low-access tracts are farther from agrivoltaic evidence.
Caveats: CA ordinance layer is county-level (unincorporated land); 3 scored layers; P2 table excludes tracts without PLACES estimates.

## 2026-11-24 — RQ4 SHAP (29_shap.py → shap_results.json, figures/shap_top10_CA_MI.png)
LightGBM full primary models (no zoning); TreeExplainer on 20,000 rows (all positives + random unlabeled). Share of mean |SHAP| by group:
CA terrain 26.4%, grid distance 23.0%, solar/climate 21.3%, farmland layers 11.0%, land use 7.7%, urban 6.3%, protection 4.3%. Top: slope 18.8% (steeper → lower), PV output 10.5% (higher → higher), distance to lines 8.3%/8.1% (farther → lower).
MI land use 30.6%, grid distance 26.1%, solar/climate 18.1%, terrain 13.1%, urban 9.9%, protection 2.2%. Top: distance to substation 9.9% (farther → lower), distance to urban 9.2%, annual crops 6.4% (more → higher, ρ=0.75), forest 6.2% and developed 5.9% (more → lower).
Agrees with permutation importance (CA terrain/grid; MI grid/land use).

## 2026-11-24 — RQ4 deep models (30a_patches.py on PC; 30b_deep_models.py in cloud, PyTorch 2.15 CPU → deep_results.json)
Same spatial 50 km block CV (5 folds), primary features, subsample (all positives + CA 60,000 / MI 50,000 unlabeled; base rate CA 0.0746, MI 0.0122). CNN = 9×9-cell (2.25 km) patches of 14 bands + tabular branch; MLP = 128-64 tabular.
| | CA AUC | CA AP | MI AUC | MI AP |
|---|---|---|---|---|
| LightGBM | 0.927 | 0.581 | 0.857 | 0.358 |
| MLP | 0.927 | 0.557 | 0.944 | 0.269 |
| CNN + context | 0.924 | 0.505 | 0.927 | 0.284 |
Reading: deep models do not beat gradient boosting on average precision in either state; the MLP ranks Michigan land better overall (AUC) but less precisely at the top. Spatial context (CNN) adds nothing. One seed; AP not comparable to full-sample AP (different base rate).
Rehman et al. (2026) embedding baseline: needs AlphaEarth embeddings via Google Earth Engine (Sri's account) — pending.

## 2026-11-25 — AgriSolar Atlas v0.1: API + MCP (32_api_data.py; agrisolar/ folder)
County summaries (CA 58, MI 83) and 1 km county index. Queue totals reconcile (CA 64,117 MW active, 1,302 requests; MI 25,155 MW, 313). API endpoints /api/point, county, counties, find, state, about; MCP at /mcp with 6 tools; tested with the official MCP Python client (initialize, tools/list, tools/call, input errors). Albers EPSG:5070 forward/inverse matched pyproj to <1 mm. Local stdio server for Claude Desktop tested on this PC. Ready for Vercel (vercel.json, noindex). Paper v0.8 adds Section 3.17.

## 2026-11-29 — Michigan farmland quality from the NRCS soil survey (34_gnatsgo_farmland.py, fvp_util.hq_farmland, 35_farmland_definition_sensitivity.py)
gNATSGO (Oct 2026 release; Sri downloaded MI + CA). mapunit.farmlndcl -> prime (all + conditional), statewide, unique = high-quality soils; NCCPI v3 also computed (component-weighted). 10 m map-unit raster read at 40 m, aggregated to 250 m (hq_frac, prime_all_frac, nccpi, soil_valid_frac). MI cells with soil data 99.9%.
New MI definition (primary): hq soils >= 0.5 on land farmed in 2016 (CDL crop+fallow+hay >= 0.5), mirroring FMMP. CA keeps FMMP. Validation in CA: 85.3% of FMMP high-quality cells are also hq soils; cell agreement 88.9%.
MI results (were, with crop proxy): top-5% on hq farmland full model 66.2% [58.9-71.8] (73.5%); crop-blind 48.9% (46.5%); baseline 24.7% (24.6%). Top 2.5/5/10/20%: 72.1/66.2/57.6/46.5%.
MI classes: at risk 865,410 ac (960,000), savable 313,145 (215,000), safe 127,862 (131,000).
MI RQ2: at-risk farmland 775,616 ag ac: shade-sensitive 73.3%, produce 1.5% (11,963 ac), tolerant 8.4%, forage 14.6%; savable 245,876 ag ac: sensitive 54.5%, forage 30.9%.
Queue MI: active MW vs at-risk share rho 0.44 (p<0.001, 80 counties) (0.56); withdrawal rate vs at-risk share rho 0.31 (p=0.05, 42).
New solar 2017-2023 on hq: MI 79.1% (primary), 81.2% (soil only), 91.6% (crop proxy). CA 7.2% on FMMP important farmland but 74.8% on prime/statewide soils (mostly "prime if irrigated").
Soil-only sensitivity: MI top-5% full 71.6% / crop-blind 66.3% vs baseline 35.7%; CA 66.4% / 73.3% vs 27.7%.
Old provisional outputs kept in Data/processed/_v0_provisional_MI/. Atlas data refreshed (agrisolar/public + data, v0.2); needs redeploy.

## 2026-11-30 — Reviewer #21: population-weighted equity (36_equity_popweight.py → equity_popweight.json)
CEJST 2.0 exists only on 2010 tracts, so 2010 tracts kept. Reproduces area-weighted cell shares (CA 77.8%, MI 9.1% of new 2017+ solar cells in DAC tracts).
| | CA | MI |
|---|---|---|
| Population living in DAC tracts | 40.2% | 32.2% |
| Tracts that are DAC | 40.4% | 37.3% |
| Tracts hosting new solar that are DAC | 64.9% (63/97; Wilson 95% CI 55.1–73.7) | 20.5% (8/39; 10.8–35.5) |
| Population in host tracts living in DAC tracts | 66.4% | 18.6% |
Reading: MI under-representation holds under population and tract weighting (CI excludes 37.3%). CA host tracts are disproportionately DAC by tract and population; not adjusted for rurality (new solar is rural, and rural CA tracts are more often DAC), and the area-weighted cell interval still includes the land share, so CA stays a cautious claim.

## 2026-11-30 — Reviewer #28 release package; #19 script staged
- release/foodvspower-agrisolar-v1.0(.zip): scripts 01–37 (no .bak), agrisolar app (no __pycache__), README, MIT LICENSE, .gitignore. Internal notes excluded (moved to release/_to_delete/). Private P2 path replaced by FVP_P2 env var. Not yet posted.
- 37_multiyear_cdl.py written for #19; needs CDL 2014 + 2015 rasters for CA (06) and MI (26) in Data/raw/farmland, then 02_cdl_fractions.py ST 2014/2015, then 37.

## 2026-11-30 — Reviewer #19: multi-year CDL (02 for 2014/2015; 37_multiyear_cdl.py → multiyear_cdl.json)
New 2017+ solar cells (CA 4,836; MI 618). Farmed (crop+fallow+hay/pasture ≥0.5): 2016 only vs ≥2 of 2014–2016 vs all 3:
CA 49.4% / 49.1% / 47.7%; MI 96.8% / 96.8% / 95.5%. Annual crop: CA 12.0% / 11.6%; MI 91.3% / 92.9%.
2015 vs 2016 farmed agreement: CA 98.8%, MI 98.2%. MI high-quality farmland under new solar: 79.1% (2016 rule, = fvp_util) → 79.4% (3-year rule).
Reading: results insensitive to single-year CDL labelling.

## 2026-12-01 — Reviewer #17: AlphaEarth export started
Earth Engine project firm-scout-460320-q0; assets gee_points_CA (64,836) and gee_points_MI (50,618), id 0-based = row order of {ST}_patch_sample.parquet. Script 33a (run in Code Editor, Sri's Chrome). Tasks agrisolar_emb2017_CA / _MI submitted Dec 1 → Drive folder agrisolar_gee. Next: save CSVs to Data/raw/gee/, run 33_rehman_baseline.py.

- Dec 1: Community quota (150 EECU-h) exceeded → restricted mode; first 10 m exports stopped. Re-submitted at 30 m (each 250 m cell = mean of ~69 30-m pixels instead of ~625 10-m pixels).

## 2026-12-01 — Reviewer #17 DONE: AlphaEarth embedding baseline (33b_rehman_baseline_resumable.py → rehman_baseline.json, rehman_baseline_excl_2017_18.json)
10 m export (Earth Engine, 2017 embeddings, mean per 250 m cell), all 115,454 cells matched, 0 missing. Same subsample + 50 km GroupKFold(5) as 30b. AP / AUC:
| | CA | MI |
|---|---|---|
| RF embeddings | 0.586 / 0.928 | 0.124 / 0.917 |
| LGBM embeddings | 0.603 / 0.927 | 0.160 / 0.907 |
| LGBM our features | 0.577 / 0.921 | 0.434 / 0.906 |
| LGBM both | 0.700 / 0.946 | 0.423 / 0.953 |
Excluding positives built 2017–2018 (CA 650, MI 17): CA ours 0.516, both 0.646; MI ours 0.439, both 0.427 → same pattern.
Reading: embeddings add information in CA, not MI (MI siting driven by zoning/grid not visible in imagery).
Note: LGBM-our-features AP here (CA 0.577, MI 0.434) differs from 30b's LightGBM row in Table 6 (0.581, 0.358) — 33 uses all non-zoning tabular columns (MI 25 features) while 30b used the primary feature set; within-script comparisons are consistent. Sri: decide whether Table 6 gets an embedding row (recommended).

- Dec 1: Table 6 now includes 4 embedding-comparison rows + footnote (feature-set difference explained). Caption renamed.

## 2026-12-02 — Farming after solar (farming_after_solar.json, farming_after_solar_comparison.json) → v0.9.4
Cells ≥50% array, built 2017–2023: cropped (annual+perennial ≥0.5) 2016 → 2025: MI 88.7% → 1.0% (293 cells, 66 sites); CA 11.6% → 2.9% (3,500 cells, 893 sites). 2025 cover mostly grass/pasture (CDL labels vegetation under arrays).
Comparison (cropped 2016, no solar, within 5 km of new solar): still cropped 2025 MI 82.3% (7,848 cells), CA 73.8% (25,679); statewide non-solar MI 83.8%, CA 83.3%. Cropped-2016 cells developed for solar: MI 1.2% (260), CA 20.2% (405).
InSPIRE agrivoltaic sites: CA 32, MI 3 (all years).
Prior work (cite, not new): Maguire et al. 2024 ERS ERR-330 (15% of solar sites left agriculture incl. pasture, 2012–2017); Breneman & Cooper 2024 AAEA (0.3% of UPV acres with grazing/haying).

## 2026-12-02 — Audit for manuscript v0.9.6
- LABEL YEARS: positives are USPVDB sites built 2017–2025 (CA 4,836 cells: 2024 962, 2025 374; MI 618: 2024 76, 2025 249), NOT 2017–2023 as the draft said. Text fixed to 2017–2025 where it refers to model labels; farming-after check stays 2017–2023 (CA 3,500 / MI 293 cells = 72% / 47% of labels). Temporal test = train ≤2020, test 2021–2025 (script 17). Substation sentence rewritten (72%/47% of label cells built while data public).
- USPVDB sites: CA 893 all years / 462 since 2017 / 373 in 2017–2023; MI 66 / 59 / 48. Table 7 row renamed "Solar sites in USPVDB (all years)".
- Figure 6 regenerated from Table 5 primary values (39_fig6_cv.py): MI spatial AP 0.257 (old figure showed 0.30, random 0.94 → 0.931). Fold-assignment note added under Table 5.
- Figure 7 regenerated (40_fig7_transfer.py): colour bar now "development-pressure percentile" (was "suitability"), 28.4% outside AOA.
- Figures 2, 3, 4, 5, 8 checked against text/tables: consistent.

## Dec 3, 2026: FMMP vintage and model-free checks (scripts 41, 43; sample-based, CA train table)
- Cells cropped in 2016 (n=13,815 in sample): 2.5% have no FMMP 2022 class (county coverage is not a problem for cropland).
- Cropped-in-2016 cells: solar cells (n=660) 22.3% FMMP-hq, 35.8% no FMMP class, 31.2% Williamson; unlabeled (n=13,155) 92.0%, 0.9%, 66.3%.
- Spatial 50 km CV (AUC/AP): full 0.933/0.365 (reproduces Table 5); drop FMMP 2022 0.919/0.273; drop Williamson 2025 0.930/0.397; drop both 0.927/0.304.
- Rule-based opportunity (z GHI - z slope - z log d_line; top 5%; sample): CA 18.4% hq (95% CI 9.5-28.2) vs background 17.7% (ratio 1.04); MI 62.3% (52.9-71.1) vs 24.7% (ratio 2.53).
- Not yet run: FMMP 2016 rerun (needs download; see 42_fmmp2016_rerun_README.py).

## Dec 3, 2026 (evening): FMMP 2016 rerun (diagnostics + spatial CV only)
Source: CNRA hub 'California Important Farmland: 2016' (156,754 polygons, statewide). Raster: Data/processed/CA_ca_fmmp2016.tif (script 42). Table: CA_train_table_fmmp2016.parquet (2016 FMMP sampled at same cells). Primary table and CA_ca_fmmp.tif (2022) NOT overwritten.
- Cropped-2016 solar cells with no FMMP class: 0.2% (2022 map: 36%). Unlabeled cropped cells: 0.7%.
- Cropped-2016 cells on high-quality FMMP (P+S+U>=0.5): solar 40.3% vs unlabeled 93.3% (n=660 / 13,155).
- Spatial 50 km block CV, full model: AUC 0.935, AP 0.306 (2022 map: 0.933 / 0.365). Drop FMMP: AUC 0.919, AP 0.273 (unchanged).
- Reading: about 0.06 of the 0.09 AP gain from FMMP was the post-dated 2022 map; about 0.03 remains with the 2016 map.
- NOT yet rerun with 2016 map: scripts 04 (primary), 07, 08, 16, 18, 35, 21 (map-based shares, bootstrap CIs, farmland sensitivity).

## Dec 3, 2026 (late): FULL California rerun with FMMP 2016 (replaces the 2022 baselines above)
Swapped: CA_ca_fmmp.tif is now the 2016 map (2022 kept as CA_ca_fmmp_2022.tif). Full copy of every earlier output: Data/processed_backup_FMMP2022_2026-12-03/. Scripts rerun: 04, 07 (full + crop-blind), 08, 18, 35, 16, 05, 21.
| Metric (California) | FMMP 2022 (old) | FMMP 2016 (new) |
| Top-5% on high-quality farmland, full model | 24.5% | 30.1% (CI 21.0-39.3) |
| Top-5%, crop-blind model | 40.5% | 42.0% |
| Non-excluded land baseline | 17.5% | 17.8% |
| Spatial-CV AUC / AP (primary) | 0.929 / 0.369 | 0.936 / 0.307 |
| Bootstrap spatial-CV AP (CI) | 0.399 (0.248-0.551) | 0.351 (0.204-0.493) |
| No-grid / no-project-substation AP | - | 0.264 / 0.346 |
| Share of top-5% classed 'protect high-quality farmland' | - | 30.1% (748,823 acres) |
Michigan unchanged (66.2%). Definition sensitivity: soil-based CA top-5% 69.1% (was 66.4%).
Key read: the farmland layer now adds almost nothing to AP (full 0.307 vs common-feature 0.304), so the old 0.365 was inflated by the post-dated 2022 map. California's farmland-overlap finding gets STRONGER, not weaker, with the correct-date map.
Caveats: 'new_solar_2017_2023_on_hq' (old 7.2%) was produced by a script I could not find; not recomputed. Rule-based check (script 43) uses no FMMP, unchanged. Tables/figures and text in the manuscript still show 2022 numbers.

## Dec 3, 2026 (night): manuscript v0.9.9 synced to the FMMP 2016 rerun
Downstream scripts rerun: 06a, 09, 10, 11, 12, 14, 17, 19, 20, 22 (importance; models part), 24 CA, 25, 26, 27, 29, 36, 38-40. Figures 3-8 refreshed. NOT rerun: 06b (AOA), 30b (deep models/embeddings: needs torch + embeddings; Table 6 CA rows still on FMMP 2022, footnoted), 31/32 (atlas + API data for the release: rerun before publishing the atlas).
New CA numbers in v0.9.9: top-5% on HQ farmland 30.1% (21.0-39.3); crop-blind 42.0%; background 17.8%; new solar on FMMP 21.9% (was 7.2%); AP 0.306 (CI 0.204-0.493); temporal AP 0.654; farmland-layer share of permutation importance 5.6% (was 14.2%); at-risk farmland shade-benefit produce 131,272 acres (19.2%); at-risk in critically overdrafted basins 71.6%.
