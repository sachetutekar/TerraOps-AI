# TerraOps AI

**A governed agentic operating system prototype for regenerative agriculture**

Built by Sachet Utekar. An independent public-data prototype, not affiliated with Farmland LP, WSDA or USDA.

[Live demo](https://terraops-ai.onrender.com) · [Repository](https://github.com/sachetutekar/TerraOps-AI)

## What it does

TerraOps puts public agricultural observations and historical county statistics behind a canonical metric catalog and a read-only MCP server. A user can inspect land-use records on an interactive atlas, query supported metrics with source citations, look up public source notes and inspect reconciliation checks.

- **Overview:** WSDA acreage, records, 2025 survey coverage, land-use and irrigation charts and CSV export; USDA 2022 county agricultural economics.
- **Ask Terra:** deterministic, allowlisted natural-language lookups with explicit scope/period/units/definitions. Unsupported questions abstain.
- **Field atlas:** 8,785 real WSDA field records, crop/irrigation/survey-year selection, details, pan/zoom, optional USGS topo or aerial background, timestamped NWS airport observations. Maps and weather fall back when external services cannot be reached.
- **Research:** curated public-source notes rather than a full PDF index or generated financial advice. Optional Qwen3 evidence selection is available locally.
- **Data checks:** actual ID, area, county, summary, map and Census subtotal checks. No financial release, write action or actual farm management is implied.
- **Catalog:** canonical definitions and source-specific metric resolution, with optional WSDA filters. A LinkML schema describes the catalog; Python and SQL implement its resolvers.

## Sources and limitations

| Source | Scope | Period |
|---|---|---|
| [WSDA Agricultural Land Use](https://agr.wa.gov/departments/land-and-water/natural-resources/agricultural-land-use) | Walla Walla County attribute-filtered land-use observations; WSDACrop_2025 and WSDACrop | 2025 release; last survey dates vary |
| [USDA NASS Census of Agriculture, county profile](https://www.nass.usda.gov/Publications/AgCensus/2022/Online_Resources/County_Profiles/Washington/cp53071.pdf#page=1) | Whole county farm and economic statistics, transcribed from page 1 | 2022 |
| [USGS National Map](https://www.usgs.gov/programs/national-geospatial-program/national-map) | Interactive background, topo and aerial imagery | Imagery acquisition dates vary |
| [NWS KALW observations](https://www.weather.gov/wrh/timeseries?site=KALW) | Walla Walla airport weather | Timestamp of observation |

WSDA mapped records are not unique farms. Their acreage is a sum of reported ExactAcres, not dissolved land area or owned acreage. USDA land in farms and WSDA mapped acres are different measures and cannot be reconciled as a mismatch. Irrigation classifications are not water consumption; conservation classifications are not organic certification. The census gives historical county aggregates, not operating results of an investment firm. Weather may be recent, but the field survey and aerial imagery are snapshots, not live satellite imagery.

See `WallaWalla/README.md`, the Colab notebook, and `WallaWalla/wsda_walla_walla/provenance.json` for extraction, source archive hash and reproducibility. Third-party source data are not licensed by this project; review source redistribution terms before reuse. Font license notices are bundled.

## Run locally (Python 3.12)

Open the project in PyCharm. In its terminal:

```bash
python -m pip install -r requirements.txt
python public_app.py
```

Open http://127.0.0.1:8766. Use the same terminal environment to run checks:

```bash
python data_checks.py
python -m unittest discover -s tests -v
python WallaWalla/check_fields.py
```

## MCP and optional local LLM

```bash
python -m pip install -r requirements-mcp.txt
python mcp_server.py
```

Configure any compatible MCP client to start this script using the project's Python interpreter. Tools: `regional_summary`, `regional_field`, `metric_catalog`, `define_metric`, `resolve_metric`, `search_documents`, `check_data`. All are read-only.

If Ollama and `qwen3:1.7b` are already running on the local device:

```bash
python terra_research.py "What percentage of farms used cover crops?" --local
```

The model selects an allowlisted evidence ID; the evidence text remains source-grounded. Invalid selection or local model failure falls back to keyword retrieval. No model is hosted on Render and no paid API is required.

## Deployment

Existing Render configuration is retained: Python 3.12, requirements.txt, Gunicorn entry point `public_app:app`, one worker and two threads, `/health` health check. The public version is read-only, with no login, persistent visitor data, or API keys. Deploy the repository root. On free hosting, cold starts and external-source delays may occur.
