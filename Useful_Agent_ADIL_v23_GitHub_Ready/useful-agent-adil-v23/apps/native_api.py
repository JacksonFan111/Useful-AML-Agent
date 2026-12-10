"""Independent native reporting application; legacy studios remain separate."""
from fastapi import FastAPI, Header
from zipfile import BadZipFile
from pypdf.errors import PdfReadError
from fastapi.responses import JSONResponse, FileResponse
from adil import native, memory_v22, verification
from adil.core import ROOT, get, items
app=FastAPI(title='ADIL Native Reporting',version='2.2.0')
@app.exception_handler(BadZipFile)
@app.exception_handler(PdfReadError)
@app.exception_handler(ValueError)
async def invalid(request,e):return JSONResponse({'error':str(e)},status_code=422)
@app.exception_handler(PermissionError)
async def denied(request,e):return JSONResponse({'error':str(e)},status_code=403)
@app.exception_handler(KeyError)
async def missing(request,e):return JSONResponse({'error':'Unknown resource'},status_code=404)
@app.get('/')
def home():return FileResponse(ROOT/'frontend/offline/native.html')
@app.get('/api/health')
def health():return {'ok':True,'version':'2.2','mode':'local_research','production_writes':False}
@app.get('/api/sample')
def sample():return native.sample()
@app.post('/api/learn')
def learn(req:native.Learn):return native.learn(req)
@app.post('/api/build')
def build(req:native.Build):return native.build(req)
@app.post('/api/run')
def run(req:native.Run):return native.execute(req)
@app.post('/api/import-historical')
def import_historical(req:native.Historical):return native.historical(req)
@app.get('/api/runs')
def runs():return [{k:v for k,v in x.items() if k not in ('rows','blueprint')} for x in items('native_run')]
@app.get('/api/runs/{rid}')
def detail(rid:str):
    r=get('native_run',rid)
    if r is None:raise KeyError(rid)
    return r
@app.post('/api/runs/{rid}/review')
def review(rid:str,req:native.Review,x_review_token:str|None=Header(default=None)):return native.review(rid,req,x_review_token)
@app.post('/api/runs/{rid}/feedback')
def feedback(rid:str,req:native.Feedback):return native.feedback(rid,req)
@app.get('/api/feedback')
def all_feedback():return items('native_feedback')

@app.exception_handler(memory_v22.StaleHead)
async def stale(request,e):return JSONResponse({'error':str(e)},status_code=409)
@app.get('/memory')
def memory_home():return FileResponse(ROOT/'frontend/offline/memory_v22.html')
@app.get('/api/memory/sources')
def memory_sources():return memory_v22.sources()
@app.get('/api/memory/state')
def memory_state():return memory_v22.state()
@app.post('/api/memory/consolidate')
def memory_consolidate(req:memory_v22.Consolidate):return memory_v22.consolidate(req)
@app.post('/api/memory/change')
def memory_change(req:memory_v22.Change,x_review_token:str|None=Header(default=None)):return memory_v22.change(req,x_review_token)
@app.get('/api/memory/context')
def memory_context(q:str='',budget:int=4000):return memory_v22.context(q,budget)
@app.get('/api/memory/audit')
def memory_audit():return memory_v22.audit()
@app.get('/api/verify')
def verify_runtime(split:str='all'):return verification.suite(split)

@app.get('/api/memory/notes/{key}')
def memory_note(key:str):return memory_v22.note(key)
@app.get('/api/memory/changesets/{key}')
def memory_commit(key:str):return memory_v22.commit(key)
