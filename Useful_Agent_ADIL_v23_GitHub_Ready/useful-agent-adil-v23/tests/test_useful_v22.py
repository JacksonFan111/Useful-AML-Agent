import base64, copy, json, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from adil import native, memory_v22 as mem, verification as v
from adil.core import get, put, db, items
from apps.native_api import app

@pytest.fixture
def c(tmp_path,monkeypatch):
    monkeypatch.setenv('ADIL_DB',str(tmp_path/'v22.sqlite'))
    monkeypatch.setenv('ADIL_REVIEW_TOKEN','secret')
    monkeypatch.delenv('ADIL_ENABLE_LIVE_MODEL',raising=False)
    return TestClient(app)

def learn(c,word='Quarterly flows are summed.',statement='Sum quarterly flows.'):
    j={'documents':[{'name':'guide.txt','content_b64':base64.b64encode(word.encode()).decode()}],'mode':'replay','proposals':[{'kind':'rule','statement':statement,'applicability':'Quarterly reporting','owner_role':'Reporting owner','evidence':[{'source_id':'S1','locator':'line 1','quote':word}]}]}
    r=c.post('/api/learn',json=j);assert r.status_code==200;return r.json()

def draft(c,statement='Sum quarterly flows.'):
    l=learn(c,statement=statement);r=c.post('/api/memory/consolidate',json={'learning_id':l['id']});assert r.status_code==200;return l,r.json()

def action(c,d,**kwargs):
    payload={'expected_head':d['head'],'note_ids':[d['candidates'][0]['id']],'reviewer':'Owner','reason':'Synthetic test review'}|kwargs
    return c.post('/api/memory/change',json=payload,headers={'X-Review-Token':'secret'})

def test_frozen_oracle(c):
    r=c.get('/api/verify').json();assert r['passed']==r['total']==10 and r['gate']=='pass';assert not items('native_run')

@pytest.mark.parametrize('split,n',[('inner',4),('outer',6),('all',10)])
def test_splits(c,split,n):assert v.suite(split)['passed']==n

def test_bad_split(c):assert c.get('/api/verify?split=nope').status_code==422

def test_oracle_tamper(c,tmp_path,monkeypatch):
    p=tmp_path/'oracle.json';p.write_text('[]');monkeypatch.setattr(v,'ORACLE',p)
    with pytest.raises(ValueError,match='digest mismatch'):v.suite()

@pytest.mark.parametrize('fault,stage',[('amount','calculation'),('missing','calculation'),('issue','review'),('authority','authority'),('state','review'),('duplicate','validation')])
def test_faults(c,fault,stage):
    def broken(req):
        r=native.execute(req,persist=False)
        if fault=='amount':r['rows'][0]['amount_nzd']='999'
        if fault=='missing':r['rows'][0]['amount_nzd']=None
        if fault=='issue':r['issues'].append({'code':'injected'})
        if fault=='authority':r['submission_allowed']=True
        if fault=='state':r['state']='approved'
        if fault=='duplicate':r['rows'].append(r['rows'][0])
        return r
    res=v.suite(executor=broken);assert res['gate']=='blocked'
    assert stage in {x['failure']['checkpoint'] for x in res['cases'] if x['failure']}
    assert '999' not in json.dumps(res) and '3300000' not in json.dumps(res)

def test_unexpected_exception_is_not_pass(c):
    def broken(req):raise RuntimeError('private input 999999999')
    res=v.suite(executor=broken);assert res['passed']==0 and res['gate']=='blocked' and len(res['fingerprints'])==1 and 'private input' not in str(res)

def test_generic_rejection_not_good_enough(c):
    def broken(req):raise ValueError('wrong reason')
    assert v.suite(executor=broken)['passed']==0

def test_home(c):assert c.get('/memory').status_code==200 and 'Memory Studio' in c.get('/memory').text

def test_drafts_not_in_context(c):
    l,d=draft(c);assert d['created']==1 and len(d['candidates'])==1
    assert mem.context('quarterly')['note_ids']==[];assert mem.state()['active_count']==0

def test_consolidation_idempotent(c):
    l,d=draft(c);r=c.post('/api/memory/consolidate',json={'learning_id':l['id']}).json();assert r['created']==0 and d['candidates']==r['candidates']

def test_unknown_source(c):assert c.post('/api/memory/consolidate',json={'learning_id':'a'*64}).status_code==422

def test_empty_selection(c):assert c.post('/api/memory/consolidate',json={}).status_code==422

def test_unauthorized(c):
    l,d=draft(c);r=c.post('/api/memory/change',json={'expected_head':d['head'],'note_ids':[d['candidates'][0]['id']],'reviewer':'Owner','reason':'reviewed'})
    assert r.status_code==403 and mem.state()['active_count']==0

def test_publish_and_retrieve(c):
    l,d=draft(c);r=action(c,d);assert r.status_code==200
    ctx=c.get('/api/memory/context?q=quarterly').json();assert ctx['head']==r.json()['id'] and len(ctx['note_ids'])==1 and 'advisory_not_policy' in ctx['text']
    assert 'Quarterly flows are summed.' not in ctx['text'];assert mem.audit()['valid']
    assert c.get('/api/memory/context?q=insurance').json()['note_ids']==[]

