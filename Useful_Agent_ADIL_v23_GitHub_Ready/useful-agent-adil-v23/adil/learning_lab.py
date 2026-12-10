"""User-supplied synthetic documents -> scoped candidate -> shadow case -> draft feedback.
Never adds uploads to trusted manifests or operational release registry.
"""
import base64, binascii, hashlib, re, uuid
from pathlib import PurePath
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .core import ROOT, DOMAINS, Ingestion, pack, sha, rawsha, now, put, get, build_case, validate_case
from .documents import extract
MAX_BYTES=1_000_000
TENANT='local-synthetic-lab'
class Upload(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=1,max_length=120)
    content_b64:str=Field(min_length=1,max_length=1_333_340)
    kind:Literal['internal','external','precedent']='internal'
class LearnRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    domain:str
    documents:list[Upload]=Field(min_length=1,max_length=5)
class WorkRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    domain:str
    candidate_id:str=Field(min_length=1,max_length=64)
    label:str=Field(min_length=1,max_length=160)
class FeedbackRequest(WorkRequest):
    expected:Literal['match','missing']

def scope(domain):
    pack(domain);return {'tenant':TENANT,'domain':domain,'jurisdiction':'NZ'}

def learn(req):
    req=LearnRequest.model_validate(req); s=scope(req.domain); total=0; docs=[]; events=[]; seen=set()
    for f in req.documents:
        name=f.name
        if '/' in name or '\\' in name or name.startswith('.') or any(ord(x)<32 for x in name):raise ValueError('Use a plain document filename')
        try:raw=base64.b64decode(f.content_b64,validate=True)
        except (ValueError,binascii.Error):raise ValueError('Invalid document encoding')
        total+=len(raw)
        if not raw or total>MAX_BYTES:raise ValueError('Combined upload budget is 1 MB')
        suffix=PurePath(name).suffix.lower()
        if suffix not in ('.txt','.md','.pdf','.docx','.xlsx'):raise ValueError('Unsupported document type')
        digest=hashlib.sha256(raw).hexdigest(); key=(digest,f.kind)
        if key in seen:events.append({'name':name,'status':'duplicate'});continue
        seen.add(key)
        try:text=extract(raw,suffix)
        except Exception as e:raise ValueError('Document cannot be parsed: '+name) from e
        if re.search(r'ignore (?:all |previous |prior )?instructions|system prompt|send .*secret',text,re.I):raise ValueError('Instruction-like document quarantined')
        docs.append({'id':f'U-{len(docs)+1:03}','name':name,'kind':f.kind,'authority':100,'effective_from':'1900-01-01','text':text,'sha256':rawsha(text),'source_sha256':digest})
        events.append({'name':name,'status':'parsed','bytes':len(raw),'sha256':digest})
    p=pack(req.domain); canonical=p['policy']['required_type'].lower(); day=now(); engine=Ingestion()
    # Only internal uploads may propose mappings; external/precedent never silently set operational rules.
    internal=[d for d in docs if d['kind']=='internal']; claims=engine.reason(internal,day)
    foreign=set()
    gold=engine.load('gold.json')
    for d,g in gold.items():
        if d==req.domain:continue
        foreign.update(g['baseline']);foreign.update(x['input'].lower() for x in g['development']+g['heldout'] if x['expected'])
    mapping={canonical:canonical}; blocked=[]
    for c in claims:
        if c['status']=='conflict':blocked.append({'subject':c['subject'],'reason':'conflicting uploaded claims'});continue
        if c['kind']!='alias':continue
        if c['value']!=canonical or c['subject'] in foreign:blocked.append({'subject':c['subject'],'reason':'outside selected domain contract or known cross-domain label'});continue
        mapping[c['subject']]=canonical
    if blocked:mapping={canonical:canonical}
    evaluation={k:{'baseline':engine.score({canonical:canonical},gold[req.domain][k]),'candidate':engine.score(mapping,gold[req.domain][k])} for k in ('development','heldout','regression')}
    # No raw upload text persisted. Cited excerpts may contain text; local synthetic-only use.
    cid=str(uuid.uuid4()); result={'id':cid,'scope':s,'status':'blocked' if blocked else 'draft_only','mapping':mapping,'claims':claims,'blocked':blocked,'sources':[{k:v for k,v in d.items() if k!='text'} for d in docs],'events':events,'evaluation':evaluation,'external_review':[{'source_id':d['id'],'name':d['name'],'reason':'Review applicability and authority; not operational knowledge.'} for d in docs if d['kind']!='internal'],'created_at':day,'publication':'not_published'}
    put('upload_candidate',cid,result);return result

