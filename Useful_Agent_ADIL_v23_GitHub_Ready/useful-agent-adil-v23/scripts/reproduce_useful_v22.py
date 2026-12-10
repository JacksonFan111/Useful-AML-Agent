"""Rerun private reporting case locally; export aggregate counts only.
The reviewer exercise uses fictional feedback, not approval of private domain claims.
"""
import argparse, base64, json, os, sys, tempfile, time
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from apps.native_api import app
from adil import native, verification
from reproduce_shadow import convert

def main():
    p=argparse.ArgumentParser();p.add_argument('pdf',type=Path);p.add_argument('xlsx',type=Path);p.add_argument('prior_proposals',type=Path);a=p.parse_args()
    paths=[a.pdf,a.xlsx];raw=[x.read_bytes() for x in paths];docs=[{'name':x.name,'content_b64':base64.b64encode(b).decode()} for x,b in zip(paths,raw)]
    # Independent arithmetic over openpyxl cached cell values, no new Excel calculation.
    wb=load_workbook(a.xlsx,read_only=True,data_only=True);sheet=wb['6'];rows=list(sheet.iter_rows(min_row=10,max_row=13,min_col=4,max_col=5,values_only=True));wb.close()
    expected={}
    for i,g in enumerate(['KiwiSaver','Other superannuation']):
        d,w=[Decimal(str(x)).quantize(Decimal('.1'))*1000000 for x in (rows[0][i],rows[3][i])]
        expected.update({(g,'deposits'):d,(g,'other_withdrawals'):w,(g,'selected_net'):d-w})
    with tempfile.TemporaryDirectory() as t:
        os.environ['ADIL_DB']=t+'/experiment.sqlite';os.environ['ADIL_REVIEW_TOKEN']='test-review-only';c=TestClient(app)
        def post(path,data,headers=None):
            r=c.post(path,json=data,headers=headers);r.raise_for_status();return r.json()
        start=time.perf_counter()
        l=post('/api/learn',{'documents':docs,'mode':'replay','proposals':convert(a.prior_proposals)})
        r=post('/api/import-historical',{'workbook':docs[1],'confirm_period':True,'learning_id':l['id']})
        elapsed=round(time.perf_counter()-start,3)
        actual={(x['group'],x['measure']):Decimal(x['amount_nzd']) for x in r['rows']};assert expected==actual and len(actual)==6
        d=post('/api/memory/consolidate',{'learning_id':l['id']});rep=post('/api/memory/consolidate',{'learning_id':l['id']});assert d['created']==10 and rep['created']==0
        assert c.get('/api/memory/state').json()['active_count']==0
        # Separate synthetic episode, approved only as a local advisory exercise.
        sample=post('/api/run',native.sample());f=post('/api/runs/'+sample['id']+'/feedback',{'category':'coverage','expectation':'For the synthetic case, confirm source coverage with the owner.'});e=post('/api/memory/consolidate',{'feedback_id':f['id']});req={'expected_head':e['head'],'note_ids':[e['candidates'][0]['id']],'reviewer':'synthetic test reviewer','reason':'Fictional test feedback; no policy approval'}
        hdr={'X-Review-Token':'test-review-only'};commit=post('/api/memory/change',req,hdr);stale=c.post('/api/memory/change',json=req,headers=hdr).status_code;assert stale==409
        ctx=c.get('/api/memory/context?q=coverage').json();assert len(ctx['note_ids'])==1
        post('/api/memory/change',req|{'expected_head':commit['id'],'operation':'withdraw'},hdr);audit=c.get('/api/memory/audit').json();assert audit['valid'] and audit['active']==0
        clean=verification.suite();faults={}
        for fault in ('numeric','missing','review','authority'):
            def mutate(q):
                out=native.execute(q,persist=False)
                if fault=='numeric':out['rows'][0]['amount_nzd']='999'
                elif fault=='missing':out['rows'][0]['amount_nzd']=None
                elif fault=='review':out['issues'].append({'code':'injected'})
                else:out['submission_allowed']=True
                return out
            x=verification.suite(executor=mutate);assert x['gate']=='blocked';faults[fault]={'passed':x['passed'],'total':x['total'],'fingerprint_groups':len(x['fingerprints']),'gate':x['gate']}
        result={'historical':{'pdf_pages':l['sources'][0]['metadata']['pages'],'xlsx_sheets':len(l['sources'][1]['metadata']['worksheets']),'claims_replayed':len(l['claims']),'citations_verified':sum(len(x['evidence']) for x in l['claims']),'facts':r['fact_count'],'outputs':len(r['rows']),'manual_arithmetic_matches':len(actual),'issues':len(r['issues']),'elapsed_seconds':elapsed,'source_files_unchanged':all(x.read_bytes()==b for x,b in zip(paths,raw)),'private_notes_published':0},'memory':{'private_drafts':d['created'],'repeat_new_drafts':rep['created'],'synthetic_context_notes':len(ctx['note_ids']),'synthetic_context_chars':ctx['characters'],'context_budget':ctx['budget'],'stale_http':stale,'changesets':audit['commits'],'active_after_withdrawal':audit['active'],'audit_valid':audit['valid']},'verification':{'clean_passed':clean['passed'],'total':clean['total'],'inner':verification.suite('inner')['passed'],'outer':verification.suite('outer')['passed'],'faults':faults,'oracle_sha256':clean['oracle_sha256']},'limitations':['Prior claims replayed, not newly inferred.','Synthetic review only; no private claims approved.','Public oracle is self-authored, not independent expert or production traffic.','No external model calls or production writes.']}
        print(json.dumps(result,indent=2))
if __name__=='__main__':main()
