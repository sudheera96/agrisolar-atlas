"""AgriSolar Atlas data core: loads the 1 km layers and county summaries and answers queries.
No heavy dependencies (pure Python + zlib), so it runs in a small serverless function.
Grid: EPSG:5070 (NAD83 / Conus Albers), 1 km cells summarised from the 250 m model grid."""
import base64, json, math, os, zlib
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('AGRISOLAR_DATA', os.path.join(HERE, '..', 'data'))
VERSION = '1.0 (2026-12-02)'
CLASS = {0: None, 1: 'safe', 2: 'savable', 3: 'at risk'}
CLASS_DEF = {'at risk': 'high-quality farmland in the top 5% of development pressure',
             'savable': 'other farmland in the top 5%, where dual use (agrivoltaics) could keep farming',
             'safe': 'land in the top 5% with little farmland'}
FIT = {0: None, 1: 'shade-benefit produce (berries, fruit, tomatoes, peppers)', 2: 'shade-tolerant crops (leafy vegetables, roots, small grains)',
       3: 'forage and grazing (hay, alfalfa, pasture)', 4: 'shade-sensitive crops (corn, soybeans, dry beans)', 5: 'fallow (habitat)',
       6: 'other crops (nuts, cotton, rice)', 7: 'shrub rangeland'}
FIT_KEY = {'produce': 1, 'tolerant': 2, 'grazing': 3, 'sensitive': 4, 'fallow': 5, 'other': 6, 'shrub': 7}
STATES = ('CA', 'MI')

# ---------- EPSG:5070 Albers equal-area (GRS80), Snyder (1987) ----------
_a, _f = 6378137.0, 1 / 298.257222101
_e2 = _f * (2 - _f); _e = math.sqrt(_e2)
_lat1, _lat2, _lat0, _lon0 = map(math.radians, (29.5, 45.5, 23.0, -96.0))
def _m(p): return math.cos(p) / math.sqrt(1 - _e2 * math.sin(p) ** 2)
def _q(p):
    s = math.sin(p)
    return (1 - _e2) * (s / (1 - _e2 * s * s) - (1 / (2 * _e)) * math.log((1 - _e * s) / (1 + _e * s)))
_m1, _m2 = _m(_lat1), _m(_lat2); _q0, _q1, _q2 = _q(_lat0), _q(_lat1), _q(_lat2)
_n = (_m1 ** 2 - _m2 ** 2) / (_q2 - _q1); _C = _m1 ** 2 + _n * _q1; _rho0 = _a * math.sqrt(_C - _n * _q0) / _n
def to_albers(lat, lon):
    rho = _a * math.sqrt(_C - _n * _q(math.radians(lat))) / _n; th = _n * (math.radians(lon) - _lon0)
    return rho * math.sin(th), _rho0 - rho * math.cos(th)
def to_latlon(x, y):
    rho = math.hypot(x, _rho0 - y); th = math.atan2(x, _rho0 - y); q = (_C - (rho * _n / _a) ** 2) / _n
    p = math.asin(q / 2)
    for _ in range(10):
        s = math.sin(p)
        p += (1 - _e2 * s * s) ** 2 / (2 * math.cos(p)) * (q / (1 - _e2) - s / (1 - _e2 * s * s) + (1 / (2 * _e)) * math.log((1 - _e * s) / (1 + _e * s)))
    return math.degrees(p), math.degrees(_lon0 + th / _n)

# ---------- data ----------
@lru_cache(maxsize=None)
def layers(st):
    j = json.load(open(os.path.join(DATA, f'api_layers_{st}.json')))
    L = {k: zlib.decompress(base64.b64decode(v)) for k, v in j['layers'].items()}
    return {'h': j['h'], 'w': j['w'], 'x0': j['x0'], 'y1': j['y1'], 'cell': j['cell_m'], 'L': L, 'fips': j['county_fips'], 'names': j['county_names']}
@lru_cache(maxsize=None)
def counties():
    return json.load(open(os.path.join(DATA, 'api_counties.json')))
@lru_cache(maxsize=None)
def stats():
    return json.load(open(os.path.join(DATA, 'state_stats.json')))

