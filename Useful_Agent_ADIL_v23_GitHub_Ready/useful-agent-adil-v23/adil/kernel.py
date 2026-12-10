"""Small, versioned kernel ABI. Trusted, explicitly registered extensions only."""
from typing import Protocol
from pydantic import BaseModel, ConfigDict, Field
import pluggy

ABI='adil.tool/1'
class Envelope(BaseModel):
    model_config=ConfigDict(extra='forbid')
    domain:str=Field(min_length=1,max_length=40)
    input:dict
    config:dict=Field(default_factory=dict)

class Transport(Protocol):
    def tools(self)->list: ...
    def call(self,tool:str,args:dict)->dict: ...

hookspec=pluggy.HookspecMarker('adil')
hookimpl=pluggy.HookimplMarker('adil')
class Spec:
    @hookspec
    def tool_contracts(self):
        """Return an iterable of trusted ToolContract instances."""

class ToolContract(BaseModel):
    model_config=ConfigDict(frozen=True,extra='forbid')
    name:str
    label:str
    input_type:str
    output_type:str
    abi:str=ABI

class Registry:
    def __init__(self,plugins):
        pm=pluggy.PluginManager('adil');pm.add_hookspecs(Spec)
        for plugin in plugins:pm.register(plugin)
        self.contracts={}
        for group in pm.hook.tool_contracts():
            for spec in group:
                if spec.name in self.contracts or spec.abi!=ABI:raise ValueError('Duplicate or incompatible tool contract')
                self.contracts[spec.name]=spec
    def get(self,name):
        if name not in self.contracts:raise ValueError('Unknown tool')
        return self.contracts[name]
    def manifest(self):return [s.model_dump() for s in sorted(self.contracts.values(),key=lambda s:s.name)]

# Required structural fields, checked at the transport boundary. Domain functions
# perform the deeper evidence, freshness and policy validation.
FIELDS={'context':{'domain','as_of'},'plan':{'domain','as_of','selected','skipped','budget'},
 'batch':{'documents','ledger','events','plan'},'claims':{'domain','batch','claims'},
 'candidate':{'domain','status','claims','candidate_id','snapshot_sha256','candidate_mapping','release'},
 'review':{'domain','status','case_preview','snapshot_sha256','release'},
 'case':{'domain','id','evidence','findings','policy','pack_sha256'},'summary':{'domain'}}

def check_value(kind,value,domain):
    if not isinstance(value,dict) or not FIELDS[kind].issubset(value):raise ValueError('Invalid '+kind+' contract')
    scope=value.get('domain') if kind!='batch' else (value.get('plan') or {}).get('domain')
    if scope!=domain:raise ValueError('Cross-domain input/output')
    for k in ('documents','events','claims','selected','skipped','evidence','findings','case_preview'):
        if k in FIELDS[kind] and not isinstance(value[k],list):raise ValueError('Invalid array '+k)
    for k in ('plan','ledger','batch','budget','candidate_mapping','policy'):
        if k in FIELDS[kind] and not isinstance(value[k],dict):raise ValueError('Invalid object '+k)
    return value

def check_input(spec,value,domain):
    if spec.input_type=='summary_pair':
        if not isinstance(value,dict) or set(value)!= {'left','right'}:raise ValueError('Invalid merge scope')
        for item in value.values():check_value('summary',item,domain)
    else:check_value(spec.input_type,value,domain)
