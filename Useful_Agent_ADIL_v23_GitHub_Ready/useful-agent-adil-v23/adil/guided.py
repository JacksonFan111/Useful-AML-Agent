"""Outcome-first façade. Uses the real graph; never publishes or verifies user evidence."""
import time, uuid
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal
from .core import pack, DOMAINS, Ingestion, build_case, validate_case, put, get, now, sha
from .harness import run, template

class GuidedRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    domain: str
    evidence_type: str | None = Field(default=None, min_length=1, max_length=160)
    evidence_text: str | None = Field(default=None, min_length=1, max_length=10000)
    @field_validator('evidence_type','evidence_text')
    @classmethod
    def nonblank(cls,v):
        if v is not None and not v.strip(): raise ValueError('Enter nonblank synthetic evidence')
        return v.strip() if v is not None else None

class FeedbackRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected: Literal['matched','missing']
    evidence_label: str = Field(min_length=1,max_length=160)


def options():
    result=[]
    for d in DOMAINS:
        p=pack(d); canonical=p['policy']['required_type']; gold=Ingestion().load('gold.json')[d]['heldout']; sample=next(x['input'] for x in gold if x['expected'] is not None and x['input'].lower()!=canonical.lower())
        result.append(dict(id=d,name=p['name'],workflow=p['workflow'],required_type=canonical,example_type=sample,owner=p['owner']))
    return result


def execute(request):
    r=GuidedRequest.model_validate(request); p=pack(r.domain); start=time.monotonic()
    if (r.evidence_type is None)!=(r.evidence_text is None):raise ValueError('Provide both an evidence label and text, or use the sample')
    sample=next(x for x in options() if x['id']==r.domain)['example_type']
    evidence=[dict(type=r.evidence_type or sample,text=r.evidence_text or 'Synthetic example: evidence authenticity not established.',attributes={})]
    graph=run(template(r.domain)); rows=graph['nodes']; steps=[dict(label={'plan':'Choose approved sources','ingest':'Read and hash documents','reason':'Extract cited definitions','evaluate':'Compare and test candidate','gate':'Prepare human review','shadow':'Compare shadow cases','inspect':'Inspect candidate','case_preview':'Run baseline case','case_check':'Validate baseline case','trigger':'Start'}.get(x['type'],x['type']),status=x['status'],ms=x['elapsed_ms'],error=x.get('error')) for x in rows]
    ev=next((x['output'] for x in rows if x['type']=='evaluate' and x['status']=='succeeded'),None)
    ready=bool(graph['status']=='succeeded' and ev and ev['status']=='candidate_ready_for_human_review' and ev['evidence_valid'] and ev['active_pack_unchanged'])
    base=build_case(r.domain,evidence); candidate=build_case(r.domain,evidence,ev['candidate_mapping']) if ready else None
    if not validate_case(base) or (candidate and not validate_case(candidate)):raise ValueError('Case integrity check failed')
    b=len(base['findings'][0]['evidence_ids']); a=len(candidate['findings'][0]['evidence_ids']) if candidate else None
    if not ready: category='candidate_blocked'; action='Inspect the failing step and source evidence. Rerun after the issue is corrected.'
    elif not a: category='mapping_gap'; action='Ask the domain steward to confirm the evidence label or add a cited definition to the approved source. Do not invent an alias.'
    else: category='verification_required'; action='Ask an authorised reviewer to verify the actual evidence. A matching label does not establish authenticity.'
    report=dict(id=str(uuid.uuid4()),domain=r.domain,workflow=p['workflow'],run_id=graph['run_id'],run_status=graph['status'],candidate_ready=ready,candidate_id=ev.get('candidate_id') if ready else None,required_type=p['policy']['required_type'],baseline_matches=b,candidate_matches=a,case_status='human_review_required',category=category,next_action=action,steps=steps,claims=ev['claims'] if ev else [],metrics=dict(heldout_before=ev['heldout_before'],heldout_after=ev['heldout_after'],regression=ev['regression']) if ev else None,elapsed_ms=round((time.monotonic()-start)*1000),publication='not_published',mode='synthetic_only',evidence_label=evidence[0]['type'])
    # No pasted evidence text/label is persisted by this façade. The journal retains the standard graph's synthetic artifacts.
    put('guided_report',report['id'],{**{k:report[k] for k in ('id','domain','run_id','candidate_ready','baseline_matches','candidate_matches','category','elapsed_ms')},'label_sha256':sha(evidence[0]['type'])})
    return report


def feedback(report_id,request):
    r=FeedbackRequest.model_validate(request); report=get('guided_report',report_id)
    if report is None:raise KeyError('Unknown guided report')
    if not report['candidate_ready']:raise ValueError('No candidate result to label; resolve the blocked run first')
    if sha(r.evidence_label)!=report['label_sha256']:raise ValueError('Feedback label differs from the evaluated input')
    actual='matched' if report['candidate_matches'] else 'missing'; agrees=r.expected==actual
    result=dict(report_id=report_id,domain=report['domain'],evidence_label=r.evidence_label,expected=r.expected,observed=actual,agreement=agrees,category='label_agreement' if agrees else 'mapping_review',status='draft_feedback_only',next_action='Keep as an evaluation example; no rule changed.' if agrees else 'Review source authority and mapping with the domain steward; add an independently labelled regression example.',at=now())
    put('guided_feedback',report_id,result);return result
