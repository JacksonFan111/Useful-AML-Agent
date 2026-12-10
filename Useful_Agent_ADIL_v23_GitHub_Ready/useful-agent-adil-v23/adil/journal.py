"""Append-only events and content-addressed artifacts; SQLite demo backend."""
import json
from contextlib import closing
from .core import db,sha,now

def schema(c):
    c.execute('CREATE TABLE IF NOT EXISTS artifacts (digest TEXT PRIMARY KEY, payload TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS journal (run_id TEXT NOT NULL, seq INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(run_id,seq))')

def artifact(value):
    digest=sha(value)
    with closing(db()) as c, c:
        schema(c); c.execute('INSERT OR IGNORE INTO artifacts VALUES(?,?)',(digest,json.dumps(value,allow_nan=False)))
        row=c.execute('SELECT payload FROM artifacts WHERE digest=?',(digest,)).fetchone()
        if sha(json.loads(row[0]))!=digest:raise ValueError('Artifact integrity failure')
    return digest

def read_artifact(digest):
    with closing(db()) as c, c:
        schema(c);row=c.execute('SELECT payload FROM artifacts WHERE digest=?',(digest,)).fetchone()
    if row is None:raise KeyError('Unknown artifact')
    v=json.loads(row[0]);
    if sha(v)!=digest:raise ValueError('Artifact integrity failure')
    return v

def append(run_id,event,**fields):
    with closing(db()) as c, c:
        schema(c);c.execute('BEGIN IMMEDIATE')
        last=c.execute('SELECT seq,payload FROM journal WHERE run_id=? ORDER BY seq DESC LIMIT 1',(run_id,)).fetchone()
        prior=json.loads(last[1]) if last else None
        item=dict(run_id=run_id,seq=last[0]+1 if last else 0,at=now(),event=event,previous_sha256=prior['sha256'] if prior else None,**fields)
        item['sha256']=sha(item);c.execute('INSERT INTO journal VALUES(?,?,?)',(run_id,item['seq'],json.dumps(item,allow_nan=False)))
    return item

def history(run_id):
    with closing(db()) as c,c:
        schema(c);rows=c.execute('SELECT seq,payload FROM journal WHERE run_id=? ORDER BY seq',(run_id,)).fetchall()
    if not rows:raise KeyError('Unknown journal')
    out=[];prev=None
    for seq,raw in rows:
        x=json.loads(raw)
        if seq!=len(out) or x['seq']!=seq or x['run_id']!=run_id or x['previous_sha256']!=prev or sha({k:v for k,v in x.items() if k!='sha256'})!=x['sha256']:raise ValueError('Journal integrity failure')
        prev=x['sha256'];out.append(x)
    return dict(run_id=run_id,status=out[-1].get('status','interrupted_or_running') if out[-1]['event']=='run_finished' else 'interrupted_or_running',events=out)

def runs():
    with closing(db()) as c,c:
        schema(c);ids=[x[0] for x in c.execute('SELECT run_id FROM journal WHERE seq=0 ORDER BY rowid DESC LIMIT 100')]
    return [dict(run_id=r,status=history(r)['status']) for r in ids]
