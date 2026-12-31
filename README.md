

> **Public project showcase.** This repository contains the original project documentation, technical report, data and visual evidence. The application source, tests and deployment configuration are maintained separately in a private repository. Historical implementation and development descriptions below provide technical context; they are not runnable from this public repository.

[**Live application**](https://terraops-ai.onrender.com/) · [**Technical documentation**](Technical-Documentation.pdf) · [**Public datasets**](DATASETS.md) · [**Dashboard preview**](Dashboard.png)

# TerraOps AI

**A governed agentic operating system for regenerative agriculture**

Designed and developed by **Sachet Sandeep Utekar** as an independent agricultural intelligence and workflow automation project.

[Live application](https://terraops-ai.onrender.com) · [GitHub repository](https://github.com/sachetutekar/TerraOps-AI) · [Releases and technical documentation](https://github.com/sachetutekar/TerraOps-AI/releases)

## Why I built TerraOps AI

An AI system that answers a question is useful only when people can trust the information behind the answer. Agricultural investment and operations teams work with geospatial observations, historical statistics, weather information and, in real organizations, separate private financial and operational systems. Finding the right source, interpreting its scope, checking figures and obtaining a review can be as important as generating the answer itself.

I built TerraOps AI to explore how a governed data layer and task-specific agents can make that process more reliable. The project takes a user from a real agricultural question to a verifiable, source-backed result and, in the Workflows module, a reviewed draft with recorded decisions. The goal is to demonstrate responsible automation, not to give a model unrestricted control over data or decisions.

The public prototype uses real government agricultural data for **Walla Walla County, Washington**. It does not use fictional farm portfolios or simulated financial records.

## Real data at a glance

| Measure | Value | Source and scope |
|---|---:|---|
| Mapped land-use observations | 8,785 | WSDA 2025 release; individual survey dates vary |
| Mapped acreage | 596,889.71 acres | WSDA sum of source ExactAcres |
| Observations last surveyed in 2025 | 3,026 | WSDA 2025 release |
| Farms | 894 | USDA NASS 2022 county Census |
| Land in farms | 713,416 acres | USDA NASS 2022 county Census |
| Agricultural product sales | $778.56 million | USDA NASS 2022 historical county total |
| Farms reporting cover crops | 7% | USDA NASS 2022, published rounded percentage |

WSDA observations are not a count of unique farms or owners. USDA Census figures and WSDA mapped acreage have different definitions and coverage. County agricultural sales are not private portfolio revenue.

## Application

| Workspace | What it does |
|---|---|
| **Overview** | Agricultural indicators, land-use and irrigation summaries, source references, CSV exports and Ask Terra. |
| **Field Atlas** | Interactive map of actual WSDA field records, crop/irrigation/survey-year filters, field details, pan and zoom, optional USGS topographic/aerial background and timestamped NWS weather observations. |
| **Workflows** | Evidence retrieval, figure reconciliation, cited draft preparation, human review, execution history and conditional automatic drafting. |
| **Research** | Searches curated public-source evidence with attributable references; optional local model assistance. |
| **Catalog** | Governed business terms, canonical metric definitions, permitted filters, scope, units, calculation and source. |
| **Data checks** | Runs deterministic checks on the bundled source data and derived artifacts. |

### Ask Terra

Ask questions such as:

- How many acres of wheat are mapped in Walla Walla?
- What percentage of wine grape acreage uses drip irrigation?
- What was the market value of agricultural products sold?

Supported questions use an allowlisted route and a governed metric; they do not rely on free-form model arithmetic. Unsupported questions return an insufficient-evidence response rather than an invented number.

## System architecture

```mermaid
flowchart TD
    U["Browser workspace"] --> API["Flask application"]
    API --> Q["Question router / Research / Catalog"]
    API --> A["Typed workflow actions"]
    A --> W["Workflow engine"]
    W --> E["Evidence retrieval and reconciliation"]
    Q --> S["Semantic resolver"]
    E --> S
    S --> D["DuckDB / Parquet / Census JSON"]
    E --> G["GeoJSON / curated public-source evidence"]
    W --> H[("Isolated workflow-state database")]
    M["Local read-only MCP client"] --> S
    M --> E
    U --> X["Field Atlas: USGS context and NWS observations"]
```

The public agricultural data remains read-only. Workflow actions update only isolated demonstration state. The website and local Model Context Protocol (MCP) tools share the same semantic definitions and evidence functions.

## Governed reporting workflow

```mermaid
flowchart TD
    Q["Reporter submits a public-data question"] --> R["Research agent: retrieve scoped evidence"]
    R --> C["Check agent: reconcile value, unit and data consistency"]
    C --> P{"Evidence and checks pass?"}
    P -->|Yes| D["Draft agent: prepare cited answer"]
    D --> H{"Human reviewer decision"}
    H -->|Approve| V["Record approval and reviewed answer"]
    H -->|Reject| B["Record rejection and reason"]
    P -->|No| B
    B --> L["Record gap and reset automatic-draft qualification"]
    V --> T["Record distinct approved metric scope"]
```

| Stage | Owner | Completion criteria |
|---|---|---|
| Find evidence | Research agent | A supported question has an identifiable source and scope. |
| Check figures | Check agent | Source and canonical figures agree in value and unit; data checks pass. |
| Prepare answer | Draft agent | A checked draft includes its source, definition, period and limitations. |
| Review | Human reviewer (demo role) | Approve or reject the checked draft; record the decision and revision. |

The three preparation agents are task-specific deterministic Python functions. An optional self-hosted Qwen model can propose a supported question. It cannot invent an authoritative metric, approve an answer or bypass the typed action contract.

### Typed actions and earned autonomy

- Each transition validates the allowed action, demo role, workflow state and current revision.
- The history records the step, actor, timestamp, outcome and revision.
- Distinct verified metric scopes count toward qualification. After three distinct reviewed approvals, a reviewer can explicitly enable automatic draft preparation.
- Automatic draft preparation still requires human review. A blocked or rejected run disables automatic drafting and resets qualification.
- Unsupported questions and rejected results are recorded as gaps for a human-led improvement backlog.

For example, the wheat workflow retrieved **195,160.60 mapped acres across 1,570 records**, reconciled the source and canonical result, passed all nine consistency checks, prepared a cited draft and recorded a review decision in a local test.

## Technology

- **Application:** Python 3.12, Flask, Gunicorn, HTML, CSS, JavaScript and Canvas
- **Data:** DuckDB, Parquet, GeoJSON, CSV, JSON; GeoPandas-based geospatial preparation
- **Semantic layer:** versioned canonical metric catalog, LinkML schema, parameterized SQL and source-aware query routing
- **Agent interfaces:** FastMCP / Model Context Protocol; optional local Ollama and Qwen3 1.7B
- **Workflow storage:** transactional SQLite; optional PostgreSQL adapter
- **Visualization:** USGS National Map basemaps and NWS airport weather observations
- **Deployment:** Render

The public website does not require a hosted language model or paid inference API.

## Beneficiaries and intended value

| Team | Intended benefit |
|---|---|
| Agricultural analysts | Explore source-defined land-use and irrigation patterns without manually querying multiple files. |
| Farm operations | Identify regional context through field classifications, geography and survey information. |
| Investor relations | Prepare consistent, traceable answers and record human review. |
| Finance and accounting | Reuse the architectural pattern for metric reconciliation after connecting authorized internal data. |
| Data and AI engineering | Maintain one governed vocabulary, explicit action contracts and a feedback backlog. |

These are intended benefits. Actual time savings, financial accuracy and organizational adoption would need measurement in a supervised business pilot.

## Data sources and provenance

| Source | Scope and period |
|---|---|
| [Washington State Department of Agriculture — Agricultural Land Use](https://agr.wa.gov/departments/land-and-water/natural-resources/agricultural-land-use) | 2025 Crop Distribution inventory; WSDACrop_2025 and WSDACrop; county extraction |
| [USDA NASS — 2022 Census of Agriculture, Walla Walla County](https://www.nass.usda.gov/Publications/AgCensus/2022/Online_Resources/County_Profiles/Washington/cp53071.pdf#page=1) | Published historical county aggregates |
| [USGS National Map](https://www.usgs.gov/programs/national-geospatial-program/national-map) | Topographic and aerial basemap context; imagery acquisition dates vary |
| [National Weather Service — KALW observations](https://www.weather.gov/wrh/timeseries?site=KALW) | Timestamped Walla Walla airport observations; not field-level sensor measurements |

See [geospatial reproduction notes](WallaWalla-README.md), the extraction notebook and [provenance manifest](provenance.json) for the data preparation and source archive information.

## Validation

The December 23, 2026 local workflow build passed **27 automated tests** (19 public-data tests plus eight workflow tests) and **nine source consistency checks**. Coverage includes metric retrieval, scope and filter validation, reconciliation, unsupported questions, invalid or early approvals, stale revisions, state persistence, session isolation and automatic-drafting reset.

These results apply to the tested local build and bundled public-data snapshot. They are not proof of live-site availability, production security, independent model accuracy or enterprise deployment readiness.

## Local development

From the repository root using Python 3.12:

```bash
python -m pip install -r requirements.txt
python public_app.py
```

Open http://127.0.0.1:8766.

```bash
python data_checks.py
python -m unittest discover -s tests -v
python WallaWalla/check_fields.py
```

### Optional local MCP and model

```bash
python -m pip install -r requirements-mcp.txt
python mcp_server.py
```

Configure a compatible MCP client to launch the script with the project's Python interpreter. The eight read-only tools are: `regional_summary`, `regional_field`, `metric_catalog`, `define_metric`, `resolve_metric`, `search_documents`, `check_data` and `prepare_public_answer`.

With Ollama and `qwen3:1.7b` already running locally:

```bash
WORKFLOW_LOCAL_MODEL=1 python public_app.py
```

The optional local model proposal is constrained to the supported question contract. The hosted application does not enable this feature.

## Deployment and limitations

The Render entry point is `public_app:app`, with a `/health` check. SQLite stores session-isolated demonstration history by default. A durable database configured through `DATABASE_URL` is needed for persistence beyond ephemeral-host filesystem resets; PostgreSQL support is included, but the documented integration tests exercised SQLite.

Reporter and Reviewer are browser-selected demonstration roles, not authenticated employee accounts. No production financial warehouse, private investor documents, actual farm holdings or external sending is connected. Approval records a demonstration decision; it does not publish an investor communication. Weather uses the latest available observation and the map layers reflect source snapshots, not live satellite imagery.

Enterprise adoption would require approved internal connectors, identity and access control, staff-defined workflows, durable audit records, expanded tests and supervised validation before greater autonomy is permitted.

## Author and rights

**Sachet Sandeep Utekar** — project creator and developer.

Copyright © 2026 Sachet Sandeep Utekar, to the extent of copyrightable original contributions. All rights reserved.

No additional license is granted for original project materials by this notice. All applicable legal exceptions, GitHub platform terms and any pre-existing licenses remain in effect. Third-party software, fonts, government data and other third-party materials remain subject to their own terms and attribution requirements.

TerraOps AI is an independent public-data prototype. No affiliation with or endorsement by the data providers is implied.


### Source access

The original implementation is maintained privately by Sachet Sandeep Utekar. The public documentation, data, architecture and live demo are available for evaluation. Original application source is not licensed for redistribution by this showcase. Third-party data and other material remain governed by their own applicable licenses.
