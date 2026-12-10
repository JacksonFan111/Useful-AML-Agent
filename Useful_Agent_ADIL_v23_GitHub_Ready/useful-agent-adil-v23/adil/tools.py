"""MCP service layer; no dependency on graph scheduling or UI."""
import uuid
from .core import Ingestion, pack, build_case, validate_case, put, get
from .catalog import REGISTRY
from .kernel import Envelope, check_input, check_value
# Trusted local dispatcher used by both MCP transports. Never accepts arbitrary commands.
def _dispatch(name,domain,input,config=None):
    d=domain
    pack(d);i=Ingestion();config=config or {}
    if name=='merge_summaries':
        if set(input)!= {'left','right'} or any(v.get('domain')!=d for v in input.values()):raise ValueError('Invalid merge scope')
        return dict(domain=d,summary=input,release='not_published')
    scope=input.get('domain',input.get('plan',{}).get('domain',input.get('batch',{}).get('plan',{}).get('domain')))
    if scope!=d:raise ValueError('Cross-domain input')
    if name=='plan_sources':return i.plan(d,input['as_of'])
    if name=='ingest_sources':return i.ingest(input)
    if name=='reason_documents':
        fresh=i.ingest(i.plan(d,input['plan']['as_of']))
        if fresh!=input:raise ValueError('Source batch differs from trusted re-ingestion')
        return dict(domain=d,batch=input,claims=i.reason(input['documents'],input['plan']['as_of']))
    if name in ('evaluate_candidate','reflect_candidate'):
        b=input['batch'];fresh=i.ingest(i.plan(d,b['plan']['as_of']))
        if b!=fresh:raise ValueError('Source batch differs from trusted re-ingestion')
        r=i.evaluate(d,b,input['claims'])
        if not r['evidence_valid']:raise ValueError('Claim validation failed')
        if name=='reflect_candidate':
            limit=config.get('max_iterations',2)
            if type(limit) is not int or not 1<=limit<=3:raise ValueError('Invalid reflection budget')
            r['reflection']={'budget':limit,'passes':1,'stop':'candidate evaluated; deterministic extraction cannot improve without new evidence'}
        r['candidate_id']=str(uuid.uuid4());put('candidate',r['candidate_id'],r);return r
    if name=='refresh_corpus':
        r=i.refresh(d,input['as_of']);r['candidate_id']=str(uuid.uuid4());put('candidate',r['candidate_id'],r);return r
    if name=='review_gate':
        # Reject injected or edited candidate payloads; branch metadata is transport-only.
        stored=get('candidate',input.get('candidate_id',''))
        if not stored or stored!={k:v for k,v in input.items() if k!='_branch'}:raise ValueError('Candidate is not a recorded evaluation')
        if input.get('status')!='candidate_ready_for_human_review' or input.get('evidence_valid') is not True or input.get('active_pack_unchanged') is not True or input.get('release')!='not_published':raise ValueError('Candidate blocked; no release')
        r=dict(domain=d,status='awaiting_human_review',release='not_published',case_preview=input['case_preview'],snapshot_sha256=input['snapshot_sha256'],review_id=str(uuid.uuid4()));put('review_packet',r['review_id'],r);return r
    if name=='inspect_candidate':return dict(domain=d,status=input['status'],heldout_before=input['heldout_before'],heldout_after=input['heldout_after'],claims=len(input['claims']),release='not_published')
    if name=='shadow_report':
        if get('review_packet',input.get('review_id',''))!=input:raise ValueError('Review packet is not recorded')
        return dict(domain=d,status=input['status'],case_preview=input['case_preview'],release='not_published')
    if name=='preview_case':return build_case(d)
    if name=='validate_case':
        if not validate_case(input):raise ValueError('Invalid case')
        return dict(domain=d,status='awaiting_review',findings=input['findings'],persisted=False)
    raise ValueError('Unknown tool')


def dispatch(name,domain,input,config=None):
    spec=REGISTRY.get(name); e=Envelope(domain=domain,input=input,config=config or {})
    if name in ('review_gate','inspect_candidate'):
        stored=get('candidate',e.input.get('candidate_id',''))
        if not stored or stored!={k:v for k,v in e.input.items() if k!='_branch'}:raise ValueError('Candidate is not a recorded evaluation')
    check_input(spec,e.input,e.domain)
    if name!='reflect_candidate' and e.config:raise ValueError('Unsupported tool configuration')
    if name=='reflect_candidate' and set(e.config)-{'max_iterations'}:raise ValueError('Unsupported reflection configuration')
    value=_dispatch(name,e.domain,e.input,e.config)
    return check_value(spec.output_type,value,e.domain)
