"""Explicit local reviewer gate. Synthetic preview releases only; never modifies base packs."""
import hmac, os, json, uuid
from contextlib import closing
from pydantic import BaseModel,ConfigDict,Field
from .core import db,pack,get,sha,now,Ingestion,build_case,validate_case
from .journal import artifact,read_artifact

class ReleaseRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    candidate_id:str=Field(min_length=1,max_length=80)
    expected_current:str|None=None
    reviewer:str=Field(min_length=1,max_length=100)
    note:str=Field(min_length=1,max_length=2000)
class RollbackRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected_current:str
    target:str|None=None
    reviewer:str=Field(min_length=1,max_length=100)
    note:str=Field(min_length=1,max_length=2000)

def authorize(token):
    expected=os.environ.get('ADIL_REVIEW_TOKEN','')
    if len(expected)<16 or not token or not hmac.compare_digest(expected,token):raise PermissionError('Local reviewer token required; set ADIL_REVIEW_TOKEN (at least 16 characters) before startup')

def schema(c):
    c.execute('CREATE TABLE IF NOT EXISTS domain_releases (id TEXT PRIMARY KEY, domain TEXT NOT NULL, digest TEXT NOT NULL, candidate TEXT NOT NULL UNIQUE)')
    c.execute('CREATE TABLE IF NOT EXISTS release_heads (domain TEXT PRIMARY KEY, id TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS release_events (seq INTEGER PRIMARY KEY AUTOINCREMENT, domain TEXT NOT NULL, digest TEXT NOT NULL)')

def head(c,domain):
    row=c.execute('SELECT id FROM release_heads WHERE domain=?',(domain,)).fetchone();return row[0] if row else None

def lookup(c,domain,rid):
    row=c.execute('SELECT digest FROM domain_releases WHERE domain=? AND id=?',(domain,rid)).fetchone()
    if row is None:raise ValueError('Unknown release in domain')
    return read_artifact(row[0])

def set_head(c,d,rid):c.execute('INSERT INTO release_heads VALUES (?,?) ON CONFLICT(domain) DO UPDATE SET id=excluded.id',(d,rid))

def state(d):
    pack(d)
    with closing(db()) as c,c:
        schema(c);current=head(c,d);rows=c.execute('SELECT id,digest FROM domain_releases WHERE domain=? ORDER BY rowid DESC',(d,)).fetchall();events=c.execute('SELECT digest FROM release_events WHERE domain=? ORDER BY seq',(d,)).fetchall()
    return dict(domain=d,current=current,releases=[read_artifact(r[1]) for r in rows],events=[read_artifact(e[0]) for e in events],mode='synthetic_preview_only')

def publish(d,request,token):
    authorize(token);p=pack(d);r=ReleaseRequest.model_validate(request)
    if not r.reviewer.strip() or not r.note.strip():raise ValueError('Reviewer and reason required')
    c=get('candidate',r.candidate_id)
    if not c or c.get('domain')!=d or c.get('status')!='candidate_ready_for_human_review':raise ValueError('Candidate not eligible')
    # Recompute from current trusted sources and evaluation fixtures. Do not trust a caller's mapping.
    fresh=Ingestion().run(d)
    keys=('status','snapshot_sha256','active_pack_sha256','candidate_mapping','claims','regression','heldout_after','evidence_valid')
    if fresh['status']!='candidate_ready_for_human_review' or any(fresh[k]!=c.get(k) for k in keys):raise ValueError('Candidate stale or altered; rerun workflow')
    release=dict(id=str(uuid.uuid4()),domain=d,candidate_id=r.candidate_id,base_sha256=sha(p),snapshot_sha256=fresh['snapshot_sha256'],mapping=fresh['candidate_mapping'],reviewer=r.reviewer,note=r.note,at=now(),previous=r.expected_current,mode='synthetic_preview_only')
    digest=artifact(release);ev=artifact(dict(action='publish',domain=d,previous=r.expected_current,current=release['id'],reviewer=r.reviewer,note=r.note,at=now()))
    with closing(db()) as conn,conn:
        schema(conn);conn.execute('BEGIN IMMEDIATE')
        if head(conn,d)!=r.expected_current:raise ValueError('Release head changed; reload')
        if conn.execute('SELECT 1 FROM domain_releases WHERE candidate=?',(r.candidate_id,)).fetchone():raise ValueError('Candidate already released')
        conn.execute('INSERT INTO domain_releases VALUES (?,?,?,?)',(release['id'],d,digest,r.candidate_id));set_head(conn,d,release['id']);conn.execute('INSERT INTO release_events(domain,digest) VALUES (?,?)',(d,ev))
    return release

def rollback(d,request,token):
    authorize(token);pack(d);r=RollbackRequest.model_validate(request)
    if not r.reviewer.strip() or not r.note.strip() or r.target==r.expected_current:raise ValueError('Invalid rollback')
    if r.target is not None:
        with closing(db()) as c,c:schema(c);lookup(c,d,r.target)
    ev=artifact(dict(action='rollback',domain=d,previous=r.expected_current,current=r.target,reviewer=r.reviewer,note=r.note,at=now()))
    with closing(db()) as c,c:
        schema(c);c.execute('BEGIN IMMEDIATE')
        if head(c,d)!=r.expected_current:raise ValueError('Release head changed; reload')
        set_head(c,d,r.target);c.execute('INSERT INTO release_events(domain,digest) VALUES (?,?)',(d,ev))
    return state(d)

def preview(d):
    s=state(d);r=next((x for x in s['releases'] if x['id']==s['current']),None);p=pack(d)
    # Current sources must still support a released mapping. Block preview on drift.
    if r:
        fresh=Ingestion().run(d)
        if fresh['status']!='candidate_ready_for_human_review' or fresh['snapshot_sha256']!=r['snapshot_sha256'] or fresh['candidate_mapping']!=r['mapping'] or r['base_sha256']!=sha(p):raise ValueError('Released preview stale; rerun and review')
    a=r['mapping'] if r else {};fixture=next((x for x in Ingestion().load('gold.json')[d]['heldout'] if x['expected'] is not None and x['input'].lower()!=p['policy']['required_type'].lower()),None)
    if not fixture:raise ValueError('No preview fixture')
    e=[dict(type=fixture['input'],text='Synthetic release preview, not operational data',attributes={})]
    case=build_case(d,e,a)
    return dict(domain=d,release_id=s['current'],mapping=a,case=case,valid=validate_case(case),mode='synthetic_preview_only',persisted=False)
