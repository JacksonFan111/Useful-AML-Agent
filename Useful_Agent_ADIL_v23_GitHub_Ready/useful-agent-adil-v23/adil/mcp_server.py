"""Local stdio MCP subset, compatible with the offline harness."""
import json,sys
from .catalog import NODES
from .tools import dispatch
TOOLS={v[3]:v[0] for v in NODES.values() if v[3]}
def main():
    initialized=False
    for line in sys.stdin:
        req={}
        try:
            req=json.loads(line);m=req['method'];p=req.get('params',{});rid=req.get('id')
            if rid is None:continue
            if m=='initialize':initialized=True;r=dict(protocolVersion='2025-11-25',capabilities={'tools':{}},serverInfo=dict(name='adil-python',version='0.6'))
            elif m=='ping':r={}
            elif not initialized:raise ValueError('Initialize first')
            elif m=='tools/list':r={'tools':[dict(name=n,description=l,inputSchema={'type':'object','properties':{'domain':{'type':'string'},'input':{'type':'object'},'config':{'type':'object'}},'required':['domain','input'],'additionalProperties':False}) for n,l in TOOLS.items()]}
            elif m=='tools/call':
                if p['name'] not in TOOLS:raise ValueError('Unknown tool')
                a=p['arguments'];value=dispatch(p['name'],**a);r=dict(content=[dict(type='text',text=json.dumps(value))])
            else:raise ValueError('Unknown method')
            response=dict(jsonrpc='2.0',id=rid,result=r)
        except Exception as e:response=dict(jsonrpc='2.0',id=req.get('id'),error=dict(code=-32602,message=str(e)[:250]))
        print(json.dumps(response),flush=True)
if __name__=='__main__':main()
