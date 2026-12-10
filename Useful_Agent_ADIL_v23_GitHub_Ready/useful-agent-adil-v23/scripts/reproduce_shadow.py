"""Run the real-file HTTP experiment. Private inputs supplied by operator, never bundled.
Print aggregate metrics only. The cache mutation is in-memory and leaves original bytes untouched.
"""
import argparse,base64,io,json,os,tempfile,time,zipfile,sys
from pathlib import Path
from decimal import Decimal
from defusedxml import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from adil import shadow,frontier
from fastapi.testclient import TestClient
from apps.api.main import app

def convert(path):
    j=json.loads(path.read_text());return [{'kind':'judgment' if ('draft_status' in r['id'] or 'source_change' in r['id'] or 'restatement' in r['id']) else 'rule','statement':r['statement'],'applicability':'Managed funds survey; applicability unreviewed','owner_role':'Reporting owner','evidence':[{'source_id':'S1' if e['source']=='pdf' else 'S2','locator':e['locator'],'quote':e['quote']} for e in r['evidence']]} for r in j['rules']]

def mutate_cache(raw,sheet,cell):
    ns=frontier.NS; rel=frontier.REL
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        root=ET.fromstring(z.read('xl/workbook.xml'));s=next(s for s in root.findall('s:sheets/s:sheet',ns) if s.attrib['name']==sheet)
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'));target=next(r.attrib['Target'] for r in rels if r.attrib['Id']==s.attrib[rel]);path=target.lstrip('/') if target.startswith('/') else 'xl/'+target
        import re
        data=z.read(path);pat=rb'(<c\b[^>]*\br="'+cell.encode()+rb'"[^>]*>.*?<v>)([^<]+)(</v>)'
        def repl(m):return m[1]+str(Decimal(m[2].decode())+1).encode()+m[3]
        new,n=re.subn(pat,repl,data,count=1,flags=re.S);assert n==1
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as out:
            for info in z.infolist():out.writestr(info.filename,new if info.filename==path else z.read(info.filename))
    return b.getvalue()

def main():
    a=argparse.ArgumentParser();a.add_argument('pdf',type=Path);a.add_argument('xlsx',type=Path);a.add_argument('--historical-proposals',type=Path);a.add_argument('--sheet',default='Summary validation');a.add_argument('--column',default='E');a.add_argument('--mutate-cell',default='E8');args=a.parse_args()
    raw=[p.read_bytes() for p in [args.pdf,args.xlsx]];payload={'scope':{'domain':'reporting','jurisdiction':'NZ','topic':'Legacy validation'},'documents':[{'name':p.name,'content_b64':base64.b64encode(b).decode()} for p,b in zip([args.pdf,args.xlsx],raw)],'sheet':args.sheet,'column':args.column,'mode':'replay' if args.historical_proposals else 'inspect','proposals':convert(args.historical_proposals) if args.historical_proposals else []}
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['ADIL_DB']=str(Path(tmp)/'audit.sqlite');t=time.perf_counter()
        with TestClient(app) as client:
            res=client.post('/api/shadow/run',json=payload);res.raise_for_status();r=res.json();elapsed=time.perf_counter()-t
            repeat=client.post('/api/shadow/run',json=payload);repeat.raise_for_status();q=client.get('/api/shadow/reviews').json()
            assert repeat.json()['run_fingerprint']==r['run_fingerprint'] and len(q)==1
    c=r['comparison'];m=shadow.compare(mutate_cache(raw[1],args.sheet,args.mutate_cell),args.sheet,args.column)
    report={'http':res.status_code,'mode':r['mode'],'pdf_pages':r['sources'][0]['metadata']['pages'],'xlsx_sheets':len(r['sources'][1]['metadata']['worksheets']),'xlsx_formula_cells':r['sources'][1]['metadata']['formula_cells'],'planned_model_batches':r['planned_model_batches'],'claims':len(r['claims']),'verified_citations':sum(len(x['evidence']) for x in r['claims']),'rejected_claims':len(r['rejected']),'comparison':{k:v for k,v in c.items() if k!='rows'},'cache_perturbation':{k:v for k,v in m.items() if k not in ('rows','dependency_steps')},'elapsed_seconds':round(elapsed,3),'idempotent_review_records':len(q),'original_files_unchanged':all(p.read_bytes()==b for p,b in zip([args.pdf,args.xlsx],raw)),'limitations':['Replay is historical model-assisted proposals, not a fresh Claude call.','Parity uses cached legacy results and a single workbook, not independent business correctness.','One in-memory cache perturbation; no production writes.']}
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
