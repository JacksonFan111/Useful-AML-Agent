"""Optional official MCP adapter, not required by the HTTP workflow.
Read-only by construction. No arbitrary path or external connector access.
"""
import base64
from . import frontier,shadow

def compare_workbook(domain:str,content_b64:str,sheet:str,column:str)->dict:
    if domain!='reporting':raise ValueError('Reporting scope required')
    if len(content_b64)>16_777_216:raise ValueError('Upload budget exceeded')
    raw=base64.b64decode(content_b64,validate=True)
    if not raw or len(raw)>frontier.MAX_BYTES:raise ValueError('Upload budget exceeded')
    if not __import__('re').fullmatch(r'[A-Z]{1,3}',column):raise ValueError('Invalid column')
    r=shadow.compare(raw,sheet,column)
    return {k:v for k,v in r.items() if k!='rows'}

def main():
    from mcp.server.fastmcp import FastMCP
    server=FastMCP('adil-shadow-readonly')
    server.add_tool(compare_workbook,name='compare_workbook',description='Recompute a bounded reporting workbook formula slice; return aggregate parity only. Never writes.')
    server.run(transport='stdio')
if __name__=='__main__':main()