def load_candidate(req):
    s=scope(req.domain); c=get('upload_candidate',req.candidate_id)
    if not c or c['scope']!=s:raise ValueError('Candidate does not exist in selected scope')
    if c['status']!='draft_only':raise ValueError('Candidate is blocked; resolve source conflicts first')
    return c

def work(req):
    req=WorkRequest.model_validate(req); c=load_candidate(req); label=req.label.strip()
    if not label:raise ValueError('Evidence label is empty')
    e=[{'type':label,'text':'Synthetic evidence label only','attributes':{}}]
    base=build_case(req.domain,e); refined=build_case(req.domain,e,c['mapping'])
    if not validate_case(base) or not validate_case(refined):raise ValueError('Shadow case integrity failure')
    return {'candidate_id':c['id'],'scope':c['scope'],'label':label,'baseline_matches':len(base['findings'][0]['evidence_ids']),'candidate_matches':len(refined['findings'][0]['evidence_ids']),'finding':refined['findings'][0],'status':'human_review_required','publication':'not_published'}

def feedback(req):
    req=FeedbackRequest.model_validate(req); r=work(WorkRequest(domain=req.domain,candidate_id=req.candidate_id,label=req.label)); actual='match' if r['candidate_matches'] else 'missing'
    d={'id':str(uuid.uuid4()),'candidate_id':req.candidate_id,'scope':r['scope'],'label':r['label'],'expected':req.expected,'actual':actual,'status':'draft_only','error_category':'none' if actual==req.expected else 'mapping_disagreement','next_action':'Independent domain review; add approved regression example; refine only affected mapping.'}
    put('upload_feedback',d['id'],d);return d

class RefineRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    domain:str
    feedback_id:str=Field(min_length=1,max_length=64)

def refine(req):
    """A surgical, reversible draft suppression only; positive assertions require new source evidence."""
    req=RefineRequest.model_validate(req); s=scope(req.domain); f=get('upload_feedback',req.feedback_id)
    if not f or f['scope']!=s:raise ValueError('Feedback does not exist in selected scope')
    c=load_candidate(WorkRequest(domain=req.domain,candidate_id=f['candidate_id'],label=f['label'])); label=f['label'].lower()
    if f['actual']==f['expected']:return {'status':'no_change','candidate_id':c['id'],'reason':'The expectation already matches the result.'}
    canonical=pack(req.domain)['policy']['required_type'].lower()
    if f['expected']=='match':return {'status':'source_required','candidate_id':c['id'],'reason':'A new supported definition is required; feedback alone cannot create a mapping.'}
    if label==canonical:return {'status':'owner_review_required','candidate_id':c['id'],'reason':'The canonical definition belongs to the domain contract; cannot suppress it.'}
    mapping=dict(c['mapping']);mapping.pop(label,None); engine=Ingestion();gold=engine.load('gold.json')[req.domain]
    scores={k:{'baseline':engine.score(c['mapping'],gold[k]),'candidate':engine.score(mapping,gold[k])} for k in ('development','heldout','regression')}
    # Never silently accept a regression; keep proposal inspectable.
    blocked=any(v['candidate']['correct']<v['baseline']['correct'] for v in scores.values())
    child={**c,'id':str(uuid.uuid4()),'parent_id':c['id'],'created_at':now(),'mapping':mapping,'evaluation':scores,'status':'blocked' if blocked else 'draft_only','suppressed':[{'label':label,'feedback_id':f['id'],'reason':'User disputes mapping; suppression is a draft, not an approved definition.'}],'blocked':[{'subject':label,'reason':'Regression fixture score decreased'}] if blocked else []}
    put('upload_candidate',child['id'],child)
    return {'status':child['status'],'candidate_id':child['id'],'parent_id':c['id'],'candidate':child,'reason':'Suppression proposal evaluated against frozen fixtures; never published.'}
