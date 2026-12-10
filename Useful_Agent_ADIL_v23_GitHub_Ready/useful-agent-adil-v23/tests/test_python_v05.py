import copy, json, shutil, tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from adil.core import *
from adil.harness import *
from apps.api.main import app
D=list(DOMAINS)
TS='2026-12-10T00:00:00+00:00'
@pytest.fixture(autouse=True)
def store(tmp_path,monkeypatch):monkeypatch.setenv('ADIL_DB',str(tmp_path/'db.sqlite3'))
@pytest.fixture
def ingestion(tmp_path):
    p=tmp_path/'sandbox';shutil.copytree(ROOT/'sandbox',p);return Ingestion(p)
# One named probe per frozen v0.4 challenge, ported to Python without changing intent.
PROBES=['complete','omit','empty','duplicate','metadata','conflict','original_case','forged','removed','policy','package']
@pytest.mark.parametrize('d',D)
@pytest.mark.parametrize('probe',PROBES)
def test_frozen(d,probe):
    i=Ingestion();docs=i.ingest(i.plan(d,TS))['documents'];claims=i.reason(docs,TS);c=build_case(d)
    if probe=='complete':assert i.validate(claims,docs,TS)
    elif probe=='omit':assert not i.validate(claims[1:],docs,TS)
    elif probe=='empty':assert not i.validate([],docs,TS)
    elif probe=='duplicate':assert not i.validate(claims+[claims[0]],docs,TS)
    elif probe=='metadata':
        claims[0]['evidence'][0].update(kind='require',subject='fabricated');assert not i.validate(claims,docs,TS)
    elif probe=='conflict':
        x=copy.deepcopy(docs[0]);x['id']='competing';x['text']='ALIAS '+next(c['subject'] for c in claims if c['kind']=='alias')+' = contradictory term\n';x['sha256']=rawsha(x['text']);assert not i.validate(claims,docs+[x],TS)
    elif probe=='original_case':assert validate_case(c)
    elif probe=='forged':c['findings'][0]['status']='verified_input';assert not validate_case(c)
    elif probe=='removed':c['findings']=[];assert not validate_case(c)
    elif probe=='policy':c['policy']['required_field']='invented';assert not validate_case(c)
    elif probe=='package':c['pack_sha256']='0'*64;assert not validate_case(c)
@pytest.mark.parametrize('d',D)
def test_refinement(d,ingestion):
    r=ingestion.run(d,TS);assert r['status']=='candidate_ready_for_human_review';assert r['heldout_before']['correct']==1;assert r['heldout_after']['correct']==2;assert r['regression']['correct']==1;assert r['release']=='not_published';assert r['active_pack_unchanged']
@pytest.mark.parametrize('d',D)
def test_incremental(d,ingestion):
    r=ingestion.refresh(d,TS);assert r['new_documents']==2
    r=ingestion.refresh(d,'2026-12-10T01:00:00+00:00');assert r['new_documents']==0 and r['retained_documents']==2 and r['corpus_complete'];assert r['status']=='candidate_ready_for_human_review'
    r=ingestion.refresh(d,'2026-12-18T01:00:00+00:00');assert r['new_documents']==0 and r['retained_documents']==2
    s=ingestion.sources(d)[0];(ingestion.root/s['path']).unlink();r=ingestion.refresh(d,'2026-12-19T01:00:00+00:00');assert r['status']=='blocked' and r['retained_documents']==1
@pytest.mark.parametrize('d',D)
def test_api_workflow(d):
    c=TestClient(app);g=c.post('/api/workflows/load',json={'domain':d}).json();g['name']='Custom '+d;assert c.post('/api/workflows/save',json=g).status_code==200;assert c.post('/api/workflows/load',json={'domain':d}).json()==g
    r=c.post('/api/workflows/run',json=g).json();assert r['status']=='succeeded' and len(r['nodes'])==10;assert c.get('/api/runs/'+r['run_id']).json()==r;assert c.get('/api/cases').json()==[]
    g['edges'].pop();assert c.post('/api/workflows/run',json=g).status_code==422
@pytest.mark.parametrize('d',D)
def test_case_gate(d):
    c=TestClient(app);case=c.post('/api/cases',json={'domain':d}).json();path='/api/cases/'+case['id']+'/review';assert c.post(path,json={'decision':'approved','note':'demo'}).status_code==422;assert c.post(path,json={'decision':'escalated','note':'demo'}).json()['status']=='escalated';assert c.post(path,json={'decision':'approved','note':'demo'}).status_code==422

