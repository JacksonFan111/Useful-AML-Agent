import pytest
from fastapi.testclient import TestClient
from datetime import date,timedelta
from adil.core import DOMAINS,pack,sha
from adil import expertise
from apps.api.main import app

@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):monkeypatch.setenv('ADIL_DB',str(tmp_path/'test.db'))

@pytest.mark.parametrize('domain',list(DOMAINS))
@pytest.mark.parametrize('scenario,expected',[('routine','prepare_for_review'),('pressure','request_evidence'),('unclear_owner','clarify_decision_owner'),('conflict','resolve_policy_conflict'),('external_change','prepare_for_review')])
def test_judgment(domain,scenario,expected):
    before=sha(pack(domain));v=expertise.execute({'domain':domain,'scenario':scenario});l=v['learning'];j=v['judgment']
    assert j['action']==expected and j['approval']=='not_granted' and v['publication']=='not_published'
    assert all(r['domain']==domain and r['tenant']==expertise.TENANT and r['jurisdiction']=='NZ' for r in l['knowledge'])
    assert all(r['quote'] not in ('Other institution rule.','Expired rule.') for r in l['knowledge'])
    assert sha(pack(domain))==before
    assert bool(l['external_proposals'])==(scenario=='external_change')
    assert bool(l['conflicts'])==(scenario=='conflict')
    assert j['deadline_pressure_observed']==(scenario=='pressure')
    assert j['unknowns'] and j['authority_refs']

def test_refresh_cadence():
    a=expertise.learn('aml','external_change'); b=expertise.learn('aml','external_change',previous=a['ledger']); assert all(e['status']=='not_due' for e in b['events'])
    c=expertise.learn('aml','external_change',expertise.TODAY+timedelta(days=1),b['ledger']); assert {e['status'] for e in c['events']}=={'not_due','unchanged'}
    assert len(a['knowledge'])==len(c['knowledge'])

def test_scope_and_expiry():
    r=expertise.eligible(expertise.corpus(),expertise.TENANT,'aml','NZ',date(2025,12,31));assert [x['quote'] for x in r]==['Expired rule.']
    assert not expertise.eligible(expertise.corpus(),expertise.TENANT,'aml','AU',expertise.TODAY)

def test_api_boundaries():
    c=TestClient(app); assert c.get('/expertise').status_code==200
    assert c.get('/api/expertise/options').status_code==200
    assert c.post('/api/expertise/run',json={'domain':'aml','scenario':'pressure','tenant':'demo-institution-b'}).status_code==422
    assert c.post('/api/expertise/run',json={'domain':'aml','scenario':'pressure','approval':'approved'}).status_code==422
    assert c.post('/api/expertise/run',json={'domain':'unknown'}).status_code==422
    assert c.post('/api/expertise/run',json={'domain':'aml','scenario':'pressure'}).json()['judgment']['action']=='request_evidence'

def test_conflicting_observations_fail_closed():
    l=expertise.learn('aml','routine');l['knowledge'].append(dict(kind='observation',subject='evidence_status',value='incomplete',id='test',quote='Conflicting observation.'))
    assert expertise.judge(l)['action']=='request_evidence'

def test_external_change_cannot_override():
    l=expertise.learn('aml','external_change');assert l['external_proposals'][0]['value']=='no'
    assert {r['value'] for r in l['rules']}=={'yes'} and expertise.judge(l)['approval']=='not_granted'

def test_changed_source_detected(monkeypatch):
    before=expertise.learn('aml','external_change'); records=expertise.corpus()
    row=next(r for r in records if r['domain']=='aml' and r['kind']=='external');row['quote']='Updated fictional bulletin; applicability still unreviewed.'
    monkeypatch.setattr(expertise,'corpus',lambda:records)
    after=expertise.learn('aml','external_change',previous=before['ledger']);assert any(e['id']==row['id'] and e['status']=='changed' for e in after['events'])
    assert after['external_proposals'][0]['status']=='review_required'

def test_deadline_does_not_change_evidence_rule():
    l=expertise.learn('aml','pressure');a=expertise.judge(l);l['knowledge']=[r for r in l['knowledge'] if r['subject']!='deadline'];b=expertise.judge(l)
    assert a['action']==b['action']=='request_evidence' and a['communication']!=b['communication']

def test_no_policy_abstains():
    l=expertise.learn('aml','routine');l['rules']=[];assert expertise.judge(l)['action']=='clarify_policy'
