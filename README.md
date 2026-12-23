# TerraOps AI
**A Governed Agentic Operating System for Regenerative Agriculture**

Independent portfolio prototype by Sachet Utekar. Designed around investor-response reliability, agricultural intelligence and supervised workflows. Not affiliated with Farmland LP, WSDA or USDA. All TerraHarvest Capital portfolio records are fictional.

## Try the demo
Start with **Portfolio → Ask Terra → Reviews**. The key scenario is a Q3 investor letter reporting 8,450 certified organic acres while the governed farm register totals 8,270. The 180-acre discrepancy forces a HOLD. Follow the simulated correction workflow from Investor Relations to Farm Operations to Finance; only a separately reviewed statement can be exported. The original letter is never changed or released.

Explore **Field atlas** to inspect 8,785 mapped land-use observations in Walla Walla County. Filters distinguish crop, irrigation and survey dates. Public county records do not describe any portfolio's holdings. **Research** retrieves source notes and the synthetic investor letter. **Catalog** exposes 15 canonical metrics, with source, unit, formula and scope. Ambiguous terms such as "acres" require a scope.

## Run locally
Python 3.12, Git, and PyCharm (or any terminal) are sufficient for the public-mode app.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python public_app.py
```

Open http://127.0.0.1:8766. No API keys. The public-mode app uses deterministic question routing and real Python lookups, keyword evidence retrieval and typed action proposals, without calling a language model. The full local prototype with optional self-hosted Qwen3 uses the same backend:

```bash
# Optional: install Ollama separately, start it, and pull qwen3:1.7b.
python terra_semantic.py
```

Stop the public app first. The local app has a persistent SQLite review case and local question audit log in ~/.terraops. Only use simulated data. For the read-only MCP interface:

```bash
python -m pip install -r requirements-mcp.txt
python terra_semantic.py --mcp
```

Nine MCP tools are available, including metric definitions, scoped resolution, reconciliation, regional queries and retrieval. The local agent and MCP use shared Python query functions; the browser is not an MCP client.

## Architecture

```mermaid
flowchart LR
    A[TerraOps web interface] --> B[Python service]
    B --> C[Governance and canonical metric resolver]
    M[Local Qwen3 / MCP client] --> C
    C --> D[(DuckDB: simulated portfolio)]
    C --> E[(DuckDB: WSDA inventory)]
    B --> R[Source-note retrieval]
    B --> W[Typed action validation]
    W --> S[(SQLite review and audit)]
```

| Component | Implementation |
| --- | --- |
| UI | Custom HTML, CSS, JavaScript and interactive canvas |
| Data | Python, SQL and DuckDB over CSV and Parquet |
| Semantic contract | LinkML schema and versioned JSON catalog |
| Local model | Ollama / Qwen3 1.7B (optional, no public model API) |
| Agent tools | Read-only MCP and shared governed query functions |
| Actions | Typed command, role, revision, confirmation, fresh evidence checks |
| Deployment | Flask and Gunicorn, free-tier Render web service |

## How I checked it
Run these commands without a model or external API:

```bash
python -m unittest discover -s tests -v
python -m unittest terra_agent.test_agent -v
python terra_research.py --eval
python terra_workflow.py --eval
python terra_semantic.py --eval
```

The reference build passed 92 automated checks (21 unit tests, 7 agent checks, 17 retrieval checks, 22 workflow checks, 25 semantic checks), including wrong-role denial, stale revision denial, evidence reconciliation, invalid queries and public browser-session separation. These are deterministic regression checks, not a measured LLM accuracy score or production adoption metric. The LinkML catalog was also validated with the free LinkML CLI. 

The public service keeps reviews in a temporary SQLite database per browser session. Demo roles are not authentication. The state may disappear when the service restarts or after inactivity. No live model runs on the free service, no external messages are sent and no personal or real business data should be entered. Research uses curated source notes, not full PDF ingestion. No enterprise user study, Microsoft Fabric or dbt deployment is claimed.

## Publish on Render (free)
1. Create a GitHub repository and upload these project contents, not the ZIP.
2. In https://dashboard.render.com create a new **Web Service**, connect that repository, select Python 3 and the **Free** instance.
3. Root directory blank (repo root). Build: `pip install -r requirements.txt`. Start: `gunicorn --workers 1 --threads 2 --bind 0.0.0.0:$PORT public_app:app`. Use a single worker for session-local review state. Python version: 3.12 (already specified in .python-version).
4. Health check path: `/health`. Deploy, then open the public URL. Free apps may sleep when idle and lose demo state on restart. Do not add paid instance types, disks or model APIs.
5. Open the deployed link in a private browser window and run the three-minute walkthrough before sending it to anyone.

## Data provenance and credits
- Washington State Department of Agriculture (Natural Resources and Agricultural Sciences), [Agricultural Land Use](https://agr.wa.gov/departments/land-and-water/natural-resources/agricultural-land-use), 2025 WSDACrop_2025/WSDACrop. The original publicly downloadable geodatabase was provided by the user. The 2025 metadata includes an as-is/no-warranty notice; no express open-data license was identified there. Retain attribution and verify redistribution permissions before public posting. The release excludes the statewide archive and full-resolution GeoParquet; it includes the derived county display and query subset needed for the prototype. Source hash, count checks and transformation notes are in `WallaWalla/wsda_walla_walla/provenance.json`. The bundled notebook documents the original processing; full-resolution outputs can be reproduced locally.
- USDA NASS, 2022 Walla Walla County Census of Agriculture profile (historical source notes). Land in farms and WSDA mapped acres are distinct definitions.
- United States Geological Survey National Map provides topographic and historical aerial tile layers on demand. National Weather Service KALW observation is near-real-time when available. Neither is live satellite imagery. External service failure leaves the offline field overlay available.
- DM Sans and Fraunces fonts have bundled SIL Open Font Licenses. Third-party data and fonts are not newly licensed by this project.

## Demo question
“What is our revenue?” → `$6,740,000` Q3 simulated operating revenue, with ledger evidence.

“Can we release the Q3 investor letter?” → **HOLD**, with a 180-acre discrepancy.

“What percentage of wine grape acreage uses drip irrigation?” → **99.41%**, counting the full acreage of records labeled as mixed drip methods; not an estimate of measured water volume.

The goal is to make trusted figures and their limitations easier to inspect, not to automate investor release decisions.
