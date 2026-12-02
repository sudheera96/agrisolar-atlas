# AgriSolar Atlas: question-answering demo (tool calls and real outputs)

Each question below is what a user types to Claude with the AgriSolar MCP server connected. Claude picks the tool and arguments; the output is what the tool returns from our data (run 2026-11-25). Claude then writes the answer in plain language from these numbers.

## 1. Where in south-central Michigan could a 50 MW project avoid high-quality farmland? (Battle Creek area)

Tool: `find_land` with `{"lat": 42.32, "lon": -85.18, "radius_km": 40, "land_class": "safe", "max_results": 3}`

```json
{
 "query": {
  "lat": 42.32,
  "lon": -85.18,
  "radius_km": 40.0,
  "land_class": "safe",
  "crop_group": null
 },
 "squares_found": 95,
 "approx_area_note": "95 one-km squares contain this class (about 23,465 acres of squares; the class may cover only part of each square).",
 "nearest": [
  {
   "state": "MI",
   "cell_center": {
    "lat": 42.3102,
    "lon": -85.1524
   },
   "county": "Calhoun",
   "county_fips": "26025",
   "class": "safe",
   "main_farmland_crop_group": "little farmland",
   "development_pressure_percentile": 96,
   "physical_opportunity_percentile": 96,
   "critically_overdrafted_basin": null,
   "distance_km": 2.5
  },
  {
   "state": "MI",
   "cell_center": {
    "lat": 42.3013,
    "lon": -85.1538
   },
   "county": "Calhoun",
   "county_fips": "26025",
   "class": "safe",
   "main_farmland_crop_group": "little farmland",
   "development_pressure_percentile": 97,
   "physical_opportunity_percentile": 97,
   "critically_overdrafted_basin": null,
   "distance_km": 3.0
  },
  {
   "state": "MI",
   "cell_center": {
    "lat": 42.3091,
    "lon": -85.1403
   },
   "county": "Calhoun",
   "county_fips": "26025",
   "class": "safe",
   "main_farmland_crop_group": "little farmland",
   "development_pressure_percentile": 97,
   "physical_opportunity_percentile": 98,
   "critically_overdrafted_basin": null,
   "distance_km": 3.5
  }
 ]
}
```

## 2. Which Michigan counties have the most solar waiting in the interconnection queue?

Tool: `rank_counties` with `{"state": "MI", "by": "queue_active_mw", "n": 5}`

```json
{
 "state": "MI",
 "ranked_by": "queue_active_mw",
 "ascending": false,
 "counties": [
  {
   "county": "Calhoun",
   "fips": "26025",
   "queue_active_mw": 1778,
   "at_risk_acres": 75830,
   "savable_acres": 16155
  },
  {
   "county": "Sanilac",
   "fips": "26151",
   "queue_active_mw": 1598,
   "at_risk_acres": 3104,
   "savable_acres": 355
  },
  {
   "county": "Van Buren",
   "fips": "26159",
   "queue_active_mw": 1033,
   "at_risk_acres": 5575,
   "savable_acres": 1004
  },
  {
   "county": "Saginaw",
   "fips": "26145",
   "queue_active_mw": 995,
   "at_risk_acres": 44741,
   "savable_acres": 927
  },
  {
   "county": "Lenawee",
   "fips": "26091",
   "queue_active_mw": 970,
   "at_risk_acres": 28772,
   "savable_acres": 9189
  }
 ],
 "notes": "Acres are 250 m grid cells x 15.4 acres. solar_built_2017_2023_acres counts cells at least 50% covered by arrays built 2017-2023. Pressure percentiles are county means over non-excluded land. Queue = LBNL Queued Up, solar and solar-hybrid requests through 2025. Data-coverage score (0-1) and adult diabetes prevalence (CDC PLACES 2025) are population-weighted over census tracts."
}
```

## 3. Is this field near Fresno at risk, and what grows there?

Tool: `point_lookup` with `{"lat": 36.62, "lon": -119.95}`

