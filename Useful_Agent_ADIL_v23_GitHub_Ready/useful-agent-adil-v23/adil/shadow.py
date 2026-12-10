"""Read-only migration slice. No eval(), no spreadsheet writes, no external tools.
Cached outputs are comparison baselines, never substitutes for calculated dependencies.
"""
import base64, re, os, json, hashlib
from decimal import Decimal, localcontext, InvalidOperation, DecimalException
from pathlib import PurePath
from pydantic import Field
from . import frontier

TOKEN=re.compile(r"\s*(?:(?P<ref>(?:(?:'(?:[^']|'')+'|[A-Za-z_][\w.]*)!)?\$?[A-Z]{1,3}\$?[1-9][0-9]{0,6})(?![\w.])|(?P<num>(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?)|(?P<sum>SUM\b)|(?P<op>[+\-*/():,]))",re.I)
ADDR=re.compile(r'([A-Z]{1,3})([1-9][0-9]{0,6})\Z')
EPS=Decimal('0.00000001')
class Unsupported(ValueError):pass

def address(a):
    m=ADDR.fullmatch(a.upper().replace('$',''))
    if not m:raise Unsupported('Invalid cell address')
    c=0
    for ch in m[1]:c=c*26+ord(ch)-64
    r=int(m[2])
    if c>16384 or r>1048576:raise Unsupported('Out of grid')
    return c,r

def colname(c):
    x=''
    while c:c,k=divmod(c-1,26);x=chr(65+k)+x
    return x

def refkey(token,sheet):
    if '!' in token:
        sheet,token=token.rsplit('!',1)
        if sheet.startswith("'"):sheet=sheet[1:-1].replace("''", "'")
    c,r=address(token);return sheet+'!'+colname(c)+str(r)

def number(s):
    if len(str(s))>80:raise Unsupported('Numeric budget exceeded')
    try:d=Decimal(s)
    except InvalidOperation:raise Unsupported('Non-numeric dependency')
    if not d.is_finite() or (d and abs(d.adjusted())>100):raise Unsupported('Non-finite or out of budget numeric')
    return d

def translate_shared(p,key):
    master=p.get('shared_master')
    if not master:raise Unsupported('Missing shared formula master')
    origin,formula,region=master;target=key.rsplit('!',1)[1]
    c0,r0=address(origin);ct,rt=address(target)
    bounds=region.split(':')
    if len(bounds) not in (1,2):raise Unsupported('Invalid shared formula range')
    c1,r1=address(bounds[0]);c2,r2=address(bounds[-1])
    if not (c1<=ct<=c2 and r1<=rt<=r2):raise Unsupported('Outside shared formula range')
    out=[];pos=0;formula=formula.strip().removeprefix('=')
    while pos<len(formula):
        m=TOKEN.match(formula,pos)
        if not m:raise Unsupported('Shared formula syntax outside supported subset')
        t=m[m.lastgroup];pos=m.end()
        if m.lastgroup=='ref':
            prefix,addr=t.rsplit('!',1) if '!' in t else ('',t)
            am=re.fullmatch(r'(\$?)([A-Za-z]{1,3})(\$?)([1-9][0-9]{0,6})',addr)
            if not am:raise Unsupported('Invalid shared reference')
            c,r=address(addr);c+=0 if am[1] else ct-c0;r+=0 if am[3] else rt-r0
            if not 1<=c<=16384 or not 1<=r<=1048576:raise Unsupported('Translated reference outside grid')
            t=(prefix+'!' if prefix else '')+am[1]+colname(c)+am[3]+str(r)
        out.append(t)
    return ''.join(out)

