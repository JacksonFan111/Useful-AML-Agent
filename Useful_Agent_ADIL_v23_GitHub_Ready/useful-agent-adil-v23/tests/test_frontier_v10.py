import base64, io, zipfile
import pytest
from openpyxl import Workbook
from adil import frontier as f
from fastapi.testclient import TestClient
from apps.api.main import app

def payload(text='Quarter balances are measured at quarter end.',mode='inspect',proposals=None):
    return {'scope':{'domain':'reporting','jurisdiction':'NZ','topic':'quarterly returns'},'documents':[{'name':'policy.txt','content_b64':base64.b64encode(text.encode()).decode(),'kind':'internal'}],'mode':mode,'proposals':proposals or []}
def claim(quote='Quarter balances are measured at quarter end.',locator='line 1'):
    return {'kind':'rule','statement':'Use quarter-end balances.','applicability':'Quarterly reports','owner_role':'Reporting owner','evidence':[{'source_id':'S1','locator':locator,'quote':quote}]}
def test_citation_replay():
    r=f.execute(payload(mode='replay',proposals=[claim()]));assert len(r['claims'])==1 and r['claims'][0]['status']=='citation_verified_semantics_unreviewed' and r['publication']=='not_published'
@pytest.mark.parametrize('bad',[claim('fabricated'),claim(locator='line 9'),{**claim(),'evidence':[{'source_id':'S2','locator':'line 1','quote':'Quarter balances'}]}])
def test_bad_citation(bad):
    r=f.execute(payload(mode='replay',proposals=[bad]));assert not r['claims'] and len(r['rejected'])==1

def test_matching_quote_does_not_approve_false_claim():
    p=claim();p['statement']='All reporting submissions are approved.';r=f.execute(payload(mode='replay',proposals=[p]));assert r['claims'][0]['requires_owner_review'] and r['semantic_review']=='required'

def test_sparse_workbook():
    w=Workbook();s=w.active;s.title='Rules';s['A1']='A real definition';s['B2']='=1+1';s['XFD1048576'].number_format='0.00';b=io.BytesIO();w.save(b);parts,meta=f.sparse_xlsx(b.getvalue());assert meta['stored_cells']==2 and meta['formula_cells']==1 and parts[0]['locator']=='Rules!A1'

def test_duplicate_source():
    r=payload();r['documents']*=2
    with pytest.raises(ValueError,match='Duplicate'):f.execute(r)

def test_live_optin(monkeypatch):
    monkeypatch.delenv('ADIL_ENABLE_LIVE_MODEL',raising=False);r=payload(mode='live')
    with pytest.raises(ValueError,match='Explicit permission'):f.execute(r)
    r['allow_external_model']=True
    with pytest.raises(ValueError,match='disabled'):f.execute(r)

def test_live_adapter_contract(monkeypatch):
    monkeypatch.setattr(f,'live_extract',lambda scope,batches:([f.Claim.model_validate(claim())],'test-double'))
    r=payload(mode='live');r['allow_external_model']=True;res=f.execute(r);assert res['model']=='test-double' and len(res['claims'])==1

def test_external_stays_draft():
    r=payload(mode='replay',proposals=[claim()]);r['documents'][0]['kind']='external';res=f.execute(r);assert res['claims'][0]['authority']=='unapproved_proposal' and res['claims'][0]['evidence'][0]['source_kind']=='external'

def test_http():
    with TestClient(app) as client:
        r=client.post('/api/frontier/learn',json=payload(mode='replay',proposals=[claim()]));assert r.status_code==200 and len(r.json()['claims'])==1
        assert client.get('/frontier').status_code==200

def test_no_implicit_learning():
    r=f.execute(payload());assert r['claims']==[] and r['mode']=='inspect' and r['planned_model_batches']==1
