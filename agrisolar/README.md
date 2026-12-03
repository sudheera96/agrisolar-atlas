# AgriSolar Atlas v1.0

Interactive map, data API and AI-agent (MCP) server for the study *Solar Development on High-Quality Farmland and Agrivoltaic Potential in California and Michigan Using Machine Learning* (Sri Sudheera Chitipolu, University of the Cumberlands). Live: https://agrisolar-atlas.vercel.app

## What is in this folder

| Path | What it is |
|---|---|
| `public/index.html` | The Atlas map (served at `/`) |
| `public/atlas_layers_*.json` | Map layers (1 km squares) |
| `api/index.py` | Web API (FastAPI) + MCP endpoint at `/mcp` |
| `api/core.py` | All queries; no heavy dependencies |
| `api/mcp_tools.py` | MCP tools (6) and the JSON-RPC handler |
| `api/local_mcp.py` | Same tools for Claude Desktop on this computer (stdio) |
| `data/` | API data: 1 km layers with county index, county summaries, state findings |
| `DEMO_QUESTIONS.md` | Five demo questions with the tool calls and real outputs |

## API

| Endpoint | Example |
|---|---|
| `/api/point?lat=&lon=` | `/api/point?lat=42.10&lon=-84.95` → class, crop group, pressure, county |
| `/api/county?name=&state=` | `/api/county?name=Fresno` |
| `/api/counties?state=&by=&n=` | `/api/counties?state=MI&by=queue_active_mw&n=5` |
| `/api/find?lat=&lon=&radius_km=&land_class=&crop_group=` | `/api/find?lat=36.8&lon=-120.4&radius_km=40&land_class=at_risk&crop_group=produce` |
| `/api/state?state=` | `/api/state?state=CA` |
| `/api/about` | methods, sources, caveats |
| `/docs` | interactive API documentation |

## MCP tools (for Claude)

`point_lookup`, `county_summary`, `rank_counties`, `find_land`, `state_summary`, `about`. Stateless Streamable HTTP at `/mcp` (JSON responses). Tested with the official MCP Python client (initialize, tools/list, tools/call).

## Deploy to Vercel (free Hobby plan: personal, non-commercial)

1. Create a Vercel account with your personal or university email (not a company account).
2. Either: push this folder to a **private** GitHub repository and import it in Vercel (Add New → Project), framework preset "Other"; or install the Vercel CLI (`npm i -g vercel`), run `vercel login`, then `vercel --prod` inside this folder.
3. Project name: `agrisolar-atlas` (URL https://agrisolar-atlas.vercel.app).
4. Search engines are blocked by `robots.txt`, a `noindex` meta tag and an `X-Robots-Tag` header. Remove all three after the preprint.
5. Check: open `/`, `/api/about` and `/docs` on the deployment URL.

## Connect Claude to the deployed server

Claude (web or desktop): Settings → Connectors → Add custom connector → URL `https://<your-project>.vercel.app/mcp`. Then ask, for example: "Using AgriSolar, where near Battle Creek, Michigan, could a solar project avoid high-quality farmland?"

## Use on this computer without deploying

- API: `pip install fastapi uvicorn`, then `uvicorn api.index:app --port 8000` in this folder, and open `http://localhost:8000/docs`.
- Claude Desktop: add to `claude_desktop_config.json`:
  `{"mcpServers": {"agrisolar": {"command": "python", "args": ["C:\\Research_Data\\FoodVsPower\\agrisolar\\api\\local_mcp.py"]}}}` and restart Claude Desktop.

## Updating the data

Rerun pipeline scripts `31_atlas_layers.py CA|MI` and `32_api_data.py`, then copy `Data/processed/atlas_layers_*.json` to `public/` and `api_layers_*.json` + `api_counties.json` to `data/`, and redeploy. Do this whenever the underlying data are updated.

## Caveats

Screening information, not site decisions (spatial cross-validation average precision 0.306 in California, 0.257 in Michigan). Development pressure measures resemblance to past siting. A 1 km square shows the highest class inside it, so square counts overstate class area. Michigan farmland quality comes from the NRCS soil survey (gNATSGO), not a state farmland map.
