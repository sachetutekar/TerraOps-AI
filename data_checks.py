"""Actual consistency checks for the bundled source snapshot; no source files are mutated."""
import csv
import json
import math
from pathlib import Path
import duckdb
from regional import INVENTORY
from terra_semantic import CENSUS

ROOT = INVENTORY.parent

def run_checks():
    checks = []
    def check(name, passed, detail):
        checks.append({'name': name, 'status': 'PASS' if passed else 'REVIEW', 'detail': detail})
    prov = json.loads((ROOT/'provenance.json').read_text())
    with duckdb.connect(':memory:') as db:
        db.read_parquet(str(INVENTORY)).create_view('fields')
        n, ids, area, recent, bad_county, bad_area = db.execute("""
          SELECT count(*), count(distinct wsda_id), sum(ExactAcres),
                 count(*) FILTER(WHERE survey_year=2025),
                 count(*) FILTER(WHERE County IS DISTINCT FROM 'Walla Walla'),
                 count(*) FILTER(WHERE ExactAcres IS NULL OR NOT isfinite(ExactAcres) OR ExactAcres<0)
          FROM fields
        """).fetchone()
        check('Inventory record count', n == ids == prov['matched_records'], f'{n:,} records; {ids:,} distinct IDs; extraction manifest: {prov["matched_records"]:,}.')
        check('Mapped acreage reconciliation', math.isclose(area, prov['summed_exact_acres'], abs_tol=.005, rel_tol=0), f'SQL: {area:,.2f} acres; extraction manifest: {prov["summed_exact_acres"]:,.2f} acres.')
        check('County scope and valid acreage', bad_county == bad_area == 0, f'{bad_county} out-of-county records; {bad_area} missing or invalid acreage values.')
        check('2025 survey coverage', recent == prov['survey_2025'], f'{recent:,} records last surveyed in 2025; extraction manifest: {prov["survey_2025"]:,}.')
        expected = {r[0]:r[1:] for r in db.execute('SELECT wsda_id,CropType,Irrigation,survey_year,ExactAcres FROM fields').fetchall()}
        features=json.loads((ROOT/'fields.geojson').read_text())['features']
        geo={f['properties']['wsda_id']: f['properties'] for f in features}
        def equal(key, val):
            p=geo[key]
            return val[:3] == (p['CropType'],p['Irrigation'],p['survey_year']) and math.isclose(val[3],p['ExactAcres'],abs_tol=1e-7,rel_tol=0)
        parity = len(features)==len(geo)==n and geo.keys()==expected.keys() and all(equal(k,v) for k,v in expected.items())
        check('Map-to-warehouse parity', parity, f'{len(features):,} GeoJSON features compared by field ID, crop, irrigation, survey year and source acreage.')
        for column,name in [('CropType','Land-use summary'),('Irrigation','Irrigation summary'),('survey_year','Survey-year summary')]:
            result = {str(k):(v,a) for k,v,a in db.execute(f'SELECT {column},count(*),sum(ExactAcres) FROM fields GROUP BY {column}').fetchall()}
            with (ROOT/f'{column}_summary.csv').open(newline='') as f:
                rows = list(csv.DictReader(f))
            matching = len(rows)==len(result) and {r[column] for r in rows}==result.keys() and all(int(r['records'])==result[r[column]][0] and math.isclose(float(r['mapped_acres']),result[r[column]][1],abs_tol=.005,rel_tol=0) for r in rows)
            check(name, matching, f'{len(rows)} groups compared to independent SQL totals (0.005-acre tolerance).')
    check('Census land-use subtotal', sum(CENSUS[k] for k in ('cropland','pastureland','woodland','other_land'))==CENSUS['land_in_farms'], '2022 USDA reported land-use categories compared to the same profile total.')
    return {'status':'PASS' if all(c['status']=='PASS' for c in checks) else 'REVIEW', 'checks':checks,
            'note':'Checks reconcile bundled source extracts and internal consistency. They do not independently recertify the state survey or prove ownership, organic certification or financial performance.'}

if __name__=='__main__':
    result=run_checks()
    print(json.dumps(result,indent=2))
    raise SystemExit(result['status']!='PASS')
