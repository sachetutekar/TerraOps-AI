"""Optional integration check. Run from the repository root after installing MCP."""
import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(command=sys.executable, args=['mcp_server.py'])
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert {tool.name for tool in tools.tools} == {'metric','check_investor_letter','investor_letter','regional_summary','regional_field'}
            check = await client.call_tool('check_investor_letter', {})
            assert not check.isError and 'HOLD' in check.content[0].text
            value = await client.call_tool('metric', {'name': 'certified', 'fund': 2})
            assert not value.isError and '3150' in value.content[0].text
            letter = await client.call_tool('investor_letter', {})
            assert not letter.isError and '8,450' in letter.content[0].text
            import json
            for mixed, expected in [(False, 378), (True, 380)]:
                result = await client.call_tool('regional_summary', {
                    'crop': 'Grape, Wine', 'irrigation': 'Drip', 'include_mixed': mixed})
                assert not result.isError and json.loads(result.content[0].text)['records'] == expected
            record = await client.call_tool('regional_field', {'wsda_id': 201811})
            assert not record.isError and json.loads(record.content[0].text)['crop'] == 'Apple'
            print("All five MCP tools passed.")


if __name__ == '__main__':
    asyncio.run(main())
