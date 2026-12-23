"""Optional read-only local MCP interface, uses stdio."""
from mcp.server.fastmcp import FastMCP
from regional import summarize, field_by_id
from warehouse import get_metric, reconcile, load

app = FastMCP('TerraOps')


@app.tool()
def metric(name: str, fund: int = 0) -> dict:
    """Fictional portfolio only. Look up acres, certified, transition, farms, revenue, expenses or noi. Fund 0 means all."""
    return get_metric(name, fund)


@app.tool()
def check_investor_letter() -> dict:
    """Compare certified acres in the Q3 investor letter to the farm register. HOLD prevents release."""
    return reconcile()


@app.tool()
def investor_letter() -> str:
    """Read the synthetic portfolio investor letter, Q3 2026 page 2."""
    return load()['letter']



@app.tool()
def regional_summary(crop: str = '', irrigation: str = '', survey_year: int | None = None,
                     include_mixed: bool = False) -> dict:
    """WSDA Walla Walla County only. For wine grapes use crop='Grape, Wine'. Use irrigation='Drip'
    with include_mixed=False for exact labels, True for combinations. Omit filters for all.
    Survey year means last survey. Never attribute these records to an investment fund."""
    return summarize(crop, irrigation, survey_year, include_mixed)


@app.tool()
def regional_field(wsda_id: int) -> dict:
    """Inspect a regional WSDA record ID from the atlas. Returns no ownership data."""
    return field_by_id(wsda_id)


if __name__ == '__main__':
    app.run(transport='stdio')
