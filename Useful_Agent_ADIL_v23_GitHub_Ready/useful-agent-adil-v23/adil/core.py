"""Deterministic, synthetic-only reference kernel. No model is required."""
import copy, hashlib, json, os, re, sqlite3, uuid
from datetime import datetime, timezone, date
from pathlib import Path
from .documents import extract
ROOT=Path(__file__).resolve().parents[1]
DOMAINS={p.stem:json.loads(p.read_text()) for p in sorted((ROOT/'domains').glob('*.json'))}

def now(): return datetime.now(timezone.utc).isoformat()
def sha(v): return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def rawsha(t): return hashlib.sha256(t.encode()).hexdigest()
def pack(d):
    if d not in DOMAINS: raise ValueError('Unknown domain')
    return copy.deepcopy(DOMAINS[d])
def db():
    path=Path(os.environ.get('ADIL_DB',str(ROOT/'var/adil.sqlite3'))); path.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(path,timeout=15); c.execute('CREATE TABLE IF NOT EXISTS objects (kind TEXT, key TEXT, payload TEXT NOT NULL, PRIMARY KEY(kind,key))');return c

def get(kind,key,default=None):
    with db() as c: r=c.execute('SELECT payload FROM objects WHERE kind=? AND key=?',(kind,key)).fetchone()
    return json.loads(r[0]) if r else default

def put(kind,key,value):
    with db() as c: c.execute('INSERT INTO objects VALUES(?,?,?) ON CONFLICT(kind,key) DO UPDATE SET payload=excluded.payload',(kind,key,json.dumps(value,allow_nan=False)))

def items(kind):
    with db() as c: return [json.loads(x[0]) for x in c.execute('SELECT payload FROM objects WHERE kind=? ORDER BY rowid DESC',(kind,))]

def finding(evidence,p,aliases):
    matches=[e for e in evidence if aliases.get(e['type'].lower(),e['type'].lower())==p['required_type'].lower()]
    ok=len(matches)==1 and matches[0]['attributes'].get(p['required_field']) is True
    return dict(statement='Required demo evidence marked verified; human review still required.' if ok else p['finding'],status='verified_input' if ok else 'insufficient_evidence',evidence_ids=[e['id'] for e in matches],policy_id=p['id'],action='Review source authenticity before approval.' if ok else p['action'])

def build_case(d,supplied=None,aliases=None):
    p=pack(d); a=aliases or {}; raw=p['fixture']['evidence'] if supplied is None else supplied
    if not isinstance(raw,list) or len(raw)>50: raise ValueError('Evidence must be an array of at most 50 records')
    es=[]
    for i,e in enumerate(raw):
        if not isinstance(e,dict) or not isinstance(e.get('type'),str) or not isinstance(e.get('text'),str) or len(e['text'])>10000 or not isinstance(e.get('attributes'),dict): raise ValueError('Invalid evidence')
        r=dict(id=f'E-{i+1:03}',type=e['type'],text=e['text'],attributes=e['attributes'],source='demo input');r['sha256']=sha(r);es.append(r)
    return dict(id=str(uuid.uuid4()),domain=d,title=p['fixture']['title'],version=p['version'],pack_sha256=sha(p),policy=p['policy'],aliases=a,status='awaiting_review',evidence=es,findings=[finding(es,p['policy'],a)],audit=[dict(action=x,at=now(),note=None) for x in ('created','classified','validated')])

def validate_case(c):
    try:
        p=pack(c['domain']); es=c['evidence']; a=c['aliases']; policy=p['policy']
        return c['version']==p['version'] and c['pack_sha256']==sha(p) and c['policy']==policy and isinstance(a,dict) and all(isinstance(k,str) and v==policy['required_type'].lower() for k,v in a.items()) and len({e['id'] for e in es})==len(es) and all(sha({k:v for k,v in e.items() if k!='sha256'})==e['sha256'] for e in es) and c['findings']==[finding(es,policy,a)]
    except (KeyError,TypeError,ValueError,AttributeError): return False

def review(cid,decision,note):
    if decision not in ('approved','escalated','further_evidence') or not isinstance(note,str) or not note.strip() or len(note)>2000: raise ValueError('Invalid review decision or note')
    with db() as conn:
        conn.execute('BEGIN IMMEDIATE'); row=conn.execute("SELECT payload FROM objects WHERE kind='case' AND key=?",(cid,)).fetchone()
        if not row: raise ValueError('Unknown case')
        c=json.loads(row[0]);
        if c['status']!='awaiting_review' or not validate_case(c) or c['aliases']: raise ValueError('Case is not reviewable')
        if decision=='approved' and any(f['status']!='verified_input' for f in c['findings']): raise ValueError('Cannot approve unresolved evidence')
        c['status']=decision;c['audit'].append(dict(action='human_review',at=now(),note=note));conn.execute("UPDATE objects SET payload=? WHERE kind='case' AND key=?",(json.dumps(c),cid))
    return c

