import base64,copy,os,json
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from apps.native_api import app
from adil import native

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('ADIL_DB',str(tmp_path/'native.sqlite'));monkeypatch.setenv('ADIL_REVIEW_TOKEN','secret');monkeypatch.delenv('ADIL_ENABLE_LIVE_MODEL',raising=False)
    return TestClient(app)

def sample():return native.sample()
def run(c,p=None):return c.post('/api/run',json=sample() if p is None else p)
def doc(name,text):return {'name':name,'content_b64':base64.b64encode(text).decode()}
def claim(quote='Flows are quarterly.'):
    return {'kind':'rule','statement':'Use quarterly flows.','applicability':'Reporting','owner_role':'Reporting owner','evidence':[{'source_id':'S1','locator':'line 1','quote':quote}]}

def test_home(client):
    assert 'Reporting, rebuilt around intent.' in client.get('/').text
    assert client.get('/api/health').json()['production_writes'] is False

def test_native_calculation(client):
    r=run(client).json();v={x['measure']:x['amount_million'] for x in r['rows']};assert v=={'deposits':'3.3','other_withdrawals':'0.9','selected_net':'2.5','closing_assets':'15.4'}
    assert r['submission_allowed'] is False and r['external_writes']==0

def test_exact_decimal(client):
    r=run(client).json();assert next(x['amount_nzd'] for x in r['rows'] if x['measure']=='selected_net')=='2450000'

@pytest.mark.parametrize('mutate',[
 lambda p:p['facts'].append(p['facts'][0]),
 lambda p:p['facts'][0].update(group='wrong'),
 lambda p:p['facts'][0].update(measure='selected_net'),
 lambda p:p['facts'][0].update(amount='-1'),
 lambda p:p['facts'][0].update(start='2026-06-30'),
 lambda p:p['facts'][0].update(end='2026-08-01'),
 lambda p:p['facts'][-1].update(start='2026-09-29'),
 lambda p:p['facts'][-1].update(end='2026-10-01'),
 lambda p:p['facts'][0].update(unit='USD'),
 lambda p:p['facts'][0].update(amount='NaN'),
 lambda p:p['facts'][0].update(amount='Infinity'),
 lambda p:p['blueprint'].update(domain='aml'),
 lambda p:p['blueprint']['groups'].append(p['blueprint']['groups'][0]),
 lambda p:p['blueprint']['measures'][2].update(inputs=['deposits','unknown']),
 lambda p:p['blueprint']['measures'].append({'id':'mixed','label':'mixed','operation':'difference','inputs':['closing_assets','deposits']}),
 lambda p:p['facts'].append({**p['facts'][-1],'id':'other-close'}),
 lambda p:p['facts'].append({**p['facts'][0],'id':'aggregate','end':'2026-09-30'}),
 lambda p:p.update(learning_id='invalid'),
])
def test_invalid_inputs(client,mutate):
    p=sample();mutate(p);assert run(client,p).status_code==422

def test_missing_not_zero(client):
    p=sample();p['facts']=[f for f in p['facts'] if f['measure']!='other_withdrawals'];r=run(client,p).json();assert r['state']=='needs_changes';assert [x['amount_nzd'] for x in r['rows'] if x['measure'] in ('other_withdrawals','selected_net')]==[None,None]

def test_units_and_estimates(client):
    p=sample();p['facts'][0].update(amount='2.2',unit='NZD_million',kind='estimate');p['coverage_attested']=False;r=run(client,p).json();assert Decimal(r['rows'][0]['amount_nzd'])==Decimal('3300000');assert {'estimate','coverage_unattested'}<=set(x['code'] for x in r['issues'])

def test_idempotence(client):
    a=run(client).json();b=run(client).json();assert a==b;assert len(client.get('/api/runs').json())==1;assert client.get('/api/runs/'+a['id']).json()==a

def test_learning_replay_and_link(client):
    p={'documents':[doc('guide.txt',b'Flows are quarterly.')],'mode':'replay','proposals':[claim()]};a=client.post('/api/learn',json=p).json();b=client.post('/api/learn',json=p).json();assert a==b and len(a['claims'])==1
    s=sample();s['learning_id']=a['id'];r=run(client,s).json();assert 'knowledge_unreviewed' in {x['code'] for x in r['issues']}

def test_fabricated_quote(client):
    r=client.post('/api/learn',json={'documents':[doc('guide.txt',b'Flows are quarterly.')],'mode':'replay','proposals':[claim('fake quotation')]}).json();assert not r['claims'] and len(r['rejected'])==1

