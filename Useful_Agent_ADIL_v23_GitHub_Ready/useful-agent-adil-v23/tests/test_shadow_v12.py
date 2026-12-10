import base64,io,zipfile,os,json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from adil import shadow,frontier,shadow_queue,claude_adapter
from apps.api.main import app

# Minimal OOXML fixtures; formula caches intentionally explicit.
def book(formula='SUM(A1:A2)',cached='5',extra='',a1='2',a2='3'):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Checks" r:id="r1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml',f'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><dimension ref="A1:XFD1048576"/><sheetData><row r="1"><c r="A1"><v>{a1}</v></c><c r="E1"><f>{formula}</f><v>{cached}</v></c></row><row r="2"><c r="A2"><v>{a2}</v></c>{extra}</row></sheetData></worksheet>')
    return b.getvalue()
def pdf():
    b=io.BytesIO();c=canvas.Canvas(b);c.drawString(30,750,'Quarter-end balances require review.');c.save();return b.getvalue()
def payload(raw=None,mode='inspect'):
    return {'scope':{'domain':'reporting','jurisdiction':'NZ','topic':'quarterly validation'},'documents':[{'name':n,'content_b64':base64.b64encode(data).decode()} for n,data in [('guide.pdf',pdf()),('report.xlsx',raw or book())]],'sheet':'Checks','column':'E','mode':mode}
def claim():return {'kind':'rule','statement':'Review quarter-end balances.','applicability':'Quarter-end reporting','owner_role':'Reporting owner','evidence':[{'source_id':'S1','locator':'page 1','quote':'Quarter-end balances require review.'}]}
@pytest.mark.parametrize('formula,cached',[('SUM(A1:A2)','5'),('A1+A2','5'),('A2-A1','1'),('A1*A2','6'),('A2/A1','1.5'),('SUM(A1,A2)','5'),("'Checks'!$A$1+A2",'5'),('SUM(A1:A3)','5'),('-(A1+A2)','-5')])
def test_supported(formula,cached):
    r=shadow.compare(book(formula,cached),'Checks','E');assert r['match']==1 and r['production_writes']==0
@pytest.mark.parametrize('formula,cached',[('A1+A2','6'),('SUM(A1:A2)','4')])
def test_mismatch(formula,cached):
    r=shadow.compare(book(formula,cached),'Checks','E');assert r['mismatch']==1 and r['status']=='blocked'
@pytest.mark.parametrize('formula',['INDIRECT(A1)','[Book.xlsx]Sheet1!A1','A1^2','A1/0','E1','SUM(A1:XFD1048576)','1E9999'])
def test_unsupported(formula):
    r=shadow.compare(book(formula),'Checks','E');assert r['unsupported']==1 and r['status']=='blocked'
def test_missing_cached_formula():
    r=shadow.compare(book(cached=''),'Checks','E');assert r['unsupported']==1

def test_shared_translation():
    p={'shared_master':('E1','$A1+B$1+$C$2','E1:E2')};assert shadow.translate_shared(p,'Checks!E2')=='$A2+B$1+$C$2'
def test_shared_outside_range():
    with pytest.raises(shadow.Unsupported):shadow.translate_shared({'shared_master':('E1','A1','E1:E2')},'Checks!E3')
def test_formula_dependency_not_cache():
    extra='<c r="B2"><f>A2*2</f><v>999</v></c>'
    assert shadow.compare(book('B2+1','7',extra),'Checks','E')['match']==1

def test_no_external_by_default(monkeypatch):
    monkeypatch.setattr(claude_adapter,'extract',lambda *a:pytest.fail('Unexpected model call'));assert shadow.run(payload())['claims']==[]
def test_replay_draft():
    r=payload(mode='replay');r['proposals']=[claim()];o=shadow.run(r);assert len(o['claims'])==1 and o['review']['state']=='required' and o['production_writes']==0

def test_fake_citation_no_effect():
    r=payload(mode='replay');c=claim();c['evidence'][0]['quote']='not present';r['proposals']=[c];o=shadow.run(r);assert len(o['rejected'])==1 and o['comparison']['match']==1

def test_live_consent(monkeypatch):
    r=payload(mode='live');monkeypatch.delenv('ADIL_ENABLE_LIVE_MODEL',raising=False)
    with pytest.raises(ValueError,match='consent'):shadow.run(r)
    r['allow_external_model']=True
    with pytest.raises(ValueError,match='disabled'):shadow.run(r)
def test_live_contract(monkeypatch):
    r=payload(mode='live');r['allow_external_model']=True;monkeypatch.setattr(claude_adapter,'extract',lambda *a:([frontier.Claim.model_validate(claim())],'mock-claude'));o=shadow.run(r);assert o['model']=='mock-claude' and len(o['claims'])==1

def test_cross_domain():
    r=payload();r['scope']['domain']='aml'
    with pytest.raises(ValueError,match='scoped'):shadow.run(r)
def test_http_queue(monkeypatch,tmp_path):
    monkeypatch.setenv('ADIL_DB',str(tmp_path/'db.sqlite'));monkeypatch.setenv('ADIL_REVIEW_TOKEN','local-review-secret')
    with TestClient(app) as c:
        p=payload();a=c.post('/api/shadow/run',json=p);assert a.status_code==200;a=a.json();b=c.post('/api/shadow/run',json=p).json();assert a['run_fingerprint']==b['run_fingerprint'];assert len(c.get('/api/shadow/reviews').json())==1
        path='/api/shadow/reviews/'+a['run_fingerprint'];review={'reviewer':'demo','decision':'acknowledged','note':'Preview checked'}
        assert c.post(path,json=review).status_code==403
        done=c.post(path,json=review,headers={'X-Review-Token':'local-review-secret'});assert done.status_code==200 and done.json()['production_writes']==0
        assert c.post(path,json=review,headers={'X-Review-Token':'local-review-secret'}).status_code==422
        assert c.get('/shadow').status_code==200
        assert 'rows' not in a['inbox'] and 'sources' not in a['inbox']

def test_mcp_readonly_function():
    from adil.shadow_mcp import compare_workbook
    data=base64.b64encode(book()).decode();r=compare_workbook('reporting',data,'Checks','E');assert r['match']==1 and 'rows' not in r and r['production_writes']==0
    with pytest.raises(ValueError,match='scope'):compare_workbook('aml',data,'Checks','E')
