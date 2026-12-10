import copy
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from apps.useful_api import app
from adil import useful as u

@pytest.fixture
def c(tmp_path,monkeypatch):
    monkeypatch.setenv('ADIL_DB',str(tmp_path/'test.sqlite'))
    monkeypatch.delenv('ADIL_ENABLE_LIVE_MODEL',raising=False)
    return TestClient(app)
def sample(c):return c.get('/api/useful/sample').json()
def run(c,t):
    r=c.post('/api/useful/run',json=t);assert r.status_code==200,r.text;return r.json()
def pref(c,h,extra=200):return c.post('/api/useful/memory',json={'expected_head':h,'store':'Corner Market','max_extra_cents':extra,'reason':'One convenient stop','confirmed':True})
def test_home(c):assert 'Tell it what you need' in c.get('/').text and c.get('/reporting').status_code==200 and c.get('/memory').status_code==200

def test_baseline(c):
    s=sample(c);r=run(c,s['task']);assert r['verified'] and r['result']['total_cents']==1150 and not r['result']['preference_applied'] and not r['result']['purchase_allowed']
def test_memory_learns_and_withdraws(c):
    s=sample(c);assert run(c,s['task'])['result']['total_cents']==1150
    m=pref(c,s['memory']['head']).json();r=run(c,s['task']);assert r['result']['total_cents']==1300 and r['result']['preference_applied'] and r['memory_head']==m['head']
    assert run(c,s['task']|{'use_memory':False})['result']['total_cents']==1150
    assert c.post('/api/useful/forget',json={'expected_head':m['head'],'confirmed':True}).status_code==200
    assert run(c,s['task'])['result']['total_cents']==1150 and len(c.get('/api/useful/history').json())==4
@pytest.mark.parametrize('extra,budget,total',[(100,1600,1150),(200,1200,1150),(150,1300,1300),(200,1000,1150)])
def test_budget_wins(c,extra,budget,total):
    s=sample(c);assert pref(c,s['memory']['head'],extra).status_code==200;r=run(c,s['task']|{'budget_cents':budget})['result'];assert r['total_cents']==total and (r['state']=='over_budget')==(total>budget)
def test_missing_not_zero(c):
    s=sample(c);r=run(c,s['task']|{'items':[{'item':'unknown','quantity':1}]})['result'];assert r['total_cents'] is None and r['missing']==['unknown']
@pytest.mark.parametrize('patch',[{'budget_cents':-1},{'budget_cents':1.5},{'items':[{'item':'milk','quantity':0}]},{'items':[{'item':'milk','quantity':1}]*2},{'items':[{'item':'milk','quantity':True}]}])
def test_bad_input(c,patch):assert c.post('/api/useful/run',json=sample(c)['task']|patch).status_code==422

def test_concurrent_preferences(c):
    h=sample(c)['memory']['head']
    with ThreadPoolExecutor(max_workers=2) as p: statuses=list(p.map(lambda n:pref(c,h,n).status_code,[100,200]))
    assert sorted(statuses)==[200,409]
def test_confirmation(c):
    h=sample(c)['memory']['head'];assert c.post('/api/useful/memory',json={'expected_head':h,'store':'Corner Market','max_extra_cents':200,'reason':'One convenient stop','confirmed':False}).status_code==422

def test_import(c):
    s=c.post('/api/useful/source',json={'label':'My list','csv_text':'item,store,price_nzd\nmilk,A,3.99\n'}).json();r=run(c,{'source_id':s['id'],'items':[{'item':'milk','quantity':2}],'budget_cents':1000});assert r['result']['total_cents']==798 and r['result']['lines'][0]['locator']=='row 2'
@pytest.mark.parametrize('text',['item,store,price_nzd\nmilk,A,3.001','item,store,price_nzd\nmilk,A,3\nmilk,A,4','item,store,price_nzd\nmilk,A,NaN','item,store,price_nzd\nmilk,A,-3','item,store,price_nzd\nmilk,A,3,extra','bad,header\n1,2'])
def test_bad_csv(c,text):assert c.post('/api/useful/source',json={'label':'Bad','csv_text':text}).status_code==422
@pytest.mark.parametrize('fault',['price','quantity','total','source','permission','missing','baseline','preference'])
def test_verifier(c,fault,monkeypatch):
    s=sample(c);original=u.calculate
    def bad(*args):
        r=original(*args)
        if fault=='price':r['lines'][0]['price_cents']+=1
        elif fault=='quantity':r['lines'][0]['quantity']+=1
        elif fault=='total':r['total_cents']+=1
        elif fault=='source':r['lines'][0]['locator']='fake'
        elif fault=='permission':r['purchase_allowed']=True
        elif fault=='missing':r['missing']=['milk']
        elif fault=='baseline':r['cheapest_cents']+=1
        else:r['preference_applied']=True
        return r
    monkeypatch.setattr(u,'calculate',bad);assert c.post('/api/useful/run',json=s['task']).status_code==422 and c.get('/api/useful/history').json()==[]
def test_scope_separation(c):
    s=sample(c);pref(c,s['memory']['head']);assert c.get('/api/memory/state').json()['active_count']==0

def test_model_disabled(c):
    s=sample(c);assert c.post('/api/useful/interpret',json={'text':'one milk under $5','source_id':s['source']['id'],'allow_external_model':True}).status_code==422

def test_tampered_source(c):
    s=sample(c);from adil.core import db
    with db() as conn:conn.execute('UPDATE useful23_sources SET payload=? WHERE id=?',('{}',s['source']['id']))
    assert c.post('/api/useful/run',json=s['task']).status_code==422

def test_model_draft_contract(c,monkeypatch):
    import sys,types
    s=sample(c);sent={}
    class Fake:
        def __init__(self,**kwargs):self.messages=self
        def create(self,**kw):
            sent.update(kw)
            return types.SimpleNamespace(stop_reason='tool_use',content=[types.SimpleNamespace(type='tool_use',name='draft_task',input={'items':[{'item':'milk','quantity':1}],'budget_cents':500})])
    monkeypatch.setitem(sys.modules,'anthropic',types.SimpleNamespace(Anthropic=Fake))
    monkeypatch.setenv('ADIL_ENABLE_LIVE_MODEL','1');monkeypatch.setenv('ADIL_CLAUDE_MODEL','mock-model');monkeypatch.setenv('ANTHROPIC_API_KEY','test-only')
    req={'text':'one milk, five dollars','source_id':s['source']['id'],'allow_external_model':True}
    r=c.post('/api/useful/interpret',json=req)
    assert r.status_code==200 and r.json()['state']=='draft_confirm_before_running' and r.json()['task']['budget_cents']==500
    assert c.get('/api/useful/history').json()==[] and c.get('/api/useful/memory').json()['preference'] is None
    assert 'price_cents' not in str(sent['messages']) and 'Corner Market' not in str(sent['messages'])
    assert c.post('/api/useful/interpret',json=req|{'allow_external_model':False}).status_code==422
