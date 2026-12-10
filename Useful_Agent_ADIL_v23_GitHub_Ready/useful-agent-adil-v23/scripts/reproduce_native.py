"""Private originals are supplied by the operator. Output only aggregate metrics."""
import base64,json,os,sys,tempfile,time,argparse
from pathlib import Path
from decimal import Decimal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from apps.native_api import app
from reproduce_shadow import convert
from adil import native

def main():
    p=argparse.ArgumentParser();p.add_argument('pdf',type=Path);p.add_argument('xlsx',type=Path);p.add_argument('--historical-proposals',type=Path);p.add_argument('--expected',type=Path,required=True,help='Private JSON mapping of group|measure to independently calculated NZD-million value');a=p.parse_args()
    paths=[a.pdf,a.xlsx];raw=[f.read_bytes() for f in paths];docs=[{'name':f.name,'content_b64':base64.b64encode(b).decode()} for f,b in zip(paths,raw)]
    with tempfile.TemporaryDirectory() as t:
        os.environ['ADIL_DB']=t+'/native.sqlite';os.environ['ADIL_REVIEW_TOKEN']='test-only';c=TestClient(app);start=time.perf_counter()
        l=c.post('/api/learn',json={'documents':docs,'mode':'replay' if a.historical_proposals else 'inspect','proposals':convert(a.historical_proposals) if a.historical_proposals else []});l.raise_for_status();learn=l.json()
        h=c.post('/api/import-historical',json={'workbook':docs[1],'confirm_period':True,'learning_id':learn['id']});h.raise_for_status();r=h.json();elapsed=time.perf_counter()-start
        vals={(x['group'],x['measure']):Decimal(x['amount_million']) for x in r['rows']}
        # Independent expectations supplied privately by the operator, never bundled.
        expected={tuple(k.split('|',1)):Decimal(str(v)) for k,v in json.loads(a.expected.read_text()).items()}
        assert set(expected)==set(vals) and len(expected)==6
        matches=sum(vals.get(k)==v for k,v in expected.items());assert matches==len(expected)
        repeat=c.post('/api/import-historical',json={'workbook':docs[1],'confirm_period':True,'learning_id':learn['id']});repeat.raise_for_status();assert repeat.json()['id']==r['id'] and len(c.get('/api/runs').json())==1
        rev=c.post('/api/runs/'+r['id']+'/review',json={'reviewer':'test reviewer','note':'Checked selected historical arithmetic; no submission approval.','decision':'acknowledged'},headers={'X-Review-Token':'test-only'});rev.raise_for_status();assert not rev.json()['submission_allowed']
        feedback=c.post('/api/runs/'+r['id']+'/feedback',json={'category':'coverage','expectation':'Missing inputs must never be inferred as zero.'});feedback.raise_for_status()
        s=c.get('/api/sample').json();f=s['facts'];s['facts']=[x for x in f if x['measure']!='other_withdrawals'];bad=c.post('/api/run',json=s);bad.raise_for_status();assert bad.json()['state']=='needs_changes' and any(x['amount_nzd'] is None for x in bad.json()['rows'])
        s['facts']=f+[f[0]];dup=c.post('/api/run',json=s);assert dup.status_code==422
        print(json.dumps({'learn_http':l.status_code,'run_http':h.status_code,'pdf_pages':learn['sources'][0]['metadata']['pages'],'xlsx_sheets':len(learn['sources'][1]['metadata']['worksheets']),'claims_replayed':len(learn['claims']),'citations_verified':sum(len(x['evidence']) for x in learn['claims']),'facts_imported':r['fact_count'],'native_output_rows':len(r['rows']),'manual_expected_matches':matches,'expected_count':6,'historical_issues':len(r['issues']),'originals_unchanged':all(f.read_bytes()==b for f,b in zip(paths,raw)),'repeat_idempotent':True,'missing_input_blocked':True,'duplicate_input_blocked':True,'review_and_feedback_http':[rev.status_code,feedback.status_code],'submission_allowed':False,'elapsed_seconds':round(elapsed,3),'notes':['One selected historical slice; manual expectations not independent expert labels.','No Excel formula evaluated. No external live model called.','Source aggregate data is unverified, not transaction-level records.']},indent=2))
if __name__=='__main__':main()