```json
{
 "state": "CA",
 "cell_center": {
  "lat": 36.6207,
  "lon": -119.9498
 },
 "county": "Fresno",
 "county_fips": "06019",
 "class": "outside top 5% or excluded",
 "main_farmland_crop_group": "shade-benefit produce (berries, fruit, tomatoes, peppers)",
 "development_pressure_percentile": 93,
 "physical_opportunity_percentile": 95,
 "critically_overdrafted_basin": true,
 "query": {
  "lat": 36.62,
  "lon": -119.95
 },
 "class_definition": "not among the 5% of land under the highest development pressure, or excluded (water, urban, protected, steep or existing solar)"
}
```

## 4. Where is at-risk produce land near Merced, CA?

Tool: `find_land` with `{"lat": 37.3, "lon": -120.48, "radius_km": 30, "land_class": "at_risk", "crop_group": "produce", "max_results": 3}`

```json
{
 "query": {
  "lat": 37.3,
  "lon": -120.48,
  "radius_km": 30.0,
  "land_class": "at_risk",
  "crop_group": "produce"
 },
 "squares_found": 18,
 "approx_area_note": "18 one-km squares contain this class (about 4,446 acres of squares; the class may cover only part of each square).",
 "nearest": [
  {
   "state": "CA",
   "cell_center": {
    "lat": 37.3608,
    "lon": -120.5232
   },
   "county": "Merced",
   "county_fips": "06047",
   "class": "at risk",
   "main_farmland_crop_group": "shade-benefit produce (berries, fruit, tomatoes, peppers)",
   "development_pressure_percentile": 97,
   "physical_opportunity_percentile": 93,
   "critically_overdrafted_basin": true,
   "distance_km": 7.8
  },
  {
   "state": "CA",
   "cell_center": {
    "lat": 37.1913,
    "lon": -120.3604
   },
   "county": "Merced",
   "county_fips": "06047",
   "class": "at risk",
   "main_farmland_crop_group": "shade-benefit produce (berries, fruit, tomatoes, peppers)",
   "development_pressure_percentile": 98,
   "physical_opportunity_percentile": 90,
   "critically_overdrafted_basin": true,
   "distance_km": 16.1
  },
  {
   "state": "CA",
   "cell_center": {
    "lat": 37.155,
    "lon": -120.5363
   },
   "county": "Merced",
   "county_fips": "06047",
   "class": "at risk",
   "main_farmland_crop_group": "shade-benefit produce (berries, fruit, tomatoes, peppers)",
   "development_pressure_percentile": 98,
   "physical_opportunity_percentile": 94,
   "critically_overdrafted_basin": true,
   "distance_km": 17.0
  }
 ]
}
```

## 5. How does Calhoun County, Michigan, look overall?

Tool: `county_summary` with `{"name": "Calhoun", "state": "MI"}`

```json
{
 "state": "MI",
 "fips": "26025",
 "county": "Calhoun",
 "land_acres": 459755,
 "at_risk_acres": 75830,
 "savable_acres": 16155,
 "safe_acres": 12927,
 "solar_built_2017_2023_acres": 2672,
 "mean_pressure_pct": 75.2,
 "mean_physical_pct": 76.9,
 "overdrafted_share_of_land": null,
 "queue_active_mw": 1778,
 "queue_withdrawn_mw": 0,
 "queue_operational_mw": 349,
 "queue_requests": 10,
 "tracts": 40,
 "data_coverage_score": 0.344,
 "adult_diabetes_pct": 13.6,
 "notes": "Acres are 250 m grid cells x 15.4 acres. solar_built_2017_2023_acres counts cells at least 50% covered by arrays built 2017-2023. Pressure percentiles are county means over non-excluded land. Queue = LBNL Queued Up, solar and solar-hybrid requests through 2025. Data-coverage score (0-1) and adult diabetes prevalence (CDC PLACES 2025) are population-weighted over census tracts."
}
```