class Engine:
    def __init__(self,parts,sheets):
        self.cells={p['locator']:p for p in parts};self.sheets=set(sheets);self.memo={};self.stack=set();self.steps=0
    def tick(self):
        self.steps+=1
        if self.steps>300000:raise Unsupported('Execution budget exceeded')
    def calc(self,key,blank=False):
        self.tick()
        if key in self.memo:return self.memo[key]
        if key in self.stack or len(self.stack)>=60:raise Unsupported('Cycle or dependency depth exceeded')
        if key.rsplit('!',1)[0] not in self.sheets:raise Unsupported('Unknown sheet')
        p=self.cells.get(key)
        if p is None:
            return Decimal(0) # Excel references to empty cells are zero; all stored formulas indexed
        if p.get('formula_present'):
            formula=p.get('formula')
            if p.get('formula_type')=='shared':formula=translate_shared(p,key)
            elif p.get('formula_type')!='normal' or not formula:raise Unsupported('Unsupported formula type')
            self.stack.add(key)
            try:v=Parser(formula,key.rsplit('!',1)[0],self).run()
            finally:self.stack.remove(key)
        else:
            if p.get('cell_type')!='n':
                if blank and p.get('cell_type') in ('s','inlineStr','str','b'):return Decimal(0)
                raise Unsupported('Non-numeric dependency')
            v=number(p['text'])
        if not v.is_finite():raise Unsupported('Non-finite calculation')
        self.memo[key]=v;return v

class Parser:
    def __init__(self,formula,sheet,engine):
        if len(formula)>4000:raise Unsupported('Formula length exceeded')
        self.tokens=[];self.i=0;self.sheet=sheet;self.e=engine
        f=formula.strip().removeprefix('=');pos=0
        while pos<len(f):
            m=TOKEN.match(f,pos)
            if not m:raise Unsupported('Formula syntax outside supported subset')
            self.tokens.append((m.lastgroup,m[m.lastgroup]));pos=m.end()
            if len(self.tokens)>500:raise Unsupported('Token budget exceeded')
    def peek(self,x):return self.i<len(self.tokens) and self.tokens[self.i][1].upper()==x
    def pop(self,x=None):
        if self.i>=len(self.tokens) or (x and not self.peek(x)):raise Unsupported('Unexpected formula token')
        t=self.tokens[self.i];self.i+=1;return t
    def run(self):
        with localcontext() as c:
            c.prec=40;v=self.expr()
        if self.i!=len(self.tokens):raise Unsupported('Unconsumed formula tokens')
        return v
    def expr(self):
        v=self.term()
        while self.peek('+') or self.peek('-'):
            op=self.pop()[1];w=self.term();v=v+w if op=='+' else v-w
        return v
    def term(self):
        v=self.atom()
        while self.peek('*') or self.peek('/'):
            op=self.pop()[1];w=self.atom();v=v*w if op=='*' else v/w
        return v
    def atom(self):
        if self.peek('+') or self.peek('-'):
            op=self.pop()[1];v=self.atom();return v if op=='+' else -v
        if self.peek('('):self.pop();v=self.expr();self.pop(')');return v
        if self.peek('SUM'):
            self.pop();self.pop('(');v=self.sumarg()
            while self.peek(','):self.pop();v+=self.sumarg()
            self.pop(')');return v
        k,t=self.pop()
        if k=='num':return number(t)
        if k=='ref':return self.e.calc(refkey(t,self.sheet))
        raise Unsupported('Unexpected formula atom')
    def sumarg(self):
        if self.i+1<len(self.tokens) and self.tokens[self.i][0]=='ref' and self.tokens[self.i+1][1]==':':
            a=refkey(self.pop()[1],self.sheet);self.pop(':');k,t=self.pop()
            if k!='ref':raise Unsupported('Invalid range')
            sh,aa=a.rsplit('!',1);b=refkey(t,sh);sh2,bb=b.rsplit('!',1)
            if sh!=sh2:raise Unsupported('Cross-sheet range')
            c1,r1=address(aa);c2,r2=address(bb)
            if c2<c1 or r2<r1 or (c2-c1+1)*(r2-r1+1)>5000:raise Unsupported('Range budget exceeded')
            return sum((self.e.calc(sh+'!'+colname(c)+str(r),blank=True) for r in range(r1,r2+1) for c in range(c1,c2+1)),Decimal(0))
        if self.i<len(self.tokens) and self.tokens[self.i][0]=='ref' and (self.i+1==len(self.tokens) or self.tokens[self.i+1][1] in (',',')')):
            return self.e.calc(refkey(self.pop()[1],self.sheet),blank=True)
        return self.expr()

