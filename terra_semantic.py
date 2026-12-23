"""Canonical, read-only public metrics. Dates and source scopes are explicit."""
from pathlib import Path
import json
import re
from functools import lru_cache
import duckdb
from regional import summarize, INVENTORY, ORIGIN

ROOT = Path(__file__).resolve().parent
CAT = json.loads((ROOT / 'ontology/metrics.json').read_text())
CENSUS = json.loads((ROOT / 'data/census_2022.json').read_text())
METRICS = {m['metric_id']: m for m in CAT['metrics']}

def define(term):
    q = term.lower().strip()
    matches = [m for m in CAT['metrics'] if q in [m['metric_id'], m['label'].lower(), *m['aliases']]]
    return {'status': 'MATCH' if len(matches) == 1 else 'AMBIGUOUS' if matches else 'NO MATCH',
            'matches': matches}

def resolve(metric_id, crop='', irrigation='', survey_year=None, include_mixed=False):
    if metric_id not in METRICS:
        return {'status': 'NO MATCH', 'answer': 'Choose a canonical metric from the Catalog.'}
    m = METRICS[metric_id]
    filters = bool(crop or irrigation or survey_year is not None or include_mixed)
    if metric_id.startswith('census.'):
        if filters:
            return {'status': 'SCOPE MISMATCH', 'answer': 'County Census totals cannot be filtered by WSDA field labels.'}
        value = CENSUS[metric_id.split('.')[1]]
        detail = 'Walla Walla County · 2022 Census of Agriculture'
    elif metric_id == 'regional.wine_drip_share':
        if filters:
            return {'status': 'SCOPE MISMATCH', 'answer': 'This metric has a fixed scope: all mapped wine grapes, including mixed drip labels.'}
        total = summarize('Grape, Wine')
        part = summarize('Grape, Wine', 'Drip', include_mixed=True)
        value = round(100 * part['mapped_acres'] / total['mapped_acres'], 2)
        detail = f"{part['mapped_acres']:,.2f} of {total['mapped_acres']:,.2f} mapped wine grape acres; entire mixed-label records included"
    else:
        r = summarize(crop, irrigation, survey_year, include_mixed)
        if not r['records']:
            return {'status': 'NO MATCH', 'answer': 'No matching WSDA records. Check the filters.'}
        value = r["records" if metric_id == "regional.mapped_records" else "mapped_acres"]
        detail = f"Crop/land use: {r['crop']} · Irrigation: {r['irrigation']}" + (' including mixed' if include_mixed else '')
        if survey_year is not None:
            detail += f' · Last survey year {survey_year}'
        detail += f" · {r['records']:,} matching records"
    unit = m['unit']
    formatted = f"${value:,.0f}" if unit == 'USD' else f"{value:,.2f}%" if unit == 'percent' and not isinstance(value,int) else f"{value}%" if unit == 'percent' else f"{value:,.2f} acres" if unit == 'acre' else f"{value:,}"
    return {**m, 'status': 'MATCH', 'value': value, 'formatted': formatted, 'detail': detail,
            'answer': f"{m['label']}: {formatted}. {detail}.", 'catalog_version': CAT['version']}

@lru_cache(maxsize=1)
def dashboard():
    with duckdb.connect(':memory:') as db:
        db.read_parquet(str(INVENTORY)).create_view('fields')
        crop_rows = db.execute('SELECT CropType, count(*), round(sum(ExactAcres),2) FROM fields GROUP BY CropType ORDER BY sum(ExactAcres) DESC, CropType').fetchall()
        year_rows = db.execute('SELECT survey_year, count(*), round(sum(ExactAcres),2) FROM fields GROUP BY survey_year ORDER BY survey_year DESC').fetchall()
    r = summarize()
    return {'mapped_acres': r['mapped_acres'], 'mapped_records': r['records'], 'survey_2025': summarize(survey_year=2025)['records'],
            'crops': [{'label': c, 'records': n, 'acres': a} for c,n,a in crop_rows],
            'irrigation': sorted(r['by_irrigation'], key=lambda x: -x['mapped_acres']),
            'years': [{'label': y, 'records': n, 'acres': a} for y,n,a in year_rows],
            'source': ORIGIN, 'census': CENSUS, 'catalog': CAT}
