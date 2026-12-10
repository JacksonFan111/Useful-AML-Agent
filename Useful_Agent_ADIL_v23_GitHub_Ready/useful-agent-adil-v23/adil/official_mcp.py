"""Optional official SDK client. Each call has its own bounded stdio session."""
import asyncio, os, sys,json
class OfficialMCPConnection:
    def __enter__(self):return self
    def __exit__(self,*_):pass
    async def _request(self,tool=None,args=None):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params=StdioServerParameters(command=sys.executable,args=['-m','adil.official_mcp_server'],env={**os.environ})
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as session:
                await session.initialize()
                if tool is None:return [t.model_dump() for t in (await session.list_tools()).tools]
                r=await session.call_tool(tool,arguments=args)
                if r.isError:raise ValueError('Official MCP tool failed')
                return json.loads(r.content[0].text)
    def tools(self):return asyncio.run(asyncio.wait_for(self._request(),20))
    def call(self,tool,args):return asyncio.run(asyncio.wait_for(self._request(tool,args),20))
