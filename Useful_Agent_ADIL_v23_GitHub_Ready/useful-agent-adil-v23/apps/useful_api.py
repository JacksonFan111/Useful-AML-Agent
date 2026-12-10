"""Simple v2.3 entry; retains v2.2 reporting endpoints behind the same local server."""
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from adil.core import ROOT
from adil import useful as u
from apps.native_api import app as research
app=FastAPI(title='Useful Agent',version='2.3.0')
@app.exception_handler(u.Stale)
async def stale(req,e):return JSONResponse({'error':str(e)},status_code=409)
@app.exception_handler(ValueError)
async def invalid(req,e):return JSONResponse({'error':str(e)},status_code=422)
@app.exception_handler(KeyError)
async def missing(req,e):return JSONResponse({'error':'Unknown record'},status_code=404)
@app.get('/')
def home():return FileResponse(ROOT/'frontend/offline/useful.html')
@app.get('/reporting')
def reporting():return FileResponse(ROOT/'frontend/offline/native.html')
@app.get('/api/health')
def health():return {'ok':True,'version':'2.3','mode':'local_research','production_writes':False}
@app.get('/api/useful/sample')
def sample():return u.sample()
@app.post('/api/useful/source')
def source(req:u.SourceCSV):return u.import_csv(req)
@app.get('/api/useful/source/{key}')
def read_source(key:str):return u.get_source(key)
@app.get('/api/useful/memory')
def memory():return u.state()
@app.post('/api/useful/memory')
def remember(req:u.Preference):return u.change(req)
@app.post('/api/useful/forget')
def forget(req:u.Forget):return u.change(req)
@app.post('/api/useful/run')
def run(req:u.Task):return u.run(req)
@app.get('/api/useful/history')
def history():return u.history()
@app.post('/api/useful/interpret')
def interpret(req:u.Interpret):return u.interpret(req)
app.mount('/',research)