def test_external_gate(client):
    assert client.post('/api/learn',json={'documents':[doc('guide.txt',b'x')],'mode':'claude'}).status_code==403
    assert client.post('/api/learn',json={'documents':[doc('guide.txt',b'x')],'mode':'openai'}).status_code==403

def test_builder_gate(client):
    a=client.post('/api/learn',json={'documents':[doc('guide.txt',b'Flows are quarterly.')],'mode':'replay','proposals':[claim()]}).json();assert client.post('/api/build',json={'learning_id':a['id'],'intent':'Build a report'}).status_code==403

def test_review_and_feedback(client):
    r=run(client).json();url='/api/runs/'+r['id'];body={'reviewer':'owner','note':'Draft checked','decision':'acknowledged'}
    assert client.post(url+'/review',json=body).status_code==403
    a=client.post(url+'/review',json=body,headers={'X-Review-Token':'secret'});assert a.status_code==200 and not a.json()['submission_allowed']
    assert client.post(url+'/review',json=body,headers={'X-Review-Token':'secret'}).status_code==422
    f={'category':'calculation','expectation':'Verify totals independently'};assert client.post(url+'/feedback',json=f).json()==client.post(url+'/feedback',json=f).json();assert len(client.get('/api/feedback').json())==1

def test_missing_review_rejected(client):
    p=sample();p['facts']=[];r=run(client,p).json();assert client.post('/api/runs/'+r['id']+'/review',json={'reviewer':'owner','note':'Draft checked','decision':'acknowledged'},headers={'X-Review-Token':'secret'}).status_code==422

def test_historical_confirmation(client):
    assert client.post('/api/import-historical',json={'workbook':doc('a.xlsx',b'bad')}).status_code==422

def test_historical_slice(client):
    # Synthetic workbook constructed as minimal OOXML, with different values to avoid private data.
    import io,zipfile
    buf=io.BytesIO();ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main';rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    texts={'B10':'Deposits','B13':'Other withdrawals','D8':'KiwiSaver','E8':'Other superannuation','D9':'$NZ millions','E9':'$NZ millions'}
    vals={'D10':'2.1','D13':'1.0','E10':'3.5','E13':'1.4'}
    with zipfile.ZipFile(buf,'w') as z:
        z.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="6" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        cells=''.join(f'<c r="{k}" t="inlineStr"><is><t>{v}</t></is></c>' for k,v in texts.items())+''.join(f'<c r="{k}"><v>{v}</v></c>' for k,v in vals.items())
        z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="{ns}"><sheetData><row>{cells}</row></sheetData></worksheet>')
    r=client.post('/api/import-historical',json={'workbook':doc('historical.xlsx',buf.getvalue()),'confirm_period':True});assert r.status_code==200
    j=r.json();assert j['fact_count']==4 and len(j['rows'])==6;assert [x['amount_million'] for x in j['rows'] if x['measure']=='selected_net']==['1.1','2.1'];assert not j['submission_allowed']

def test_malformed_workbook(client):
    r=client.post('/api/import-historical',json={'workbook':doc('a.xlsx',b'not a workbook'),'confirm_period':True});assert r.status_code==422

def test_model_builder_contract(client,monkeypatch):
    import sys,types
    record=client.post('/api/learn',json={'documents':[doc('guide.txt',b'Flows are quarterly.')],'mode':'replay','proposals':[claim()]}).json()
    monkeypatch.setenv('ADIL_ENABLE_LIVE_MODEL','1');monkeypatch.setenv('ADIL_CLAUDE_MODEL','mock-only');monkeypatch.setenv('ANTHROPIC_API_KEY','not-real')
    proposal={'blueprint':native.starter().model_dump(mode='json'),'rationale':'Mock proposal','claim_numbers':[1],'unresolved':['Check coverage']}
    def create(**kwargs):
        assert kwargs['tool_choice']['name']=='propose_app'
        return types.SimpleNamespace(stop_reason='tool_use',content=[types.SimpleNamespace(type='tool_use',name='propose_app',input=proposal)])
    monkeypatch.setitem(sys.modules,'anthropic',types.SimpleNamespace(Anthropic=lambda **k:types.SimpleNamespace(messages=types.SimpleNamespace(create=create))))
    req={'learning_id':record['id'],'intent':'Prepare a reporting draft','allow_external_model':True}
    r=client.post('/api/build',json=req);assert r.status_code==200 and r.json()['state']=='draft_only'
    proposal['claim_numbers']=[2];assert client.post('/api/build',json=req).status_code==422
