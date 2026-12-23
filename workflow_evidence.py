"""Retrieve scoped, independently stored public evidence; no writes to source data."""
import json
import math
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from regional import INVENTORY, ORIGIN
from terra_semantic import METRICS, resolve
from question_router import match_question
from data_checks import run_checks

ROOT = Path(__file__).resolve().parent
ASSETS = INVENTORY.parent

def rounded(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def retrieve(question):
    matched = match_question(question)
    if not matched:
        return None
    metric, filters = matched
    m = METRICS[metric]
    if metric.startswith("census."):
        document = json.loads((ROOT/"data/census_evidence.json").read_text())
        entry = document["entries"][metric]
        evidence = {"label": entry["label"], "value": entry["value"], "unit": entry["unit"],
                    "period": document["period"], "source": document["source"], "location": "Page 1",
                    "url": document["url"], "method": document["method"]}
    else:
        # Independently read the published web-extract attributes, not the DuckDB query output.
        geo = json.loads((ASSETS/"fields.geojson").read_text())
        rows = [f["properties"] for f in geo["features"]]
        if metric == "regional.wine_drip_share":
            all_rows = [r for r in rows if r["CropType"] == "Grape, Wine"]
            n = sum(Decimal(str(r["ExactAcres"])) for r in all_rows if "Drip" in r["Irrigation"].split("/"))
            d = sum(Decimal(str(r["ExactAcres"])) for r in all_rows)
            value = rounded(100*n/d)
            detail = f"{rounded(n):,.2f} / {rounded(d):,.2f} mapped wine grape acres"
        else:
            selected = [r for r in rows if (not filters.get("crop") or r["CropType"] == filters["crop"])
                       and (not filters.get("survey_year") or r["survey_year"] == filters["survey_year"])]
            value = len(selected) if metric.endswith("records") else rounded(sum(Decimal(str(r["ExactAcres"])) for r in selected))
            detail = f"{len(selected):,} matching source records"
        evidence = {"label":m["label"], "value":value, "unit":m["unit"], "period":"WSDA 2025 release; survey dates vary",
                    "source": ORIGIN["source"], "location":"WallaWalla/wsda_walla_walla/fields.geojson",
                    "url":ORIGIN["source_url"], "method":"Independent aggregation of bundled GeoJSON source attributes; same underlying WSDA snapshot, not an external audit.",
                    "detail":detail}
    return {"metric_id":metric,"filters":filters,"evidence":evidence}

def verify(retrieved):
    result = resolve(retrieved["metric_id"],**retrieved["filters"])
    evidence = retrieved["evidence"]
    checks = run_checks()
    passed = result["status"]=="MATCH" and result.get("unit")==evidence["unit"] and math.isclose(
        float(result.get("value",0)), float(evidence["value"]), rel_tol=0, abs_tol=0.005) and checks["status"]=="PASS"
    return {"passed":passed,"metric":result,"evidence":evidence,"checks":checks["checks"],
            "note":"Census figures are compared with a separate page-1 reference transcription; WSDA figures are compared with a separate artifact of the same extract. This is consistency verification, not independent field or financial validation."}

def draft(verification):
    if not verification["passed"]:
        raise ValueError("Verification failed.")
    m = verification["metric"]
    return {"title":m["label"],"value":m["formatted"],"answer":m["answer"],"period":m["period"],
            "definition":m["formula"],"limitations":m["limitations"],"source":verification["evidence"],
            "warehouse":m["source_ref"],"catalog_version":m["catalog_version"]}