def test_branch_merge_reflect():
    g=template('aml');g['nodes'][4]['type']='reflect';g['nodes'][4]['config']={'max_iterations':2};g['nodes'] += [dict(id='branch',type='branch',label='Branch',x=500,y=500),dict(id='false',type='inspect',label='Not ready',x=700,y=500),dict(id='join',type='merge',label='Join',x=900,y=500)]
    g['edges']=[e for e in g['edges'] if e!={'from':'n4','to':'n5'}]+[{'from':'n4','to':'branch'},{'from':'branch','to':'n5','source_port':'true'},{'from':'branch','to':'false','source_port':'false'},{'from':'n6','to':'join','target_port':'left'},{'from':'n9','to':'join','target_port':'right'}]
    r=run(g);assert r['status']=='succeeded';x={n['id']:n for n in r['nodes']};assert x['false']['status']=='skipped' and x['false']['inactive'];assert x['join']['status']=='succeeded';assert x['n4']['output']['reflection']['passes']==1

def test_invalid_config():
    g=template('aml');g['nodes'][0]['config']={'cmd':'sh'}
    with pytest.raises(ValueError):compile_graph(g)

def test_mcp_unknown_and_cross_domain():
    with MCPConnection() as m:
        assert len(m.tools())==12
        with pytest.raises(ValueError):m.call('shell',{})
        with pytest.raises(ValueError):m.call('plan_sources',{'domain':'aml','input':{'domain':'tax','as_of':TS}})

def test_tampered_source(ingestion):
    r=ingestion.ingest(ingestion.plan('aml',TS));r['documents'][0]['text']+='\nALIAS bad = fake';assert not ingestion.validate(ingestion.reason(r['documents'],TS),r['documents'],TS)

def test_budget_and_path(ingestion):
    m=ingestion.load('manifest.json');m['budget']['max_bytes']=1;(ingestion.root/'manifest.json').write_text(json.dumps(m));assert ingestion.run('aml',TS)['status']=='blocked'
    m['budget']['max_bytes']=16000;m['sources'][0]['path']='../../outside.txt';(ingestion.root/'manifest.json').write_text(json.dumps(m));assert ingestion.run('aml',TS)['status']=='blocked'

def test_gate_requires_recorded_candidate():
    with pytest.raises(ValueError,match='recorded'):dispatch('review_gate','aml',{'domain':'aml','status':'candidate_ready_for_human_review','evidence_valid':True,'active_pack_unchanged':True,'release':'not_published'})

def test_office_and_pdf_parsers():
    import io
    from adil.documents import extract
    from docx import Document
    from openpyxl import Workbook
    from reportlab.pdfgen.canvas import Canvas
    line='The term ubo certificate means beneficial ownership record.'
    b=io.BytesIO();d=Document();d.add_paragraph(line);d.save(b);assert line in extract(b.getvalue(),'.docx')
    b=io.BytesIO();w=Workbook();w.active['A1']=line;w.save(b);assert line in extract(b.getvalue(),'.xlsx')
    b=io.BytesIO();c=Canvas(b);c.drawString(40,700,line);c.save();assert line in extract(b.getvalue(),'.pdf')

def test_manifest_docx_pipeline(ingestion):
    from docx import Document
    m=ingestion.load('manifest.json');s=next(x for x in m['sources'] if x['id']=='aml-policy');p=ingestion.root/s['path'];out=p.with_suffix('.docx');d=Document()
    for line in p.read_text().splitlines():d.add_paragraph(line)
    d.save(out);s['path']='documents/'+out.name;m['budget']['max_document_bytes']=100000;m['budget']['max_bytes']=120000;(ingestion.root/'manifest.json').write_text(json.dumps(m));r=ingestion.run('aml',TS);assert r['status']=='candidate_ready_for_human_review';assert r['corpus_size']==2

def test_mcp_rejects_self_hashed_fabricated_document():
    i=Ingestion();b=i.ingest(i.plan('aml',TS));b['documents'][0]['text']+='\nALIAS fake = beneficial ownership record';b['documents'][0]['sha256']=rawsha(b['documents'][0]['text'])
    with pytest.raises(ValueError,match='trusted re-ingestion'):dispatch('reason_documents','aml',b)

def test_case_approval_with_demo_verified_evidence():
    c=TestClient(app);p=pack('aml')['policy'];e=[dict(type=p['required_type'],text='Synthetic verified input',attributes={p['required_field']:True})];x=c.post('/api/cases',json={'domain':'aml','evidence':e}).json();r=c.post('/api/cases/'+x['id']+'/review',json={'decision':'approved','note':'Demo evidence reviewed'});assert r.status_code==200 and r.json()['status']=='approved'
