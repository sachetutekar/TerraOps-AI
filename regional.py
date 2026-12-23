"""Read-only DuckDB access to WSDA. No joins to the fictional fund warehouse."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent / 'WallaWalla'
INVENTORY = ROOT / 'wsda_walla_walla' / 'inventory.parquet'
ORIGIN = {
    'scope': 'Walla Walla County, Washington · regional land-use records',
    'source': 'WSDA 2025 Crop Distribution · WSDACrop_2025 + WSDACrop',
    'source_url': 'https://agr.wa.gov/departments/land-and-water/natural-resources/agricultural-land-use',
    'limits': 'Survey dates vary. No ownership, fund, organic status or water volume is established.',
}


def summarize(crop: str = '', irrigation: str = '', survey_year: int | None = None,
              include_mixed: bool = False) -> dict:
    """A blank value means all. Mixed matches are exact tokens in slash-separated labels."""
    crop, irrigation = crop.strip(), irrigation.strip()
    if include_mixed and (not irrigation or '/' in irrigation):
        raise ValueError('Supply one irrigation method to include mixed methods.')
    clauses, args = [], []
    if crop:
        clauses.append('lower(CropType) = lower(?)')
        args.append(crop)
    if irrigation:
        clauses.append("list_contains(string_split(lower(Irrigation), '/'), lower(?))"
                       if include_mixed else 'lower(Irrigation) = lower(?)')
        args.append(irrigation)
    if survey_year is not None:
        if type(survey_year) is not int or not 2002 <= survey_year <= 2025:
            raise ValueError('Use a survey year between 2002 and 2025.')
        clauses.append('survey_year = ?')
        args.append(survey_year)
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    with duckdb.connect(':memory:') as db:
        db.read_parquet(str(INVENTORY)).create_view('fields')
        n, acres, first, last = db.execute(
            'SELECT count(*), round(sum(ExactAcres),2), min(survey_year), max(survey_year) FROM fields'
            + where, args).fetchone()
        groups = db.execute('SELECT Irrigation, count(*), round(sum(ExactAcres),2) FROM fields'
                            + where + ' GROUP BY Irrigation ORDER BY count(*) DESC, Irrigation', args).fetchall()
    return {**ORIGIN, 'crop': crop or 'All', 'irrigation': irrigation or 'All',
            'include_mixed': include_mixed, 'survey_year': survey_year,
            'records': n, 'mapped_acres': acres, 'first_survey_year_in_result': first,
            'last_survey_year_in_result': last,
            'status': 'MATCH' if n else 'NO MATCH · check labels and dates',
            'by_irrigation': [{'label': k, 'records': v, 'mapped_acres': a} for k, v, a in groups]}


def field_by_id(wsda_id: int) -> dict:
    with duckdb.connect(':memory:') as db:
        db.read_parquet(str(INVENTORY)).create_view('fields')
        row = db.execute('''SELECT wsda_id, CropType, Irrigation, round(ExactAcres,2),
                            strftime(LastSurveyDate, '%Y-%m-%d'), geometry_repaired
                            FROM fields WHERE wsda_id = ?''', [wsda_id]).fetchone()
    if row is None:
        return {**ORIGIN, 'status': 'NO MATCH', 'wsda_id': wsda_id}
    return {**ORIGIN, 'status': 'MATCH', **dict(zip(
        ['wsda_id', 'crop', 'irrigation', 'mapped_acres', 'last_survey', 'geometry_repaired'], row))}
