"""Read-only MCP interface to the public agricultural sources."""
from mcp.server.fastmcp import FastMCP
from regional import summarize, field_by_id
from terra_semantic import CAT, define, resolve
from terra_research import research
from data_checks import run_checks
app=FastMCP('TerraOps')
@app.tool()
def regional_summary(crop: str='', irrigation: str='', survey_year: int|None=None, include_mixed: bool=False)->dict:
    """Aggregate WSDA records and source acreage, with optional exact label/date filters."""
    return summarize(crop,irrigation,survey_year,include_mixed)
@app.tool()
def regional_field(wsda_id:int)->dict:
    """Inspect the public observation for one WSDA ID."""
    return field_by_id(wsda_id)
@app.tool()
def metric_catalog()->dict:
    """List canonical definitions and source scopes."""
    return CAT
@app.tool()
def define_metric(term:str)->dict:
    """Resolve a canonical term; ambiguous aliases return choices."""
    return define(term)
@app.tool()
def resolve_metric(metric_id:str,crop:str='',irrigation:str='',survey_year:int|None=None,include_mixed:bool=False)->dict:
    """Resolve a canonical metric with source, period, units and limitations."""
    return resolve(metric_id,crop,irrigation,survey_year,include_mixed)
@app.tool()
def search_documents(question:str)->dict:
    """Retrieve related curated public source notes, not generated claims."""
    return research(question)
@app.tool()
def check_data()->dict:
    """Run read-only checks on the actual bundled data."""
    return run_checks()
if __name__=='__main__': app.run(transport='stdio')