def _state_arg(state):
    if state is None: return None
    s = str(state).strip().upper()
    s = {'CALIFORNIA': 'CA', 'MICHIGAN': 'MI'}.get(s, s)
    if s not in STATES: raise ValueError('state must be CA or MI')
    return s

def _cell(st, x, y):
    d = layers(st); c = int((x - d['x0']) // d['cell']); r = int((d['y1'] - y) // d['cell'])
    return (r, c) if 0 <= r < d['h'] and 0 <= c < d['w'] else None

def _cell_info(st, r, c):
    d = layers(st); i = r * d['w'] + c; L = d['L']
    pf, pb = L['pfull'][i], L['pblind'][i]; k = L['county'][i]
    x = d['x0'] + (c + 0.5) * d['cell']; y = d['y1'] - (r + 0.5) * d['cell']; lat, lon = to_latlon(x, y)
    return {'state': st, 'cell_center': {'lat': round(lat, 4), 'lon': round(lon, 4)}, 'county': d['names'][k] if k else None, 'county_fips': d['fips'][k] if k else None,
            'class': CLASS[L['cls'][i]] or 'outside top 5% or excluded', 'main_farmland_crop_group': FIT[L['fit'][i]] or 'little farmland',
            'development_pressure_percentile': None if pf == 255 else int(pf), 'physical_opportunity_percentile': None if pb == 255 else int(pb),
            'critically_overdrafted_basin': bool(L['od'][i]) if st == 'CA' else None}

def point(lat, lon):
    """Values of the 1 km square containing a latitude/longitude point."""
    lat, lon = float(lat), float(lon); x, y = to_albers(lat, lon)
    for st in STATES:
        rc = _cell(st, x, y)
        if rc and layers(st)['L']['land'][rc[0] * layers(st)['w'] + rc[1]]:
            out = _cell_info(st, *rc); out['query'] = {'lat': lat, 'lon': lon}
            out['class_definition'] = CLASS_DEF.get(out['class'], 'not among the 5% of land under the highest development pressure, or excluded (water, urban, protected, steep or existing solar)')
            return out
    return {'query': {'lat': lat, 'lon': lon}, 'error': 'Point is outside California and Michigan (the atlas covers these two states only).'}

def county(name=None, state=None, fips=None):
    """Summary for one county, by name (with optional state) or 5-digit FIPS."""
    st = _state_arg(state); C = counties(); hits = []
    for s in STATES:
        if st and s != st: continue
        for r in C[s]:
            if (fips and r['fips'] == str(fips).zfill(5)) or (name and r['county'].lower() == str(name).lower().replace(' county', '').strip()):
                hits.append({'state': s, **r})
    if not hits: return {'error': 'County not found in California or Michigan.'}
    if len(hits) > 1: return {'error': 'Name is ambiguous; give the state (CA or MI).', 'matches': [{'state': h['state'], 'county': h['county'], 'fips': h['fips']} for h in hits]}
    h = hits[0]; h['notes'] = COUNTY_NOTES; return h

COUNTY_NOTES = ('Acres are 250 m grid cells x 15.4 acres. solar_built_2017_2023_acres counts cells at least 50% covered by arrays built 2017-2023. '
                'Pressure percentiles are county means over non-excluded land. Queue = LBNL Queued Up, solar and solar-hybrid requests through 2025. '
                'Data-coverage score (0-1) and adult diabetes prevalence (CDC PLACES 2025) are population-weighted over census tracts.')
RANK_FIELDS = ('at_risk_acres', 'savable_acres', 'safe_acres', 'solar_built_2017_2023_acres', 'queue_active_mw', 'queue_withdrawn_mw',
               'mean_pressure_pct', 'data_coverage_score', 'adult_diabetes_pct', 'overdrafted_share_of_land')
def rank_counties(state, by='at_risk_acres', n=10, ascending=False):
    """Counties of one state ranked by a field."""
    st = _state_arg(state)
    if by not in RANK_FIELDS: raise ValueError(f'by must be one of {RANK_FIELDS}')
    rows = [r for r in counties()[st] if r.get(by) is not None]
    rows.sort(key=lambda r: r[by], reverse=not ascending); n = max(1, min(int(n), 83))
    keep = ('county', 'fips', by, 'at_risk_acres', 'savable_acres', 'queue_active_mw')
    return {'state': st, 'ranked_by': by, 'ascending': bool(ascending), 'counties': [{k: r[k] for k in dict.fromkeys(keep)} for r in rows[:n]], 'notes': COUNTY_NOTES}

def find_land(lat, lon, radius_km=25, land_class='savable', crop_group=None, max_results=10):
    """1 km squares of a class (and optional crop group) within a radius of a point, nearest first."""
    cls_code = {'at risk': 3, 'at_risk': 3, 'savable': 2, 'safe': 1}.get(str(land_class).lower())
    if cls_code is None: raise ValueError('land_class must be at_risk, savable or safe')
    fit_code = None
    if crop_group:
        fit_code = FIT_KEY.get(str(crop_group).lower())
        if fit_code is None: raise ValueError(f'crop_group must be one of {list(FIT_KEY)}')
    radius_km = max(1.0, min(float(radius_km), 100.0)); x, y = to_albers(float(lat), float(lon)); found = []; total = 0
    for st in STATES:
        d = layers(st); L = d['L']; rc = _cell(st, x, y)
        c0 = int((x - d['x0']) // d['cell']); r0 = int((d['y1'] - y) // d['cell']); k = int(radius_km) + 1
        for r in range(max(0, r0 - k), min(d['h'], r0 + k + 1)):
            for c in range(max(0, c0 - k), min(d['w'], c0 + k + 1)):
                i = r * d['w'] + c
                if L['cls'][i] != cls_code or (fit_code and L['fit'][i] != fit_code): continue
                cx = d['x0'] + (c + 0.5) * d['cell']; cy = d['y1'] - (r + 0.5) * d['cell']; dist = math.hypot(cx - x, cy - y) / 1000
                if dist <= radius_km: total += 1; found.append((dist, st, r, c))
    found.sort(); out = []
    for dist, st, r, c in found[:max(1, min(int(max_results), 50))]:
        info = _cell_info(st, r, c); info['distance_km'] = round(dist, 1); out.append(info)
    return {'query': {'lat': float(lat), 'lon': float(lon), 'radius_km': radius_km, 'land_class': land_class, 'crop_group': crop_group},
            'squares_found': total, 'approx_area_note': f'{total} one-km squares contain this class (about {total * 247:,} acres of squares; the class may cover only part of each square).',
            'nearest': out}

def state_summary(state):
    st = _state_arg(state); return {'state': st, **stats()[st]}

def about():
    return {'name': 'AgriSolar Atlas API', 'version': VERSION, 'author': 'Sri Sudheera Chitipolu, University of the Cumberlands',
            'coverage': 'California and Michigan, 1 km squares summarised from a 250 m model grid (EPSG:5070)',
            'classes': CLASS_DEF, 'crop_groups': FIT,
            'methods': 'Gradient-boosted positive-unlabeled models of development pressure trained on solar built 2017-2023 (USPVDB) with 2016 predictors; '
                       'spatial 50 km block cross-validation; crop shade-response groups from Laub et al. (2022); grazing evidence from Andrew et al. (2021).',
            'sources': ['USPVDB (Fujita et al., 2023)', 'USDA NASS Cropland Data Layer 2016, 2025', 'Global Solar Atlas 2.0', 'USGS 3DEP', 'HIFLD archive (c. 2021)',
                        'PAD-US 4.1', 'California FMMP 2022', 'NRCS gNATSGO (2026)', 'CA DWR SGMA 2019', 'LBNL Queued Up (data through 2025)', 'CDC PLACES 2025', 'USDA ERS Food Access Research Atlas'],
            'caveats': ['Screening information, not site decisions: spatial cross-validation average precision is 0.37 (CA) and 0.26 (MI).',
                        'Development pressure measures resemblance to past siting, not suitability.',
                        'Cite the paper: Chitipolu, S. S. (2026). Solar Development on High-Quality Farmland and Agrivoltaic Potential in California and Michigan Using Machine Learning.']}
