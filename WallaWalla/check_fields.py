"""No network, no spatial extension. Use your existing TerraOps DuckDB environment."""
from pathlib import Path
import duckdb

data = Path(__file__).resolve().parent / "wsda_walla_walla" / "inventory.parquet"
with duckdb.connect(":memory:") as db:
    db.read_parquet(str(data)).create_view("fields")
    values = db.execute("""
        SELECT count(*), count(distinct wsda_id), round(sum(ExactAcres), 2),
               count(*) filter(where survey_year = 2025),
               count(*) filter(where geometry_repaired),
               count(*) filter(where CropType = 'Grape, Wine'),
               count(*) filter(where CropType = 'Grape, Wine' and Irrigation = 'Drip'),
               count(*) filter(where CropType = 'Grape, Wine' and contains(Irrigation, 'Drip'))
        FROM fields
    """).fetchone()
    expected = (8785, 8785, 596889.71, 3026, 111, 385, 378, 380)
    if values != expected:
        raise ValueError(f"WSDA inventory changed. Expected {expected}, obtained {values}")
    print(f"Walla Walla verified: {values[0]:,} records | {values[2]:,.2f} mapped acres")
    print(f"Last surveyed in 2025: {values[3]:,} records")
    print(f"Wine grape records: {values[5]} | Drip only: {values[6]} | Including mixed: {values[7]}")
    print("Top land uses by mapped acres:")
    for kind, area in db.execute("""
        SELECT CropType, sum(ExactAcres) AS acres FROM fields
        GROUP BY CropType ORDER BY acres DESC LIMIT 5
    """).fetchall():
        print(f"  {kind}: {area:,.1f}")