def test_withdrawal(c):
    l,d=draft(c);a=action(c,d).json();b=action(c,d,expected_head=a['id'],operation='withdraw');assert b.status_code==200
    assert mem.context()['note_ids']==[] and mem.audit()=={'head':b.json()['id'],'commits':2,'active':0,'valid':True}

def test_stale_head(c):
    l,d=draft(c);r=action(c,d);assert r.status_code==200
    assert action(c,d).status_code==409 and mem.audit()['commits']==1

def test_concurrent_cas(c):
    l,d=draft(c);_,d2=draft(c,'Alternative statement about quarterly flows.')
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda x:action(c,x).status_code,[d,d2]))
    assert sorted(results)==[200,409] and mem.audit()['valid'] and mem.state()['active_count']==1

def test_changed_source_blocks(c):
    l,d=draft(c);l['claims'][0]['statement']='Altered';put('native_learning',l['id'],l)
    assert action(c,d).status_code==422 and mem.state()['active_count']==0

def test_candidate_tamper_blocks(c):
    l,d=draft(c);k=d['candidates'][0]['id'];p=copy.deepcopy(d['candidates'][0]);p.pop('id');p['statement']='Changed'
    with db() as conn:conn.execute('UPDATE ua22_notes SET payload=? WHERE id=?',(json.dumps(p),k))
    assert action(c,d).status_code==422

def test_materialized_index_audit(c):
    l,d=draft(c);assert action(c,d).status_code==200
    with db() as conn:conn.execute('DELETE FROM ua22_active')
    assert mem.audit()['valid'] is False

def test_unknown_note(c):
    l,d=draft(c);assert action(c,d,note_ids=['b'*64]).status_code==404

def test_budget(c):
    l,d=draft(c);assert action(c,d).status_code==200
    assert mem.context('quarterly',200)['characters']<=200
    assert c.get('/api/memory/context?budget=10').status_code==422

def test_feedback_kept_as_experience(c):
    r=c.post('/api/run',json=native.sample()).json();f=c.post('/api/runs/'+r['id']+'/feedback',json={'category':'coverage','expectation':'Ask the reporting owner about completeness.'}).json()
    d=c.post('/api/memory/consolidate',json={'feedback_id':f['id']}).json();assert d['candidates'][0]['kind']=='experience';assert d['candidates'][0]['authority']=='reviewed_feedback_not_policy'
    assert action(c,d).status_code==200;assert 'reviewed_feedback_not_policy' in mem.context()['text']

def test_gate_blocks(c,monkeypatch):
    l,d=draft(c);monkeypatch.setattr(mem,'suite',lambda:{'gate':'blocked'});assert action(c,d).status_code==422

def test_rejected_citations_cannot_be_remembered(c):
    l=learn(c);l['claims']=[];put('native_learning',l['id'],l)
    r=c.post('/api/memory/consolidate',json={'learning_id':l['id']}).json();assert r['created']==0

def test_model_memory_opt_in(c,monkeypatch):
    import sys,types
    l,d=draft(c);assert action(c,d).status_code==200
    monkeypatch.setenv('ADIL_ENABLE_LIVE_MODEL','1');monkeypatch.setenv('ADIL_CLAUDE_MODEL','mock');monkeypatch.setenv('ANTHROPIC_API_KEY','mock')
    seen=[]
    def create(**kw):
        seen.append(json.loads(kw['messages'][0]['content']))
        proposal={'blueprint':native.starter().model_dump(mode='json'),'rationale':'Synthetic','claim_numbers':[1],'unresolved':[]}
        return types.SimpleNamespace(stop_reason='tool_use',content=[types.SimpleNamespace(type='tool_use',name='propose_app',input=proposal)])
    monkeypatch.setitem(sys.modules,'anthropic',types.SimpleNamespace(Anthropic=lambda **kw:types.SimpleNamespace(messages=types.SimpleNamespace(create=create))))
    b={'learning_id':l['id'],'intent':'Quarterly reporting','allow_external_model':True}
    r=c.post('/api/build',json=b);assert r.status_code==200 and seen[0]['advisory_memory'] is None
    r=c.post('/api/build',json=b|{'use_reviewed_memory':True});assert r.status_code==200 and r.json()['memory_note_ids'] and 'advisory_not_policy' in seen[-1]['advisory_memory']

def test_sparse_note_and_changeset(c):
    l,d=draft(c);key=d['candidates'][0]['id'];a=action(c,d).json()
    s=c.get('/api/memory/state').json();assert s['notes'][0]['evidence_count']==1 and 'evidence' not in s['notes'][0]
    assert c.get('/api/memory/notes/'+key).json()['evidence'][0]['quote']=='Quarterly flows are summed.'
    assert c.get('/api/memory/changesets/'+a['id']).json()==a

def test_active_source_drift_fails_closed(c):
    l,d=draft(c);assert action(c,d).status_code==200
    l['claims'][0]['statement']='Changed';put('native_learning',l['id'],l)
    assert c.get('/api/memory/context?q=quarterly').status_code==422
