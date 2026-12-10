import os, threading, uuid
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from adil.core import ROOT,DOMAINS,pack,build_case,review,put,get,items,Ingestion,sha
from adil.harness import catalog,template,compile_graph,run,REGISTRY
from adil import journal,releases,guided,expertise,learning_lab
from adil.sources import inventory
app=FastAPI(title='ADIL Workflow Studio',version='0.9.0');lock=threading.RLock()
@app.exception_handler(ValueError)
async def value_error(request,e):return JSONResponse({'error':str(e)},status_code=422)
@app.exception_handler(KeyError)
async def key_error(request,e):return JSONResponse({'error':'Missing or unknown field: '+str(e)},status_code=422)
@app.get('/api/health')
def health():return {'ok':True,'mode':'synthetic_demo','backend':'Python FastAPI','version':'0.9.0'}
@app.get('/api/domains')
def domains():return [{k:v for k,v in d.items() if k!='fixture'} for d in DOMAINS.values()]
@app.get('/api/cases')
def cases():return items('case')
@app.get('/api/workflows/catalog')
def nodes():return {'nodes':catalog()}
@app.post('/api/workflows/load')
def load(b:dict):
    d=b['domain'];pack(d);g=get('workflow',d,template(d));compile_graph(g);return g
@app.post('/api/workflows/save')
def save(g:dict):
    compile_graph(g);put('workflow',g['domain'],g);return g
@app.post('/api/workflows/run')
def execute(g:dict):
    with lock:return run(g)
@app.get('/api/runs')
def runs():return [{k:v for k,v in r.items() if k!='nodes'} for r in items('run')]
@app.get('/api/runs/{rid}')
def detail(rid:str):
    r=get('run',rid)
    if r is None:raise HTTPException(404,'Unknown run')
    return r
@app.post('/api/corpus/refresh')
def refresh(b:dict):
    with lock:return Ingestion().refresh(b['domain'])
@app.post('/api/sandbox')
def sandbox(b:dict):return Ingestion().run(b['domain'])
@app.post('/api/cases')
def create(b:dict):
    c=build_case(b['domain'],b.get('evidence'));put('case',c['id'],c);return c
@app.post('/api/cases/{cid}/review')
def case_review(cid:str,b:dict):return review(cid,b['decision'],b['note'])
@app.post('/api/proposals')
def propose(b:dict):
    d=pack(b['domain']);rs=b['records'];known={d['policy']['required_type'],*[x['type'] for x in d['fixture']['evidence']]}
    if not isinstance(rs,list) or len(rs)>100 or any(not isinstance(x,dict) or not isinstance(x.get('type'),str) for x in rs):raise ValueError('Invalid records')
    rows=[dict(record_id=i+1,source_type=r['type'],classification='known' if r['type'] in known else 'unmapped') for i,r in enumerate(rs)]
    return dict(proposal_id=str(uuid.uuid4()),domain=d['id'],base_version=d['version'],base_sha256=sha(d),status='draft_only',classifications=rows,candidate_types=sorted({r['source_type'] for r in rows if r['classification']=='unmapped'}),required_next_steps=['Confirm source authority','Run regression tests','Human review'])
@app.exception_handler(PermissionError)
async def permission_error(request,e):return JSONResponse({'error':str(e)},status_code=403)
@app.get('/api/kernel/contracts')
def contracts():return {'abi':'adil.tool/1','tools':REGISTRY.manifest()}
@app.get('/api/sources/{domain}')
def source_inventory(domain:str):return inventory(domain)
@app.get('/api/journals')
def journals():return journal.runs()
@app.get('/api/journal/{rid}')
def run_journal(rid:str):return journal.history(rid)
@app.get('/api/artifacts/{digest}')
def read_artifact(digest:str):return journal.read_artifact(digest)
@app.get('/api/candidates/{domain}')
def candidates(domain:str):
    pack(domain);return [{'candidate_id':x['candidate_id'],'domain':domain,'status':x['status'],'snapshot_sha256':x['snapshot_sha256'],'mapping':x['candidate_mapping'],'regression':x['regression']} for x in items('candidate') if x['domain']==domain]
@app.get('/api/releases/{domain}')
def release_state(domain:str):return releases.state(domain)
@app.post('/api/releases/{domain}/publish')
def publish(domain:str,b:releases.ReleaseRequest,x_adil_review_token:str|None=Header(default=None)):
    with lock:return releases.publish(domain,b,x_adil_review_token)
@app.post('/api/releases/{domain}/rollback')
def rollback(domain:str,b:releases.RollbackRequest,x_adil_review_token:str|None=Header(default=None)):
    with lock:return releases.rollback(domain,b,x_adil_review_token)
@app.get('/api/releases/{domain}/preview')
def release_preview(domain:str):return releases.preview(domain)
@app.get('/api/guided/options')
def guided_options():return guided.options()
@app.post('/api/guided/run')
def guided_run(b:guided.GuidedRequest):
    with lock:return guided.execute(b)
@app.get('/api/guided/feedback')
def feedback_export():return {'status':'draft_only','examples':items('guided_feedback')}
@app.post('/api/guided/{report_id}/feedback')
def guided_feedback(report_id:str,b:guided.FeedbackRequest):
    with lock:return guided.feedback(report_id,b)
@app.get('/studio')
def advanced_studio():
    from fastapi.responses import FileResponse
    return FileResponse(ROOT/'frontend/offline/studio.html')
@app.get('/api/expertise/options')
def expertise_options():return expertise.options()
@app.post('/api/expertise/run')
def expertise_run(b:expertise.Request):
    with lock:return expertise.execute(b)
@app.get('/expertise')
def expertise_studio():
    from fastapi.responses import FileResponse
    return FileResponse(ROOT/'frontend/offline/expertise.html')
@app.post('/api/learn')
def learn_upload(b:learning_lab.LearnRequest):
    with lock:return learning_lab.learn(b)
@app.post('/api/learn/work')
def work_upload(b:learning_lab.WorkRequest):
    with lock:return learning_lab.work(b)
@app.post('/api/learn/feedback')
def feedback_upload(b:learning_lab.FeedbackRequest):
    with lock:return learning_lab.feedback(b)
@app.post('/api/learn/refine')
def refine_upload(b:learning_lab.RefineRequest):
    with lock:return learning_lab.refine(b)
@app.get('/learn')
def learning_studio():
    from fastapi.responses import FileResponse
    return FileResponse(ROOT/'frontend/offline/learn.html')
from adil import frontier
@app.post('/api/frontier/learn')
def frontier_learn(b:frontier.Request):
    return frontier.execute(b)
@app.get('/frontier')
def frontier_studio():
    from fastapi.responses import FileResponse
    return FileResponse(ROOT/'frontend/offline/frontier.html')
from adil import shadow, shadow_queue
@app.post('/api/shadow/run')
def shadow_run(b:shadow.Request):
    result=shadow.run(b)
    result['inbox']=shadow_queue.enqueue(result)
    return result
@app.get('/api/shadow/reviews')
def shadow_reviews():return items('shadow_review')
@app.post('/api/shadow/reviews/{key}')
def shadow_review(key:str,b:shadow_queue.Review,x_review_token:str|None=Header(default=None)):
    try:return shadow_queue.review(key,b,x_review_token)
    except PermissionError as e:raise HTTPException(403,str(e))
@app.get('/shadow')
def shadow_studio():
    from fastapi.responses import FileResponse
    return FileResponse(ROOT/'frontend/offline/shadow.html')
app.mount('/', StaticFiles(directory=os.environ.get('ADIL_WEB',str(ROOT/'frontend/offline')),html=True),name='web')
