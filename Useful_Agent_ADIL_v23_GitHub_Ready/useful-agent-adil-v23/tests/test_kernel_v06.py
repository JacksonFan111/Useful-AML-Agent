import copy,json
import pytest
from fastapi.testclient import TestClient
from adil.core import DOMAINS,Ingestion,pack,put,db,sha
from adil.harness import run,template,MCPConnection,dispatch
from adil.kernel import Registry,ToolContract,hookimpl,check_value
from adil import journal,releases
from apps.api.main import app
D=list(DOMAINS); TOKEN='synthetic-review-token-123'
@pytest.fixture(autouse=True)
def store(tmp_path,monkeypatch):
    monkeypatch.setenv('ADIL_DB',str(tmp_path/'db.sqlite3'));monkeypatch.setenv('ADIL_REVIEW_TOKEN',TOKEN)
@pytest.fixture
def client():return TestClient(app)
def candidate(d):return next(x['output'] for x in run(template(d))['nodes'] if x['type']=='evaluate')
def req(c,expected=None):return dict(candidate_id=c['candidate_id'],expected_current=expected,reviewer='Demo reviewer',note='Fixture review')
@pytest.mark.parametrize('d',D)
def test_release_roundtrip(d,client):
    c=candidate(d);base=client.get(f'/api/releases/{d}/preview').json();assert base['case']['findings'][0]['evidence_ids']==[]
    r=client.post(f'/api/releases/{d}/publish',json=req(c),headers={'x-adil-review-token':TOKEN});assert r.status_code==200,r.text
    p=client.get(f'/api/releases/{d}/preview').json();assert p['release_id']==r.json()['id'] and p['valid'] and p['case']['findings'][0]['evidence_ids']==['E-001'];assert p['case']['findings'][0]['status']=='insufficient_evidence'
    assert client.get('/api/cases').json()==[] and sha(pack(d))==c['active_pack_sha256']
    r2=client.post(f'/api/releases/{d}/rollback',json=dict(expected_current=p['release_id'],target=None,reviewer='Demo reviewer',note='Reset'),headers={'x-adil-review-token':TOKEN});assert r2.status_code==200 and r2.json()['current'] is None
    assert len(r2.json()['events'])==2 and len(r2.json()['releases'])==1;assert client.get(f'/api/releases/{d}/preview').json()['case']['findings'][0]['evidence_ids']==[]
@pytest.mark.parametrize('d',D)
def test_journal_and_inventory(d,client):
    r=run(template(d));h=client.get('/api/journal/'+r['run_id']).json();assert h['status']=='succeeded' and len(h['events'])==22
    a=client.get('/api/artifacts/'+h['events'][-1]['result_artifact']).json();assert a==r
    assert client.get('/api/journals').json()[0]['run_id']==r['run_id']
    sources=client.get('/api/sources/'+d).json();assert len(sources['sources'])==2 and sources['budget']['max_documents']==4 and all(x['who'] and x['where'] for x in sources['sources'])
def test_review_token_required(client,monkeypatch):
    c=candidate('aml');url='/api/releases/aml/publish';assert client.post(url,json=req(c)).status_code==403
    monkeypatch.delenv('ADIL_REVIEW_TOKEN');assert client.post(url,json=req(c),headers={'x-adil-review-token':TOKEN}).status_code==403
    assert client.get('/api/releases/aml').json()['current'] is None

def test_release_cas_and_duplicate():
    c=candidate('aml');r=releases.publish('aml',req(c),TOKEN)
    with pytest.raises(ValueError,match='head changed'):releases.publish('aml',req(candidate('aml')),TOKEN)
    with pytest.raises(ValueError,match='already released'):releases.publish('aml',req(c,r['id']),TOKEN)
    with pytest.raises(ValueError,match='not eligible'):releases.publish('tax',req(c),TOKEN)

def test_stale_candidate():
    c=candidate('aml');c['snapshot_sha256']='0'*64;put('candidate',c['candidate_id'],c)
    with pytest.raises(ValueError,match='stale or altered'):releases.publish('aml',req(c),TOKEN)

def test_recorded_candidate_and_review():
    c=candidate('aml');c['candidate_mapping']['evil']='beneficial ownership record'
    with pytest.raises(ValueError,match='recorded'):dispatch('inspect_candidate','aml',c)
    with pytest.raises(ValueError,match='not recorded'):dispatch('shadow_report','aml',dict(domain='aml',status='awaiting_human_review',case_preview=[],snapshot_sha256='x',release='not_published'))

def test_journal_tamper():
    r=run(template('aml'));h=journal.history(r['run_id']);digest=h['events'][-1]['result_artifact']
    with db() as c:c.execute('UPDATE artifacts SET payload=? WHERE digest=?',('{}',digest))
    with pytest.raises(ValueError,match='Artifact integrity'):journal.read_artifact(digest)
    with db() as c:c.execute('UPDATE journal SET payload=? WHERE run_id=? AND seq=1',(json.dumps(dict(h['events'][1],event='tampered')),r['run_id']))
    with pytest.raises(ValueError,match='Journal integrity'):journal.history(r['run_id'])

def test_interrupted_run_inspectable():
    journal.append('crashed','run_started',domain='aml');journal.append('crashed','node_started',node_id='n0');assert journal.history('crashed')['status']=='interrupted_or_running';assert journal.runs()[0]['run_id']=='crashed'

def test_plugin_duplicates_and_abi(client):
    class P:
        @hookimpl
        def tool_contracts(self):return [ToolContract(name='x',label='x',input_type='context',output_type='summary',abi='bad')]
    with pytest.raises(ValueError,match='incompatible'):Registry([P()])
    assert len(client.get('/api/kernel/contracts').json()['tools'])==12
    with pytest.raises(ValueError,match='contract'):check_value('candidate',{'domain':'aml'},'aml')

def test_mcp_bad_contract():
    with MCPConnection() as m:
        with pytest.raises(ValueError):m.call('plan_sources',{'domain':'aml','input':{'domain':'aml'}})
        with pytest.raises(ValueError):m.call('plan_sources',{'domain':'aml','input':{'domain':'aml','as_of':'2026-12-10T00:00:00+00:00'},'config':{'unexpected':True}})

def test_failure_precedes_inactive_branch(monkeypatch):
    g=template('aml');g['nodes'] += [dict(id='branch',type='branch',label='Branch',x=500,y=500),dict(id='false',type='inspect',label='Inactive',x=700,y=500),dict(id='join',type='merge',label='Join',x=900,y=500)]
    g['edges'] += [{'from':'n4','to':'branch'},{'from':'branch','to':'false','source_port':'false'},{'from':'false','to':'join','target_port':'left'},{'from':'n9','to':'join','target_port':'right'}]
    real=MCPConnection.call
    def bad(self,tool,args):
        if tool=='validate_case':raise ValueError('Injected dependency failure')
        return real(self,tool,args)
    monkeypatch.setattr(MCPConnection,'call',bad);r=run(g);x={n['id']:n for n in r['nodes']};assert r['status']=='blocked' and x['false']['inactive'] and not x['join']['inactive']
