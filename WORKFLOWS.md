# TerraOps AI — Workflows

## Purpose
A public-data reporting assistant for agriculture analysts and investor relations. It shows how a routine question can move from documented evidence to a canonical metric, consistency check, cited draft, and human decision without permitting an AI model to invent numbers or publish a response. The demonstration uses only Walla Walla County public agricultural records, not Farmland LP's holdings, financial statements, investors or employees.

## Scope
- WSDA 2025 Crop Distribution (8,785 observations, 596,889.71 mapped acres; survey dates vary).
- USDA NASS 2022 Census of Agriculture county profile (historical aggregate measures).
- Public Questions: allowlisted routes in `question_router.py`. Unknown questions stop and enter a backlog. The catalog supports additional structured metrics separately.
- The research, check and draft agents are deterministic task-specific Python functions. The optional local Qwen model proposes a supported question, not a fact, action outcome or authorization.
- No private portfolio data, real investor records, real user accounts, live accounting warehouse or document connector is included. Selected USDA document entries are structured reference evidence rather than a searchable ingestion of every document.

## Demo walkthrough
1. Open **Workflows**. Keep the **Reporter** demo role.
2. Choose “How many acres of wheat are mapped in Walla Walla?” and start.
3. Run each of the three preparation steps. Inspect the source (195,160.60 mapped acres), all nine data consistency checks and the cited answer.
4. Switch to **Reviewer**; approve the answer or reject with a reason. Approval is a local demo record only. Copy the approved answer; nothing is sent externally.
5. Repeat with the wine-drip-share and 2022 agricultural product-sales questions. These are three distinct scopes.
6. In Reviewer mode, enable automatic drafts. Switch back to Reporter and start another supported question; preparation runs automatically, but approval still requires the Reviewer role.
7. Try an unsupported question; it blocks and records the gap. A blocked or rejected run disables automatic drafts and resets the distinct-scope gate.
8. Refresh and inspect saved history. Export history as JSON.

## Workflow architecture
| Step | Owner | Completion criterion | Action |
|---|---|---|---|
| Find evidence | Research agent | Supported term and scoped source exist | Retrieve source evidence |
| Check figures | Check agent | Source and canonical value/unit agree, nine checks pass | Reconcile |
| Prepare answer | Draft agent | Verified result with source, definition, period and limitations | Create cited draft |
| Review | Reviewer | Decision recorded against checked draft revision | Approve or reject |

Browser -> Flask typed-action validator -> transactional workflow engine -> evidence and semantic resolver -> DuckDB/GeoJSON or Census reference -> immutable source data. Only the isolated workflow-state database changes. The workflow log records time, step, actor, outcome and revision. Source consistency checks are not independent audits of agriculture or finances.

## Persistence and deployment
The website keeps the same Render entry point (`public_app:app`); no new paid model API. SQLite is the default: `runtime/workflows.sqlite` (ignored by Git). Sessions are isolated by an HTTP-only random browser cookie. Reopening the same browser within the retention window recovers state when the database still exists. The demo permits up to 30 runs per browser; inactive sessions are eligible for pruning after 30 days. Download history if you need a record.

**Render free web service:** its local filesystem is ephemeral; SQLite may be lost after restart, spin-down or redeploy. For persistence through those events, provision a PostgreSQL database with durable storage and configure the Render service environment variable `DATABASE_URL`. Keep credentials out of Git and the browser. Check the provider's current free plan limitations. No database provider is provisioned by this update. PostgreSQL adapter included; only SQLite was integration-tested here. Do not claim durable hosting until configured and tested.

Public demo roles are selected in the browser, not actual identity or role authorization. The engine validates the action shape, role string, workflow state and revision, but cannot determine real staff identity. All sessions are independent; no shared employee task queue. The demo is for public questions only. Actual enterprise data requires authenticated accounts, role/record authorization, durable append-only audit records, document-level access policies, approved data connectors, security and performance review, and real business-owner sign-off.

## Run locally
From the Git repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python public_app.py
```

Open http://127.0.0.1:8766. The standalone HTML snapshot does not include a functional backend for workflow actions.

## Optional self-hosted model (local only)
With Ollama running on your Mac and `qwen3:1.7b` installed, run:
```sh
WORKFLOW_LOCAL_MODEL=1 python public_app.py
```
In Workflows, enter a public question; select “Suggest question with local Qwen.” Inspect the proposed supported question and explicitly start it. The response must match the enumerated contract; invalid responses stop. The public Render version has this model option disabled; no external inference calls.

## Read-only MCP
The new `prepare_public_answer(question)` tool returns checked evidence and a draft for human review. It cannot change workflow state or approve decisions. Install optional MCP dependencies locally with `python -m pip install -r requirements-mcp.txt`; launch using the existing stdio configuration. Website and MCP share the question router, source evidence and semantic resolver.

## Tests and future scope
Run `python -m unittest discover -s tests -v`. Tests cover the existing dashboard, known real-data answers, reconciliation, approval gating, unknown questions, role checks, stale revisions, browser-session isolation, and autonomy reset. The backlog is recorded, not automatically turned into code or tests; a data owner must approve new metrics and add regression cases before release.

The next enterprise step is to observe an actual IR workflow, build a staff-approved question test set, ingest approved investor documents with permission-aware retrieval, reconcile every financial claim against the internal warehouse, and measure time-to-answer and verified accuracy in a supervised pilot. Do not use county sales as portfolio revenue.