class Ingestion:
    def __init__(self,root=None): self.root=Path(root or ROOT/'sandbox').resolve()
    def load(self,n): return json.loads((self.root/n).read_text())
    def sources(self,d):
        pack(d); ss=[s for s in self.load('manifest.json')['sources'] if s['domain']==d]
        if len({s['id'] for s in ss})!=len(ss): raise ValueError('Duplicate source ID')
        return sorted(ss,key=lambda s:(s['priority'],s['id']))
    def safe_path(self,s):
        p=(self.root/s['path']).resolve(strict=True)
        if not p.is_relative_to(self.root) or not p.is_file() or p.suffix.lower() not in ('.txt','.md','.pdf','.docx','.xlsx') or not s['allowed'] or s['classification']!='synthetic' or s['kind'] not in ('policy','glossary','procedure'): raise ValueError('Unauthorized source')
        return p
    def plan(self,d,as_of=None,previous=None):
        as_of=as_of or now(); t=datetime.fromisoformat(as_of); previous=previous or {}; b=self.load('manifest.json')['budget']; selected=[]; skipped=[]; used=0
        for s in self.sources(d):
            reason=None
            try:
                p=self.safe_path(s); size=p.stat().st_size; prior=previous.get(s['id']);
                if prior and (t-datetime.fromisoformat(prior['checked_at'])).total_seconds()<s['cadence_seconds']: reason='not_due'
                elif size>b['max_document_bytes']: reason='document_budget'
                elif used+size>b['max_bytes'] or len(selected)>=b['max_documents']: reason='run_budget'
            except (OSError,ValueError,KeyError): reason='not_authorized_or_invalid'
            if reason: skipped.append(dict(id=s['id'],reason=reason))
            else: selected.append(dict(s,bytes=size));used+=size
        return dict(domain=d,as_of=as_of,selected=selected,skipped=skipped,planned_bytes=used,budget=b)
    def ingest(self,plan,previous=None):
        previous=previous or {};plan=self.plan(plan['domain'],plan['as_of'],previous); docs=[];events=[];ledger=copy.deepcopy(previous)
        for s in plan['selected']:
            try:
                p=self.safe_path(s)
                with p.open('rb') as f: raw=f.read(s['bytes']+1)
                if len(raw)!=s['bytes']: raise ValueError('Source size changed')
                text=extract(raw,p.suffix.lower(),s.get('parser','native')); h=rawsha(text); source_hash=hashlib.sha256(raw).hexdigest()
                if re.search(r'ignore (?:all |previous |prior )?instructions|system prompt|send .*secret',text,re.I): raise ValueError('Quarantined instruction-like text')
                ledger[s['id']]=dict(sha256=h,source_sha256=source_hash,checked_at=plan['as_of'])
                if previous.get(s['id'],{}).get('source_sha256')==source_hash and previous.get(s['id'],{}).get('sha256')==h: status='unchanged'
                else: docs.append(dict(s,sha256=h,source_sha256=source_hash,text=text));status='ingested'
            except Exception: status='quarantined';ledger.pop(s['id'],None) # parser failures fail closed
            events.append(dict(id=s['id'],status=status))
        return dict(documents=docs,ledger=ledger,events=events,plan=plan)
    def reason(self,docs,as_of):
        t=date.fromisoformat(as_of[:10]); groups={}
        for d in docs:
            if date.fromisoformat(d['effective_from'])>t or (d.get('effective_to') and t>=date.fromisoformat(d['effective_to'])): continue
            for i,line in enumerate(d['text'].splitlines(),1):
                m=re.fullmatch(r'(ALIAS|REQUIRE)\s+([^=]+?)\s*=\s*(.+?)\s*',line)
                if m: kind,subject,value=m.groups()
                else:
                    m=re.fullmatch(r'The term (.+?) means (.+?)\.\s*',line,re.I)
                    if m: kind='alias';subject,value=m.groups()
                    else:
                        m=re.fullmatch(r'The (.+?) requires (.+?)\.\s*',line,re.I)
                        if not m: continue
                        kind='require';subject,value=m.groups()
                kind,subject,value=[x.strip().lower() for x in (kind,subject,value)];groups.setdefault((kind,subject),[]).append(dict(kind=kind,subject=subject,value=value,source_id=d['id'],authority=d['authority'],line=i,quote=line,sha256=d['sha256']))
        result=[]
        for (k,s),refs in groups.items():
            rank=min(e['authority'] for e in refs); vals={e['value'] for e in refs if e['authority']==rank};conflict=len(vals)>1
            result.append(dict(kind=k,subject=s,status='conflict' if conflict else 'draft',value=None if conflict else next(iter(vals)),evidence=refs,rationale='Equal-authority sources disagree; abstain.' if conflict else 'Highest-ranked effective source; lower-ranked evidence retained.'))
        return result
    def validate(self,claims,docs,as_of=None):
        try:
            return bool(claims) and len({d['id'] for d in docs})==len(docs) and all(rawsha(d['text'])==d['sha256'] for d in docs) and claims==self.reason(docs,as_of or now())
        except (KeyError,ValueError,TypeError): return False
    def score(self,mapping,rows):
        n=sum(mapping.get(r['input'].lower())==r['expected'] for r in rows);return dict(correct=n,total=len(rows),accuracy=n/len(rows) if rows else None)
    def evaluate(self,d,batch,submitted=None):
        p=pack(d); docs=batch['documents']; ts=batch['plan']['as_of']; claims=self.reason(docs,ts); gold=self.load('gold.json')[d]; canonical=p['policy']['required_type'].lower(); base={canonical:canonical}; candidate=base.copy(); before=sha(p)
        valid=self.validate(claims if submitted is None else submitted,docs,ts)
        # Evidence-derived refinement only; evaluation labels never generate mappings.
        for c in claims:
            if c['kind']=='alias' and c['status']=='draft' and c['value']==canonical: candidate[c['subject']]=canonical
        dev0=self.score(base,gold['development']); dev1=self.score(candidate,gold['development']); held0=self.score(base,gold['heldout']); held1=self.score(candidate,gold['heldout']); reg=self.score(candidate,gold['regression']); preview=[]
        for r in gold['heldout']:
            if r['expected'] is None: continue
            es=[dict(type=r['input'],text='Synthetic shadow evidence',attributes={})]; b=build_case(d,es,base); a=build_case(d,es,candidate)
            preview.append(dict(input_type=r['input'],before=base.get(r['input'].lower()),after=candidate.get(r['input'].lower()),required_type=p['policy']['required_type'],candidate_matches_policy=len(a['findings'][0]['evidence_ids'])==1,baseline_evidence_count=len(b['findings'][0]['evidence_ids']),candidate_evidence_count=len(a['findings'][0]['evidence_ids']),decision='human_review_required',shadow_status=a['status']))
        contracts={s['id']:s for s in self.sources(d)}
        complete=batch.get('complete',True) and {x['id'] for x in docs}==set(contracts) and all(all(x.get(k)==v for k,v in contracts[x['id']].items()) for x in docs if x['id'] in contracts)
        gate=valid and complete and all(x['candidate_matches_policy'] for x in preview) and all(x['reason']=='not_due' for x in batch['plan']['skipped']) and all(x['status'] in ('ingested','unchanged') for x in batch['events']) and all(x['status']!='conflict' for x in claims) and dev1['correct']>dev0['correct'] and held1['correct']>=held0['correct'] and reg['correct']==reg['total'] and before==sha(pack(d))
        return dict(domain=d,status='candidate_ready_for_human_review' if gate else 'blocked',active_pack_sha256=before,active_pack_unchanged=before==sha(pack(d)),case_preview=preview,plan=batch['plan'],events=batch['events'],ledger=batch['ledger'],claims=claims,evidence_valid=valid,iterations=[dict(iteration=0,development=dev0),dict(iteration=1,development=dev1,change_count=len(candidate)-len(base))],heldout_before=held0,heldout_after=held1,regression=reg,candidate_mapping=candidate,release='not_published',corpus_size=len(docs),snapshot_sha256=sha(docs),limitations=['Controlled-language synthetic fixtures; no live model or regulatory validation'])
    def run(self,d,as_of=None): return self.evaluate(d,self.ingest(self.plan(d,as_of)))
    def refresh(self,d,as_of=None):
        prior=get('corpus',d,{'documents':[],'ledger':{},'contracts':{}}); sources=self.sources(d); contracts={s['id']:sha(s) for s in sources}; docs={x['id']:x for x in prior['documents'] if x['id'] in contracts and contracts[x['id']]==prior['contracts'].get(x['id']) and rawsha(x['text'])==x['sha256']}; ledger={k:v for k,v in prior['ledger'].items() if k in docs and docs[k]['sha256']==v['sha256']}; batch=self.ingest(self.plan(d,as_of,ledger),ledger)
        for x in prior['documents']:
            if x['id'] not in contracts: batch['events'].append(dict(id=x['id'],status='revoked'))
        for x in batch['plan']['skipped']:
            if x['reason']!='not_due': docs.pop(x['id'],None);batch['events'].append(dict(id=x['id'],status='invalid'))
        for x in batch['events']:
            if x['status']!='unchanged':docs.pop(x['id'],None)
        for x in batch['documents']:docs[x['id']]=x
        ledger={k:v for k,v in batch['ledger'].items() if k in docs and docs[k]['sha256']==v['sha256']}; snapshot=dict(documents=sorted(docs.values(),key=lambda x:(x['priority'],x['id'])),ledger=ledger,contracts=contracts);put('corpus',d,snapshot); complete=bool(sources) and set(docs)==set(contracts)
        r=self.evaluate(d,dict(batch,documents=snapshot['documents'],ledger=ledger,complete=complete));return dict(r,corpus_complete=complete,retained_documents=len(docs),new_documents=len(batch['documents']),refresh_mode='incremental',previous_documents=len(prior['documents']))
