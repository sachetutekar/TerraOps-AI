# TerraOps engineering rules
- Preserve the original design and keep the UI simple.
- Serve only attributed public data; do not generate fictional financial, ownership or certification records.
- Preserve source periods and scopes. Never conflate WSDA mapped records/acres with USDA farm count/land in farms.
- Compute numeric WSDA results with the governed SQL layer. Reuse the single census JSON for published aggregates.
- Prefer explicit abstention to guessing. MCP and public API are read-only.
- Run unit tests and data checks before deployment. Do not use paid APIs or secrets.
