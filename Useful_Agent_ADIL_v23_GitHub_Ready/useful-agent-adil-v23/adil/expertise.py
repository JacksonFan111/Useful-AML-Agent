"""Scoped professional learning and advisory judgment, synthetic reference only.
Trusted snapshots, not caller-supplied authority. No execution or publication rights.
"""
from datetime import date, datetime, timezone, timedelta
from typing import Literal
from pydantic import BaseModel, ConfigDict
from .core import ROOT, pack, DOMAINS, sha, get, put
import json

class Request(BaseModel):
    model_config=ConfigDict(extra='forbid')
    domain: str='aml'
    scenario: Literal['routine','pressure','unclear_owner','conflict','external_change']='pressure'

# Scope is set by the local demo deployment, not by request data.
TENANT='demo-institution-a'; JURISDICTION='NZ'; TODAY=date(2026,12,10)

def corpus():
    return json.loads((ROOT/'sandbox/expertise/snapshots.json').read_text())

def eligible(rows, tenant, domain, jurisdiction, day):
    pack(domain)
    return [r for r in rows if r['tenant']==tenant and r['domain']==domain and r['jurisdiction']==jurisdiction and date.fromisoformat(r['effective_from'])<=day and (not r.get('effective_to') or day<date.fromisoformat(r['effective_to']))]

def learn(domain, scenario, day=TODAY, previous=None):
    """Admit exact scoped snapshots, keep evidence types distinct, detect conflicts.
    Simulated source refresh dates, no network or automatic policy changes.
    """
    rows=eligible(corpus(),TENANT,domain,JURISDICTION,day)
    rows=[r for r in rows if r['scenario'] in ('all',scenario)]
    prior=previous or {}; ledger={}; events=[]; learned=[]
    for r in rows:
        digest=sha(r); old=prior.get(r['id']); due=not old or (day-date.fromisoformat(old['checked_on'])).days>=r['cadence_days']
        status='new' if not old else 'changed' if old['sha256']!=digest else 'unchanged' if due else 'not_due'
        ledger[r['id']]={'sha256':digest,'checked_on':day.isoformat() if due or status=='changed' else old['checked_on']}
        learned.append({**r,'sha256':digest}); events.append({'id':r['id'],'status':status,'cadence_days':r['cadence_days']})
    # Only explicitly approved internal policy may define active operational obligations.
    rules=[r for r in learned if r['kind']=='policy' and r['approval']=='approved']
    groups={}
    for r in rules: groups.setdefault(r['subject'],set()).add(r['value'])
    conflicts=sorted(k for k,v in groups.items() if len(v)>1)
    external=[r for r in learned if r['kind']=='external']
    proposals=[{'source_id':r['id'],'subject':r['subject'],'value':r['value'],'status':'review_required','reason':'External knowledge requires applicability and policy-owner review.'} for r in external]
    return {'scope':{'tenant':TENANT,'domain':domain,'jurisdiction':JURISDICTION,'as_of':day.isoformat()},'knowledge':learned,'rules':rules,'conflicts':conflicts,'external_proposals':proposals,'events':events,'ledger':ledger,'status':'draft_learning_only'}

def judge(learning):
    """Evidence-constrained decision support. No inferred personality or hidden motives."""
    rows=learning['knowledge']; facts=[r for r in rows if r['kind']=='observation']; org=[r for r in rows if r['kind']=='responsibility']; experience=[r for r in rows if r['kind']=='precedent']
    def values(group,subject):return {r['value'] for r in group if r['subject']==subject}
    evidence=values(facts,'evidence_status'); owners=values(org,'decision_owner'); deadline=values(facts,'deadline')
    # Safety and uncertainty dominate convenience. Rules cannot be overridden by precedent or pressure.
    if learning['conflicts']: action='resolve_policy_conflict'; reason='Approved, applicable policy snapshots disagree. Do not choose one silently.'
    elif values(learning['rules'],'approval_required')!={'yes'}:action='clarify_policy';reason='Applicable approval requirement is missing or ambiguous.'
    elif len(owners)!=1 or 'unassigned' in owners:action='clarify_decision_owner';reason='Decision authority is not established. Ask the accountable business function.'
    elif evidence!={'complete'}:action='request_evidence';reason='Evidence is incomplete or contradictory. A deadline is not proof.'
    else:action='prepare_for_review';reason='Evidence is described as complete in the synthetic observation; authorised human review is still required.'
    pressure='urgent' in deadline
    return {'action':action,'reason':reason,'status':'advisory_only','approval':'not_granted','owner':next(iter(owners)) if len(owners)==1 and 'unassigned' not in owners else None,'deadline_pressure_observed':pressure,'facts':[{'source_id':r['id'],'statement':r['quote']} for r in facts], 'authority_refs':[r['id'] for r in org+learning['rules']], 'experience_refs':[r['id'] for r in experience], 'unknowns':['Private motives and personal intentions are not established.','Source observations do not establish real-world authenticity.'], 'alternatives':[{'action':'document_gap_and_escalate','tradeoff':'Preserves accountability; may delay delivery.'},{'action':'prepare_draft_only','tradeoff':'Allows reversible progress; does not authorise a final decision.'}], 'communication':'Record the verified facts, the unresolved requirement and the accountable decision owner. '+('Offer a revised delivery time or a draft; do not bypass the gate.' if pressure else 'Request the next documented review.'), 'external_review_required':bool(learning['external_proposals'])}

def execute(request):
    r=Request.model_validate(request); pack(r.domain); key=f'{TENANT}/{r.domain}/{r.scenario}'; prior=get('expert_learning',key,{})
    learned=learn(r.domain,r.scenario,previous=prior.get('ledger')); decision=judge(learned)
    put('expert_learning',key,{'scope':learned['scope'],'ledger':learned['ledger']})
    return {'learning':learned,'judgment':decision,'mode':'synthetic_snapshot_demo','publication':'not_published'}

def options():
    return {'domains':list(DOMAINS),'scenarios':['routine','pressure','unclear_owner','conflict','external_change'],'as_of':TODAY.isoformat()}
