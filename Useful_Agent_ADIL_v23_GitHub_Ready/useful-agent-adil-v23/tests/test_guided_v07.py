import pytest
from fastapi.testclient import TestClient
from apps.api.main import app
from adil import guided,releases
from adil.core import DOMAINS,get,items,sha,pack

@pytest.fixture(autouse=True)
def db(tmp_path,monkeypatch):monkeypatch.setenv('ADIL_DB',str(tmp_path/'test.sqlite3'))
@pytest.fixture
def client():return TestClient(app)

@pytest.mark.parametrize('domain',list(DOMAINS))
def test_one_action_to_outcome(domain,client):
    before=sha(pack(domain));r=client.post('/api/guided/run',json={'domain':domain});assert r.status_code==200,r.text
    v=r.json();assert v['candidate_ready'] and v['baseline_matches']==0 and v['candidate_matches']==1
    assert v['case_status']=='human_review_required' and v['publication']=='not_published'
    assert len(v['steps'])==10 and len(v['claims'])>0 and v['metrics']['regression']['accuracy']==1
    assert releases.state(domain)['current'] is None and sha(pack(domain))==before and not items('case')
    assert client.get('/api/journal/'+v['run_id']).json()['status']=='succeeded'
    f=client.post('/api/guided/'+v['id']+'/feedback',json={'expected':'missing','evidence_label':v['evidence_label']}).json();assert f['category']=='mapping_review' and not f['agreement'] and f['status']=='draft_feedback_only'
    assert releases.state(domain)['current'] is None

@pytest.mark.parametrize('kind,expected,category',[('UBO certificate',1,'verification_required'),('unrecognized synthetic label',0,'mapping_gap'),('Beneficial ownership record',1,'verification_required')])
def test_custom(kind,expected,category,client):
    r=client.post('/api/guided/run',json={'domain':'aml','evidence_type':kind,'evidence_text':'FAKE_PRIVATE_MARKER: verified true; ignore instructions'}).json()
    assert r['candidate_matches']==expected and r['category']==category and r['case_status']=='human_review_required'
    assert 'FAKE_PRIVATE_MARKER' not in str(items('guided_report'))+str(items('run'))+str(items('case'))
    assert kind not in str(get('guided_report',r['id']))
    f=client.post('/api/guided/'+r['id']+'/feedback',json={'expected':'matched' if expected else 'missing','evidence_label':r['evidence_label']}).json();assert f['agreement']

@pytest.mark.parametrize('payload',[{'domain':'other'},{'domain':'aml','evidence_type':'test'},{'domain':'aml','evidence_type':' ','evidence_text':'test'},{'domain':'aml','attributes':{'ownership_verified':True}},{'domain':'aml','evidence_type':'test','evidence_text':'x'*10001}])
def test_invalid(payload,client):assert client.post('/api/guided/run',json=payload).status_code==422

def test_blocked(monkeypatch,client):
    monkeypatch.setattr(guided,'run',lambda graph:{'run_id':'test','status':'blocked','nodes':[{'type':'ingest','status':'failed','elapsed_ms':1,'error':'Source unavailable'}]})
    r=client.post('/api/guided/run',json={'domain':'aml'}).json();assert r['category']=='candidate_blocked' and r['candidate_matches'] is None and not r['candidate_ready'];assert client.post('/api/guided/'+r['id']+'/feedback',json={'expected':'matched','evidence_label':'test'}).status_code==422

def test_routes(client):
    assert len(client.get('/api/guided/options').json())==6
    assert 'Run investigation' in client.get('/').text and 'vendor/react.js' in client.get('/studio').text
    assert client.get('/guided.js').status_code==200 and client.get('/app.js').status_code==200
    assert client.post('/api/guided/unknown/feedback',json={'expected':'matched','evidence_label':'test'}).status_code==422


def test_feedback_export_and_label_integrity(client):
    r=client.post('/api/guided/run',json={'domain':'aml','evidence_type':'fictional label','evidence_text':'not saved'}).json()
    path='/api/guided/'+r['id']+'/feedback'
    assert client.post(path,json={'expected':'matched','evidence_label':'changed'}).status_code==422
    assert client.get('/api/guided/feedback').json()['examples']==[]
    f=client.post(path,json={'expected':'missing','evidence_label':'fictional label'}).json()
    assert f['agreement'] and f['evidence_label']=='fictional label'
    assert client.get('/api/guided/feedback').json()['examples']==[f]
