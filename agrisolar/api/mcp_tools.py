"""MCP tool definitions and a stateless JSON-RPC handler shared by the web function (/mcp) and the local stdio server."""
import json
import core

# ---------------- MCP (stateless Streamable HTTP, JSON-RPC 2.0) ----------------
TOOLS = [
 {'name': 'point_lookup', 'description': 'Look up the 1 km square containing a latitude/longitude in California or Michigan: farmland class (at risk / savable / safe), main farmland crop group and its shade response, development-pressure and physical-opportunity percentiles, county, and (CA) whether it lies in a critically overdrafted groundwater basin.',
  'inputSchema': {'type': 'object', 'properties': {'lat': {'type': 'number'}, 'lon': {'type': 'number'}}, 'required': ['lat', 'lon']}, 'fn': lambda a: core.point(a['lat'], a['lon'])},
 {'name': 'county_summary', 'description': 'Summary for one county in CA or MI: acres at risk / savable / safe, solar built 2017-2023, interconnection-queue MW, pressure percentiles, groundwater overdraft share (CA), tract data-coverage score and adult diabetes prevalence.',
  'inputSchema': {'type': 'object', 'properties': {'name': {'type': 'string'}, 'state': {'type': 'string', 'enum': ['CA', 'MI']}, 'fips': {'type': 'string'}}}, 'fn': lambda a: core.county(a.get('name'), a.get('state'), a.get('fips'))},
 {'name': 'rank_counties', 'description': 'Rank the counties of CA or MI by a field such as at_risk_acres, savable_acres, queue_active_mw, solar_built_2017_2023_acres, data_coverage_score or adult_diabetes_pct.',
  'inputSchema': {'type': 'object', 'properties': {'state': {'type': 'string', 'enum': ['CA', 'MI']}, 'by': {'type': 'string', 'enum': list(core.RANK_FIELDS)}, 'n': {'type': 'integer', 'minimum': 1, 'maximum': 83}, 'ascending': {'type': 'boolean'}}, 'required': ['state']},
  'fn': lambda a: core.rank_counties(a['state'], a.get('by', 'at_risk_acres'), a.get('n', 10), a.get('ascending', False))},
 {'name': 'find_land', 'description': 'Find 1 km squares of a farmland class (at_risk, savable or safe) within a radius (max 100 km) of a point, optionally only one crop group (produce, tolerant, grazing, sensitive, fallow, other, shrub). Use savable or safe to look for solar sites that avoid high-quality farmland.',
  'inputSchema': {'type': 'object', 'properties': {'lat': {'type': 'number'}, 'lon': {'type': 'number'}, 'radius_km': {'type': 'number', 'maximum': 100}, 'land_class': {'type': 'string', 'enum': ['at_risk', 'savable', 'safe']}, 'crop_group': {'type': 'string', 'enum': list(core.FIT_KEY)}, 'max_results': {'type': 'integer', 'maximum': 50}}, 'required': ['lat', 'lon']},
  'fn': lambda a: core.find_land(a['lat'], a['lon'], a.get('radius_km', 25), a.get('land_class', 'savable'), a.get('crop_group'), a.get('max_results', 10))},
 {'name': 'state_summary', 'description': 'Headline findings for California or Michigan from the study: farmland under new solar, overlap of solar opportunity with high-quality farmland, class acres, agrivoltaic fit, queue and model skill, and data gaps.',
  'inputSchema': {'type': 'object', 'properties': {'state': {'type': 'string', 'enum': ['CA', 'MI']}}, 'required': ['state']}, 'fn': lambda a: core.state_summary(a['state'])},
 {'name': 'about', 'description': 'Methods, definitions, data sources and caveats of the AgriSolar Atlas. Call this before interpreting results for a user.',
  'inputSchema': {'type': 'object', 'properties': {}}, 'fn': lambda a: core.about()},
]
TOOL_BY = {t['name']: t for t in TOOLS}
PROTOCOLS = ('2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05')
INSTRUCTIONS = ('Answers questions about solar development pressure on farmland in California and Michigan from a peer-review-pending research model. '
                'Always state that results are screening information, give units, and mention the Michigan farmland-quality caveat when relevant.')

def _rpc(msg):
    mid, method, params = msg.get('id'), msg.get('method'), msg.get('params') or {}
    ok = lambda result: {'jsonrpc': '2.0', 'id': mid, 'result': result}
    err = lambda code, text: {'jsonrpc': '2.0', 'id': mid, 'error': {'code': code, 'message': text}}
    if method == 'initialize':
        v = params.get('protocolVersion'); v = v if v in PROTOCOLS else PROTOCOLS[0]
        return ok({'protocolVersion': v, 'capabilities': {'tools': {'listChanged': False}},
                   'serverInfo': {'name': 'agrisolar-atlas', 'version': core.VERSION}, 'instructions': INSTRUCTIONS})
    if method == 'ping': return ok({})
    if method == 'tools/list': return ok({'tools': [{k: t[k] for k in ('name', 'description', 'inputSchema')} for t in TOOLS]})
    if method == 'tools/call':
        t = TOOL_BY.get(params.get('name'))
        if not t: return err(-32602, f"Unknown tool: {params.get('name')}")
        try:
            res = t['fn'](params.get('arguments') or {})
            return ok({'content': [{'type': 'text', 'text': json.dumps(res, ensure_ascii=False)}], 'structuredContent': res, 'isError': False})
        except (ValueError, KeyError, TypeError) as e:
            return ok({'content': [{'type': 'text', 'text': f'Input error: {e}'}], 'isError': True})
    if mid is None: return None  # notification
    return err(-32601, f'Method not found: {method}')