class Request(frontier.Strict):
    scope:frontier.Scope
    documents:list[frontier.Document]=Field(min_length=2,max_length=2)
    sheet:str=Field(min_length=1,max_length=31)
    column:str=Field(pattern=r'^[A-Z]{1,3}$')
    mode:str=Field(default='inspect',pattern=r'^(inspect|replay|live)$')
    proposals:list[frontier.Claim]=Field(default_factory=list,max_length=80)
    allow_external_model:bool=False


def compare(raw,sheet,column):
    parts,meta=frontier.sparse_xlsx(raw,include_uncached=True)
    if sheet not in meta['worksheets']:raise ValueError('Unknown target sheet')
    address(column+'1');engine=Engine(parts,meta['worksheets']);rows=[]
    targets=[p for p in parts if p['formula_present'] and p['locator'].rsplit('!',1)[0]==sheet and address(p['locator'].rsplit('!',1)[1])[0]==address(column+'1')[0]]
    if not targets:raise ValueError('No target formula cells')
    if len(targets)>1000:raise ValueError('Target budget exceeded')
    for p in targets:
        row={'cell':p['locator'],'status':'unsupported'}
        try:
            if p.get('cell_type')!='n':raise Unsupported('Non-numeric legacy output')
            old=number(p['text']);new=engine.calc(p['locator']);delta=abs(old-new)
            row.update(status='match' if delta<=EPS else 'mismatch',legacy=str(old),shadow=str(new),delta=str(delta),nonzero=abs(new)>EPS)
        except (Unsupported,DecimalException,RecursionError) as exc:row['reason']=str(exc)[:180]
        rows.append(row)
    counts={k:sum(x['status']==k for x in rows) for k in ('match','mismatch','unsupported')}
    return {'target_count':len(rows),**counts,'nonzero_calculated':sum(x.get('nonzero',False) for x in rows),'tolerance':str(EPS),'rows':rows,'dependency_steps':engine.steps,'status':'parity_only_review_required' if counts['match']==len(rows) else 'blocked','production_writes':0,'legacy_cache_is_not_ground_truth':True}


def run(request):
    req=Request.model_validate(request)
    suffixes=sorted(PurePath(d.name).suffix.lower() for d in req.documents)
    if suffixes!=['.pdf','.xlsx']:raise ValueError('Select exactly one PDF and one XLSX')
    if req.scope.domain!='reporting':raise ValueError('This migration slice is scoped to reporting')
    f=frontier.Request(scope=req.scope,documents=req.documents,mode=req.mode,proposals=req.proposals,allow_external_model=req.allow_external_model)
    sources=frontier.ingest(f);batches=frontier.plan(sources)
    if req.mode=='live':
        if not req.allow_external_model or req.proposals:raise ValueError('Explicit external consent required; no replay claims in live mode')
        from .claude_adapter import extract
        claims,model=extract(req.scope,batches)
    elif req.mode=='replay':claims,model=req.proposals,None
    else:
        if req.proposals:raise ValueError('Inspect mode does not accept proposals')
        claims,model=[],None
    accepted,rejected=frontier.verify(claims,sources)
    x=next(d for d in req.documents if d.name.lower().endswith('.xlsx'))
    comparison=compare(base64.b64decode(x.content_b64,validate=True),req.sheet,req.column)
    identity=hashlib.sha256(json.dumps({'version':'1.2','scope':req.scope.model_dump(),'sources':[(s['sha256'],s['kind'],s['name']) for s in sources],'sheet':req.sheet,'column':req.column,'mode':req.mode,'model':model,'proposals':[c.model_dump() for c in claims]},sort_keys=True).encode()).hexdigest()
    return {'run_fingerprint':identity,'mode':req.mode,'model':model,'scope':req.scope.model_dump(),'sources':[{k:v for k,v in s.items() if k!='parts'}|{'indexed_parts':len(s['parts'])} for s in sources],'planned_model_batches':len(batches),'claims':accepted,'rejected':rejected,'comparison':comparison,'review':{'state':'required','owner_role':'Reporting owner','reasons':['Cached legacy outputs are not independent truth','Knowledge semantic review and business approval required','No production connector or promotion path exists']},'production_writes':0}
