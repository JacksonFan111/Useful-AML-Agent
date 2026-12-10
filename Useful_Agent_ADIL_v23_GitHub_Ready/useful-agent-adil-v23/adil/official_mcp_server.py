"""Optional official MCP v1 server; install requirements-integrations.txt first."""
from mcp.server.fastmcp import FastMCP
from .mcp_server import TOOLS
from .tools import dispatch
server=FastMCP('adil-python')
def bind(name):
    def tool(domain:str,input:dict,config:dict|None=None)->str:
        import json
        return json.dumps(dispatch(name,domain,input,config))
    tool.__name__=name
    return tool
for name,label in TOOLS.items():server.add_tool(bind(name),name=name,description=label)
if __name__=='__main__':server.run(transport='stdio')
