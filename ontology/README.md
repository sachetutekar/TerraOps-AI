# TerraOps semantic layer

- `terraops.yaml` is a LinkML schema for the metric catalog and metric observations.
- `metrics.json` is its versioned catalog instance, resolved by the Python backend. Each definition binds a canonical ID, approved resolver, measurement unit, data scope, source, grain, period and limitations. Aliases are resolved within scope; ambiguous aliases fail closed.
- `terra_semantic.py` reads this catalog, resolves supported values through the existing DuckDB warehouse, WSDA inventory and curated Census source notes, and exposes read-only tools and a UI.
- The synthetic portfolio, WSDA regional inventory and 2022 Census cannot be joined or equated by the resolver. The local portfolio records remain simulated.
- Direct values from the historical Census profile are manually transcribed evidence, not live USDA statistics.

To run the built-in evaluation: `python terra_semantic.py --eval`.

Optional official LinkML check (install the free LinkML package in a separate virtual environment if desired):
```bash
linkml validate -s ontology/terraops.yaml ontology/metrics.json
```

Read-only extended MCP server: `python terra_semantic.py --mcp`. Do not expose the local prototype or its simulated role selector as production authentication.
