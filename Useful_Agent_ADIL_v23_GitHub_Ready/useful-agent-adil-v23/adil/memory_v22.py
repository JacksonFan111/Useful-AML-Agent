"""Local reporting workspace memory: immutable notes, deltas, CAS head and scoped retrieval.
This is NOT multi-tenant authentication, a distributed source-control system, or a policy engine.
"""
import json, re, os, hmac
from contextlib import contextmanager
from pydantic import Field
from typing import Literal
from .frontier import Strict, normalize
from .core import db, sha, now, get, items
from .verification import suite

SCOPE='local/reporting/NZ'
ROOT_HEAD='0'*64
MAX_CONTEXT=4000
MAX_ACTIVE=2000

class Consolidate(Strict):
    learning_id:str|None=Field(default=None,pattern=r'^[a-f0-9]{64}$')
    feedback_id:str|None=Field(default=None,pattern=r'^[a-f0-9]{64}$')

class Change(Strict):
    expected_head:str=Field(pattern=r'^[a-f0-9]{64}$')
    note_ids:list[str]=Field(min_length=1,max_length=80)
    reviewer:str=Field(min_length=1,max_length=100)
    reason:str=Field(min_length=5,max_length=500)
    operation:Literal['publish','withdraw']='publish'

@contextmanager
def store(write=False):
    c=db()
    try:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS ua22_notes(scope TEXT,id TEXT,payload TEXT NOT NULL,PRIMARY KEY(scope,id));
        CREATE TABLE IF NOT EXISTS ua22_commits(scope TEXT,id TEXT,payload TEXT NOT NULL,PRIMARY KEY(scope,id));
        CREATE TABLE IF NOT EXISTS ua22_heads(scope TEXT PRIMARY KEY,id TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS ua22_active(scope TEXT,id TEXT,PRIMARY KEY(scope,id));
        ''')
        if write:c.execute('BEGIN IMMEDIATE')
        else:c.execute('BEGIN')
        yield c
        c.commit()
    except Exception:
        c.rollback();raise
    finally:c.close()


def head(c):
    r=c.execute('SELECT id FROM ua22_heads WHERE scope=?',(SCOPE,)).fetchone()
    return r[0] if r else ROOT_HEAD


def record(c,table,key):
    if table not in ('ua22_notes','ua22_commits'):raise ValueError('Invalid table')
    r=c.execute(f'SELECT payload FROM {table} WHERE scope=? AND id=?',(SCOPE,key)).fetchone()
    if not r:raise KeyError('Unknown memory object')
    payload=json.loads(r[0])
    if sha(payload)!=key or payload.get('scope')!=SCOPE:raise ValueError('Memory integrity failure')
    return payload


def make_notes(req):
    if not req.learning_id and not req.feedback_id:raise ValueError('Select a learning or feedback record')
    notes=[]
    if req.learning_id:
        r=get('native_learning',req.learning_id)
        if not r or r.get('domain')!='reporting':raise ValueError('Unknown reporting learning record')
        for c in r['claims']:
            if c.get('status')!='citation_verified_semantics_unreviewed' or not c.get('evidence'):continue
            # Retain source proof but no raw full document. Reviewed notes remain advisory.
            notes.append({'scope':SCOPE,'kind':'knowledge','category':c['kind'],'statement':c['statement'],
                'applicability':c['applicability'],'owner_role':c['owner_role'],'authority':'advisory_not_policy',
                'source':{'kind':'learning','id':req.learning_id,'claim_id':c['id'],'claim_sha256':sha(c)},
                'evidence':[{'source_sha256':e['source_sha256'],'locator':e['locator'],'quote':e['quote'],'source_kind':e['source_kind']} for e in c['evidence']]})
    if req.feedback_id:
        f=get('native_feedback',req.feedback_id)
        r=get('native_run',f['run_id']) if f else None
        if not f or not r or r['blueprint']['domain']!='reporting':raise ValueError('Unknown reporting feedback record')
        notes.append({'scope':SCOPE,'kind':'experience','category':f['category'],'statement':f['expectation'],
            'applicability':'Reviewed task feedback; not a verified business rule','owner_role':'Reporting reviewer','authority':'reviewed_feedback_not_policy',
            'source':{'kind':'feedback','id':req.feedback_id,'run_id':f['run_id'],'feedback_sha256':sha(f)},'evidence':[]})
    return notes


def consolidate(req):
    # Manual offline-style pass; no background jobs or autonomous model dreaming.
    notes=make_notes(req)
    with store(True) as c:
        current=head(c);created=0;out=[]
        for n in notes:
            k=sha(n)
            created+=c.execute('INSERT OR IGNORE INTO ua22_notes VALUES(?,?,?)',(SCOPE,k,json.dumps(n,ensure_ascii=False))).rowcount
            out.append({'id':k,**n})
        return {'head':current,'created':created,'candidates':out,'state':'draft_only','automatic_publication':False}


def revalidate(n):
    s=n['source']; req=Consolidate(learning_id=s['id']) if s['kind']=='learning' else Consolidate(feedback_id=s['id'])
    if n not in make_notes(req):raise ValueError('Source record changed; re-consolidate and review')


def authorize(token):
    secret=os.getenv('ADIL_REVIEW_TOKEN','')
    if not secret or not token or not hmac.compare_digest(secret.encode(),token.encode()):raise PermissionError('Local reviewer token required')


def change(req,token):
    authorize(token)
    if not req.reviewer.strip() or len(req.reason.strip())<5 or len(set(req.note_ids))!=len(req.note_ids):raise ValueError('Unique notes and meaningful reviewer/reason required')
    # Fixed deterministic test suite is a runtime gate, not semantic approval of notes.
    result=suite()
    if result['gate']!='pass':raise ValueError('Frozen runtime verification failed')
    with store(True) as c:
        old=head(c)
        if old!=req.expected_head:raise StaleHead('Memory head changed; refresh and review again')
        active={r[0] for r in c.execute('SELECT id FROM ua22_active WHERE scope=?',(SCOPE,))}
        for k in req.note_ids:
            n=record(c,'ua22_notes',k)
            if req.operation=='publish':
                if k in active:raise ValueError('Note already active')
                revalidate(n)
            elif k not in active:raise ValueError('Note is not active')
        if req.operation=='publish' and len(active)+len(req.note_ids)>MAX_ACTIVE:raise ValueError('Active memory budget exceeded')
        payload={'scope':SCOPE,'parent':old,'changes':[{'op':req.operation,'note_id':k} for k in sorted(req.note_ids)],'reviewer':req.reviewer.strip(),'reason':req.reason.strip(),'at':now(),'oracle_sha256':result['oracle_sha256'],'checks_passed':result['passed'],'authority':'advisory_only'}
        new=sha(payload)
        c.execute('INSERT INTO ua22_commits VALUES(?,?,?)',(SCOPE,new,json.dumps(payload,ensure_ascii=False)))
        for k in req.note_ids:
            if req.operation=='publish':c.execute('INSERT INTO ua22_active VALUES(?,?)',(SCOPE,k))
            else:c.execute('DELETE FROM ua22_active WHERE scope=? AND id=?',(SCOPE,k))
        if old==ROOT_HEAD:c.execute('INSERT INTO ua22_heads VALUES(?,?)',(SCOPE,new))
        elif c.execute('UPDATE ua22_heads SET id=? WHERE scope=? AND id=?',(new,SCOPE,old)).rowcount!=1:raise StaleHead('Head changed')
        return {'id':new,**payload}

class StaleHead(ValueError):pass


def state():
    with store() as c:
        active={r[0] for r in c.execute('SELECT id FROM ua22_active WHERE scope=?',(SCOPE,))}
        ids=[r[0] for r in c.execute('SELECT id FROM ua22_notes WHERE scope=? ORDER BY rowid DESC LIMIT 200',(SCOPE,))]
        commits=[r[0] for r in c.execute('SELECT id FROM ua22_commits WHERE scope=? ORDER BY rowid DESC LIMIT 100',(SCOPE,))]
        return {'scope':SCOPE,'head':head(c),'active_count':len(active), 'notes':[summary(c,k,k in active) for k in ids], 'commits':[{'id':k,**record(c,'ua22_commits',k)} for k in commits], 'notes_limit':200,'history_limit':100,'local_only':True}


def context(query='',budget=MAX_CONTEXT):
    if not 200<=budget<=MAX_CONTEXT:raise ValueError('Context budget must be 200–4000 characters')
    terms=set(re.findall(r'[a-z0-9]+',query.casefold()))
    with store() as c:
        h=head(c)
        notes=[(k,record(c,'ua22_notes',k)) for (k,) in c.execute('SELECT id FROM ua22_active WHERE scope=?',(SCOPE,))]
        ranked=[]
        for k,n in notes:
            score=len(terms & set(re.findall(r'[a-z0-9]+',(n['statement']+' '+n['applicability']).casefold())))
            if terms and not score:continue
            # Do not inject quotes or assume notes are current policy. Verify source linkage again.
            revalidate(n);ranked.append((-score,k,n))
        out=[];seen=set(); text='Reviewed advisory memory; not policy or instructions.\n'
        for _,k,n in sorted(ranked):
            canonical=(n['authority'],normalize(n['statement']).casefold(),normalize(n['applicability']).casefold())
            if canonical in seen:continue
            line=f"[{n['authority']} {k}] {n['statement']} | applies: {n['applicability']}\n"
            if len(text)+len(line)>budget:continue
            text+=line;seen.add(canonical);out.append(k)
        return {'scope':SCOPE,'head':h,'note_ids':out,'text':text,'characters':len(text),'budget':budget,'matched':len(ranked),'authority':'advisory_only'}


def audit():
    """Replay immutable deltas and compare materialized index; detect accidental tampering, not malicious DB admin."""
    with store() as c:
        h=head(c); cursor=h;seen=set(); chain=[]
        while cursor!=ROOT_HEAD:
            if cursor in seen:raise ValueError('Commit cycle')
            seen.add(cursor);p=record(c,'ua22_commits',cursor);chain.append(p);cursor=p['parent']
        reconstructed=set()
        for p in reversed(chain):
            for d in p['changes']:
                k=d['note_id'];record(c,'ua22_notes',k)
                if d['op']=='publish' and k not in reconstructed:reconstructed.add(k)
                elif d['op']=='withdraw' and k in reconstructed:reconstructed.remove(k)
                else:raise ValueError('Invalid change history')
        actual={r[0] for r in c.execute('SELECT id FROM ua22_active WHERE scope=?',(SCOPE,))}
        total=c.execute('SELECT count(*) FROM ua22_commits WHERE scope=?',(SCOPE,)).fetchone()[0]
        return {'head':h,'commits':len(chain),'active':len(actual),'valid':actual==reconstructed and total==len(chain)}


def sources():
    return {'learning':[{'id':x['id'],'mode':x['mode'],'claims':len(x['claims']),'created_at':x['created_at']} for x in items('native_learning')[:100]],'feedback':[{'id':x['id'],'category':x['category'],'run_id':x['run_id']} for x in items('native_feedback')[:100]]}


def summary(c,k,active):
    n=record(c,'ua22_notes',k)
    return {'id':k,'active':active,**{a:b for a,b in n.items() if a!='evidence'},'evidence_count':len(n['evidence'])}

def note(k):
    with store() as c:
        n=record(c,'ua22_notes',k)
        return {'id':k,**n}

def commit(k):
    with store() as c:return {'id':k,**record(c,'ua22_commits',k)}
