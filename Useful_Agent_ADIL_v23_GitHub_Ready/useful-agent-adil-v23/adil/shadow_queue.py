"""Local aggregate-only review inbox. No source documents, values or claim text retained.
Acknowledging a review never enables writes or a cutover.
"""
import json,os,hmac,sqlite3
from .core import db,now
from .frontier import Strict
from pydantic import Field
from typing import Literal

def enqueue(result):
    c=result['comparison'];key=result['run_fingerprint']
    record={'id':key,'created_at':now(),'domain':result['scope']['domain'],'mode':result['mode'],'counts':{k:c[k] for k in ('target_count','match','mismatch','unsupported','nonzero_calculated')},'claims':len(result['claims']),'rejected':len(result['rejected']),'state':'needs_review','production_writes':0}
    with db() as conn:
        conn.execute('INSERT OR IGNORE INTO objects VALUES(?,?,?)',('shadow_review',key,json.dumps(record)))
        return json.loads(conn.execute('SELECT payload FROM objects WHERE kind=? AND key=?',('shadow_review',key)).fetchone()[0])

class Review(Strict):
    reviewer:str=Field(min_length=1,max_length=100)
    decision:Literal['acknowledged','needs_changes']
    note:str=Field(min_length=5,max_length=500)

def review(key,request,token):
    expected=os.environ.get('ADIL_REVIEW_TOKEN','')
    if not expected or not token or not hmac.compare_digest(expected.encode(),token.encode()):raise PermissionError('Local reviewer token required')
    if not request.reviewer.strip() or len(request.note.strip())<5:raise ValueError('Reviewer and meaningful note required')
    with db() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row=conn.execute('SELECT payload FROM objects WHERE kind=? AND key=?',('shadow_review',key)).fetchone()
        if not row:raise KeyError('Unknown review')
        r=json.loads(row[0])
        if r['state']!='needs_review':raise ValueError('Review already recorded; run a new experiment for changes')
        r.update(state=request.decision,reviewer=request.reviewer,note=request.note,reviewed_at=now())
        conn.execute('UPDATE objects SET payload=? WHERE kind=? AND key=?',(json.dumps(r),'shadow_review',key))
        return r
