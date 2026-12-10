"""Shared node catalogue and explicit built-in contract registration."""
from .kernel import Registry, ToolContract, hookimpl
# label, named input ports, output type, MCP tool
NODES={
 'trigger':('Manual trigger',{},'context',None), 'plan':('Plan sources',{'in':'context'},'plan','plan_sources'),
 'ingest':('Ingest / hash',{'in':'plan'},'batch','ingest_sources'), 'reason':('Reason documents',{'in':'batch'},'claims','reason_documents'),
 'evaluate':('Sandbox evaluation',{'in':'claims'},'candidate','evaluate_candidate'), 'refresh':('Incremental refresh',{'in':'context'},'candidate','refresh_corpus'),
 'gate':('Review gate',{'in':'candidate'},'review','review_gate'), 'inspect':('Inspect candidate',{'in':'candidate'},'summary','inspect_candidate'),
 'shadow':('Shadow case report',{'in':'review'},'summary','shadow_report'), 'case_preview':('Active case preview',{'in':'context'},'case','preview_case'),
 'case_check':('Validate case',{'in':'case'},'summary','validate_case'), 'merge':('Merge summaries',{'left':'summary','right':'summary'},'summary','merge_summaries'),
 'branch':('Candidate ready?',{'in':'candidate'},'candidate',None), 'reflect':('Bounded reflection',{'in':'claims'},'candidate','reflect_candidate')}

class Builtins:
    @hookimpl
    def tool_contracts(self):
        return [ToolContract(name=tool,label=label,input_type=inputs.get('in','summary_pair'),output_type=output) for label,inputs,output,tool in NODES.values() if tool]
REGISTRY=Registry([Builtins()])

def catalog(): return [dict(type=k,label=v[0],input=v[1].get('in'),inputs=v[1],output=v[2],tool=v[3],outputs=['true','false'] if k=='branch' else ['out']) for k,v in NODES.items()]
