"""AgriSolar Atlas API (FastAPI) with a stateless MCP endpoint at /mcp (Streamable HTTP, JSON responses).
Vercel runs this file as one Python function; locally: uvicorn api.index:app --port 8000"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from typing import Optional
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, Response
import core

app = FastAPI(title='AgriSolar Atlas API', version=core.VERSION,
              description='Solar development pressure, farmland classes and agrivoltaic fit for California and Michigan .')

@app.middleware('http')
async def noindex(request, call_next):
    resp = await call_next(request); resp.headers['X-Robots-Tag'] = 'noindex, nofollow'; return resp

def _safe(fn, *a, **k):
    try: return fn(*a, **k)
    except ValueError as e: return JSONResponse({'error': str(e)}, status_code=400)

@app.get('/api/about')
def api_about(): return core.about()
@app.get('/api/point')
def api_point(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)): return _safe(core.point, lat, lon)
@app.get('/api/county')
def api_county(name: Optional[str] = None, state: Optional[str] = None, fips: Optional[str] = None): return _safe(core.county, name, state, fips)
@app.get('/api/counties')
def api_counties(state: str, by: str = 'at_risk_acres', n: int = 10, ascending: bool = False): return _safe(core.rank_counties, state, by, n, ascending)
@app.get('/api/find')
def api_find(lat: float, lon: float, radius_km: float = 25, land_class: str = 'savable', crop_group: Optional[str] = None, max_results: int = 10):
    return _safe(core.find_land, lat, lon, radius_km, land_class, crop_group, max_results)
@app.get('/api/state')
def api_state(state: str): return _safe(core.state_summary, state)

from mcp_tools import _rpc

@app.post('/mcp')
async def mcp_post(request: Request):
    try: body = await request.json()
    except Exception: return JSONResponse({'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}}, status_code=400)
    if isinstance(body, list):
        out = [r for r in (_rpc(m) for m in body) if r is not None]
        return JSONResponse(out) if out else Response(status_code=202)
    r = _rpc(body)
    return JSONResponse(r) if r is not None else Response(status_code=202)

@app.get('/mcp')
def mcp_get(): return Response(status_code=405, headers={'Allow': 'POST'})
@app.delete('/mcp')
def mcp_delete(): return Response(status_code=405, headers={'Allow': 'POST'})
