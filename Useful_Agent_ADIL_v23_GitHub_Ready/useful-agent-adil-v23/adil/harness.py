"""Typed graph executor. The graph never specifies executable commands."""
import json, os, queue, subprocess, sys, threading, time, uuid
from pydantic import BaseModel, ConfigDict, Field
from .core import Ingestion, pack, build_case, validate_case, now, sha, put, get
from .kernel import Registry, ToolContract, hookimpl, Envelope, check_input, check_value
from . import journal

from .catalog import NODES, REGISTRY, catalog
from .tools import dispatch
class Node(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id:str=Field(pattern=r'^[a-zA-Z0-9_-]{1,40}$');type:str;label:str=Field(min_length=1,max_length=80);x:float=Field(ge=0,le=10000);y:float=Field(ge=0,le=10000);config:dict=Field(default_factory=dict)
class Edge(BaseModel):
    model_config=ConfigDict(extra='forbid',populate_by_name=True)
    source:str=Field(alias='from');target:str=Field(alias='to');source_port:str='out';target_port:str='in'
class Graph(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=1,max_length=100);domain:str;nodes:list[Node]=Field(min_length=1,max_length=40);edges:list[Edge]=Field(max_length=100)

def template(d):
    pack(d); ts='trigger plan ingest reason evaluate gate shadow inspect case_preview case_check'.split(); ps=[[20,130],[225,30],[430,30],[635,30],[840,30],[1045,30],[1250,30],[1045,160],[225,270],[430,270]]
    return dict(name='Domain factory & case preview',domain=d,nodes=[dict(id=f'n{i}',type=t,label=NODES[t][0],x=ps[i][0],y=ps[i][1]) for i,t in enumerate(ts)],edges=[{'from':f'n{a}','to':f'n{b}'} for a,b in [(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(4,7),(0,8),(8,9)]])

def compile_graph(raw):
    g=Graph.model_validate(raw);pack(g.domain); ids={n.id:n for n in g.nodes};parents={n.id:{} for n in g.nodes};children={n.id:[] for n in g.nodes}
    if len(ids)!=len(g.nodes):raise ValueError('Duplicate node')
    roots=[n.id for n in g.nodes if n.type=='trigger']
    if len(roots)!=1:raise ValueError('Exactly one trigger required')
    for n in g.nodes:
        if n.type not in NODES:raise ValueError('Unknown node type')
        if n.type=='reflect':
            if set(n.config)-{'max_iterations'} or type(n.config.get('max_iterations',2)) is not int or not 1<=n.config.get('max_iterations',2)<=3:raise ValueError('Reflection budget must be 1–3')
        elif n.config:raise ValueError('Unsupported node configuration')
    for e in g.edges:
        if e.source not in ids or e.target not in ids or e.source==e.target:raise ValueError('Invalid link')
        a,b=ids[e.source],ids[e.target];out=NODES[a.type][2];expected=NODES[b.type][1].get(e.target_port)
        if out!=expected or e.source_port not in (('true','false') if a.type=='branch' else ('out',)):raise ValueError(f'Incompatible ports: {out} -> {expected}')
        if e.target_port in parents[b.id]:raise ValueError('Duplicate input port')
        parents[b.id][e.target_port]=e;children[a.id].append(b.id)
    for n in g.nodes:
        if set(parents[n.id])!=set(NODES[n.type][1]):raise ValueError('Every non-trigger node needs an input for each required port')
    degree={k:len(v) for k,v in parents.items()};ready=roots.copy();order=[]
    while ready:
        x=ready.pop(0);order.append(x)
        for y in children[x]:
            degree[y]-=1
            if degree[y]==0:ready.append(y)
    if len(order)!=len(ids):raise ValueError('Disconnected or cyclic graph')
    return g,ids,parents,order

class MCPConnection:
    """Bounded local MCP stdio subset; official SDK is an optional separate adapter."""
    def __enter__(self):
        self.p=subprocess.Popen([sys.executable,'-m','adil.mcp_server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',bufsize=1);self.q=queue.Queue();self.seq=0
        def reader():
            for line in self.p.stdout:self.q.put(line)
            self.q.put(None)
        threading.Thread(target=reader,daemon=True).start()
        try:
            self.request('initialize',dict(protocolVersion='2025-11-25',capabilities={},clientInfo=dict(name='adil',version='0.6')));self.send(dict(jsonrpc='2.0',method='notifications/initialized'));return self
        except BaseException:self.__exit__(None,None,None);raise
    def __exit__(self,*_):
        if self.p.stdin:self.p.stdin.close()
        try:self.p.wait(timeout=2)
        except subprocess.TimeoutExpired:self.p.kill();self.p.wait()
        if self.p.stdout:self.p.stdout.close()
    def send(self,v):self.p.stdin.write(json.dumps(v)+'\n');self.p.stdin.flush()
    def request(self,m,params=None):
        self.seq+=1;self.send(dict(jsonrpc='2.0',id=self.seq,method=m,params=params or {}))
        try:line=self.q.get(timeout=15)
        except queue.Empty:raise ValueError('MCP timeout')
        if line is None:raise ValueError('MCP disconnected')
        r=json.loads(line)
        if r.get('id')!=self.seq or r.get('error'):raise ValueError(r.get('error',{}).get('message','MCP response mismatch'))
        return r['result']
    def tools(self):return self.request('tools/list')['tools']
    def call(self,tool,args):
        r=self.request('tools/call',dict(name=tool,arguments=args))
        if r.get('isError'):raise ValueError('MCP tool failed')
        return json.loads(r['content'][0]['text'])

def run(raw):
    g,ids,parents,order=compile_graph(raw);out={};states={};traces=[];started=now();rid=str(uuid.uuid4());deadline=time.monotonic()+90
    from .official_mcp import OfficialMCPConnection
    connection=OfficialMCPConnection if os.environ.get('ADIL_MCP')=='official' else MCPConnection
    journal.append(rid,'run_started',domain=g.domain,graph_artifact=journal.artifact(g.model_dump(by_alias=True)))
    with connection() as mcp:
        available={t['name'] for t in mcp.tools()}
        for nid in order:
            n=ids[nid];tool=NODES[n.type][3];t=time.monotonic();row=dict(id=nid,type=n.type,tool=tool,status='running')
            journal.append(rid,'node_started',node_id=nid,node_type=n.type)
            try:
                if time.monotonic()>deadline:raise ValueError('Run time budget exhausted')
                edges=parents[nid]; blocked=any(states[e.source]!='succeeded' for e in edges.values()); inactive=any(ids[e.source].type=='branch' and out.get(e.source,{}).get('_branch')!=e.source_port for e in edges.values())
                if blocked or inactive:
                    # Failure wins over inactive branch, including propagated failures.
                    failures=any(states[e.source]=='failed' or (states[e.source]=='skipped' and not next(x for x in traces if x['id']==e.source).get('inactive',False)) for e in edges.values())
                    row.update(status='skipped',error='Upstream node did not succeed or branch inactive',inactive=not failures)
                else:
                    v={port:out[e.source] for port,e in edges.items()}; inp=v.get('in',v)
                    if n.type=='trigger':value=dict(domain=g.domain,as_of=started)
                    elif n.type=='branch':value=dict(inp,_branch='true' if inp['status']=='candidate_ready_for_human_review' else 'false')
                    else:
                        if tool not in available:raise ValueError('Tool not advertised')
                        spec=REGISTRY.get(tool);check_input(spec,inp,g.domain)
                        value=mcp.call(tool,dict(domain=g.domain,input=inp,config=n.config));check_value(spec.output_type,value,g.domain)
                    if not isinstance(value,dict) or value.get('domain',value.get('plan',{}).get('domain'))!=g.domain:raise ValueError('Invalid tool output scope')
                    out[nid]=value;row.update(status='succeeded',output=value)
            except Exception as e:row.update(status='failed',error=str(e)[:300])
            row['elapsed_ms']=round((time.monotonic()-t)*1000,2);states[nid]=row['status'];traces.append(row)
            journal.append(rid,'node_finished',node_id=nid,status=row['status'],trace_artifact=journal.artifact(row))
    result=dict(run_id=rid,domain=g.domain,graph_sha256=sha(g.model_dump(by_alias=True)),started_at=started,status='succeeded' if all(x['status']=='succeeded' or (x['status']=='skipped' and x.get('inactive')) for x in traces) else 'blocked',nodes=traces,release='not_published');put('run',rid,result);journal.append(rid,'run_finished',status=result['status'],result_artifact=journal.artifact(result));return result

