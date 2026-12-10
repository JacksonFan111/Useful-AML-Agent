"""Original figures inspired by the visual grammar of Anthropic's three 2026 engineering articles.
All empirical ADIL values come from the included evaluation log or actual fixture replay.
"""
from pathlib import Path
import json, math, html, re, sys
import xml.etree.ElementTree as ET
import cairosvg
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT))
from adil import verification as v, native
M=json.loads((ROOT/'docs/v22-real-experiment.json').read_text())
INK='#142B3B'; MUT='#536C7B'; TEAL='#007F73'; LITE='#E7F4F0'; PUR='#6654B8'; PL='#F1EEFA'; AMB='#A65E13'; AL='#FFF0D9'; RED='#B43D48'; RL='#FCEBED'; LINE='#CAD8DD'; WHITE='#FFFFFF'; NAVY='#102B35'; GRAY='#F3F7F8'
class Figure:
 def __init__(self,name,heading,sub,W=1200,H=610):
  self.name=name;self.W=W;self.H=H;self.s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',f'<rect width="{W}" height="{H}" fill="white"/>'];self.text(38,40,heading,29,INK,True);self.text(38,68,sub,17,MUT);self.line(38,88,W-38,88,LINE,1)
 def text(self,x,y,t,size=19,c=INK,bold=False,anchor='start'):
  self.s.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, Arial, sans-serif" font-size="{size}" font-weight="{"700" if bold else "400"}" fill="{c}" text-anchor="{anchor}">{html.escape(str(t))}</text>')
 def lines(self,x,y,ls,size=17,c=MUT,step=25,anchor='start'):
  for i,t in enumerate(ls):self.text(x,y+i*step,t,size,c,False,anchor)
 def rect(self,x,y,w,h,fill=WHITE,stroke=LINE,rx=12,sw=1.5):self.s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
 def line(self,x,y,X,Y,c=LINE,sw=2,dash=False):self.s.append(f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{c}" stroke-width="{sw}"'+(' stroke-dasharray="6 5"' if dash else '')+'/>')
 def arrow(self,x,y,X,Y,c=MUT,sw=2,dash=False):
  self.line(x,y,X,Y,c,sw,dash);a=math.atan2(Y-y,X-x);p=[(X,Y),(X-12*math.cos(a-.46),Y-12*math.sin(a-.46)),(X-12*math.cos(a+.46),Y-12*math.sin(a+.46))];self.s.append('<polygon points="'+' '.join(f'{a:.1f},{b:.1f}' for a,b in p)+f'" fill="{c}"/>')
 def path(self,d,c=LINE,sw=2,dash=False):self.s.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{sw}"'+(' stroke-dasharray="6 5"' if dash else '')+'/>')
 def circle(self,x,y,r,c,stroke='none'):self.s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{stroke}"/>')
 def box(self,x,y,w,h,title,body=(),color=TEAL,fill=LITE):
  self.rect(x,y,w,h,fill,color);self.text(x+14,y+30,title,19,color,True);self.lines(x+14,y+56,body,15,INK,23)
 def end(self,footer='ADIL v2.2  |  Original system figure'):
  self.line(38,self.H-37,self.W-38,self.H-37,LINE,1);self.text(38,self.H-15,footer,13,MUT);self.s.append('</svg>');s='\n'.join(self.s);(OUT/(self.name+'.svg')).write_text(s);cairosvg.svg2png(bytestring=s.encode(),write_to=str(OUT/(self.name+'.png')),scale=1.6)

f=Figure('architecture','Useful Agent / ADIL — three coupled planes','Model-driven proposals; deterministic execution; versioned learning. Solid arrows: implemented local path.')
f.rect(38,112,1124,135,GRAY,LINE);f.text(55,137,'01  EVIDENCE & COGNITION',15,MUT,True)
for x,t,b,c,fl in [(56,'Sources',('PDF / XLSX','Human feedback'),TEAL,LITE),(338,'Learning records',('Cited draft claims','Run observations'),TEAL,LITE),(620,'Model adapter',('Optional live Claude','Structured proposal'),PUR,PL),(902,'Application contract',('Typed measures','Declared inputs'),TEAL,LITE)]:f.box(x,149,244,85,t,b,c,fl)
# arrows must stay between panels
f.arrow(301,192,334,192);f.arrow(583,192,616,192);f.arrow(865,192,898,192)
f.rect(38,266,1124,137,GRAY,LINE);f.text(55,291,'02  EXECUTION & VERIFICATION',15,MUT,True)
for x,t,b,c,fl in [(56,'Typed facts',('Period / unit','Provenance'),TEAL,LITE),(338,'Native runtime',('SUM / SNAPSHOT','DIFFERENCE'),TEAL,LITE),(620,'Frozen oracle',('Behavior checkpoints','Mismatch groups'),PUR,PL),(902,'Review boundary',('Draft results only','No external writes'),AMB,AL)]:f.box(x,303,244,86,t,b,c,fl)
for x in (301,583,865):f.arrow(x,347,x+33,347)
f.rect(38,422,1124,126,GRAY,LINE);f.text(55,447,'03  DURABLE LEARNING & CHANGE CONTROL',15,MUT,True)
for x,t,b,c,fl in [(56,'Episode',('Source record ID',),TEAL,LITE),(338,'Consolidation',('Immutable note',),TEAL,LITE),(620,'Reviewed changeset',('Expected head + delta',),AMB,AL),(902,'Scoped context',('≤ 4,000 characters',),PUR,PL)]:f.box(x,460,244,75,t,b,c,fl)
for x in (301,583,865):f.arrow(x,499,x+33,499)
f.path('M 1024 460 V 411 H 742 V 249',PUR,2,True);f.arrow(742,259,742,237,PUR,2,True)
f.end('Architecture adapted from Anthropic (2026a–c); optional model path contract-tested, not live-tested.')

f=Figure('verification','Verification is a separate engineering discipline','A fixed oracle judges outputs at semantic checkpoints; a fingerprint contains no business values.')
xs=[240,463,686,909];labels=['Validation','Calculation','Review','Authority'];desc=['Accept / reject','Shape · null · amount','Issues · state','No submission / write'];
f.text(38,146,'Expected',19,TEAL,True);f.text(38,252,'Observed',19,PUR,True)
for i,(x,t,b) in enumerate(zip(xs,labels,desc)):
 f.box(x,111,205,80,t,(b,),TEAL,LITE);f.box(x,217,205,80,t,(b,),PUR if i!=1 else RED,PL if i!=1 else RL);f.arrow(x+103,192,x+103,214,RED if i==1 else TEAL,2);f.text(x+103,326,'FIRST DIFF' if i==1 else ('not reached' if i>1 else 'match'),15,RED if i==1 else MUT,True,'middle')
f.rect(38,370,524,172,GRAY,LINE);f.text(58,405,'Structural error record',20,INK,True);f.lines(58,440,['checkpoint = calculation','code = numeric_difference','fingerprint = hash(stage, code)[:16]'],18,MUT,31);f.rect(588,370,574,172,LITE,TEAL);f.text(610,405,'Group failures; fix one cause',20,TEAL,True)
for i in range(18):f.circle(625+(i%9)*22,438+(i//9)*22,6,RED)
f.arrow(835,452,885,452,TEAL);f.rect(895,424,245,67,WHITE,TEAL);f.text(1017,452,'1 error family',20,TEAL,True,'middle');f.text(1017,474,'illustrative grouping',13,MUT,False,'middle')
f.end('Adapted from the checkpointing and fingerprint approach in Anthropic (2026c).')

f=Figure('memory','Memory is a hierarchy, not a bigger prompt','Capture broadly; promote selectively. Raw evidence and reviewed advice are not equivalent.')
levels=[(38,448,720,92,'01  SOURCE RECORDS','Native learning record · run · feedback · source hash',GRAY,MUT),(94,334,664,92,'02  IMMUTABLE NOTES','One content-addressed note per accepted source claim or feedback',LITE,TEAL),(150,220,608,92,'03  DERIVED ACTIVE INDEX','Reviewed membership; reconstructed from changesets',PL,PUR),(206,106,552,92,'04  BOUNDED TASK CONTEXT','Keyword selection · deduplication · 4,000-character cap',LITE,TEAL)]
for x,y,w,h,t,b,fl,c in levels:f.rect(x,y,w,h,fl,c);f.text(x+17,y+33,t,19,c,True);f.text(x+17,y+61,b,14,INK)
for y in (448,334,220):f.arrow(405,y-1,405,y-20,TEAL,2)
f.box(794,111,368,116,'Promotion is explicit',('Reviewer token + rationale','Frozen runtime gate','No automatic publication'),AMB,AL)
f.box(794,253,368,116,'Source checks on reuse',('Reference exists','Source record digest matches','Changed sources fail closed'),TEAL,LITE)
f.box(794,395,368,145,'Authority is labelled',('Knowledge: advisory, not policy','Experience: feedback, not fact','Unreviewed notes stay excluded','Live injection is opt-in'),PUR,PL)
f.arrow(758,266,790,302,TEAL);f.arrow(758,152,790,165,AMB)
f.end('Original hierarchy, informed by transcript / notes / representations / injected context in Anthropic (2026b).')

f=Figure('changesets','Agent-scale changes need cheap, reversible state','Content-addressed notes + delta history + atomic head update; local SQLite implementation.')
f.box(42,121,250,107,'Worker A',('Reads head H0','Draft note A'),TEAL,LITE);f.box(42,345,250,107,'Worker B',('Reads head H0','Draft note B'),PUR,PL)
f.box(350,229,250,100,'Head H0',('Root revision','No active notes'),MUT,GRAY)
f.arrow(292,175,350,257,TEAL);f.arrow(292,398,350,303,PUR)
f.box(668,118,250,109,'Commit H1',('parent: H0','+ note A'),TEAL,LITE);f.arrow(600,250,668,177,TEAL);f.text(633,137,'CAS wins',15,TEAL,True,'middle')
f.box(668,345,250,106,'HTTP 409',('Expected H0 ≠ H1','Refresh, review again'),RED,RL);f.arrow(600,303,668,392,RED);f.text(630,355,'stale',15,RED,True,'middle')
f.box(966,118,194,109,'Commit H2',('parent: H1','− note A'),AMB,AL);f.arrow(918,172,963,172,TEAL);f.text(1063,259,'withdrawal',15,AMB,True,'middle')
f.rect(350,475,810,62,GRAY,LINE);f.text(369,501,'Replay H0 → H1 → H2',19,INK,True);f.text(369,523,'Active index = ∅; both immutable changesets remain inspectable.',16,MUT)
f.end('Local CAS serialises writers. No distributed Scion implementation or Git replacement claimed.')

f=Figure('loops','Three verification loops, different jobs','The local implementation includes frozen fixture loops and a manual learning pass; no live production traffic.')
# nested horizontal bands
f.rect(40,112,1120,430,GRAY,LINE);f.text(62,142,'MEMORY LOOP',20,PUR,True);f.text(62,168,'What should future sessions know?',15,MUT)
f.rect(60,186,1080,328,WHITE,PUR,15,2);f.text(82,216,'OUTER LOOP  /  six frozen extension cases',19,TEAL,True);f.text(82,243,'Do corrections survive a broader, fixed case set?',15,MUT)
f.rect(82,261,1036,169,LITE,TEAL,15,2);f.text(102,290,'INNER LOOP  /  four fast development cases',19,TEAL,True)
for x,t,b in [(102,'Propose',('Typed spec',)),(354,'Execute',('No-write mode',)),(606,'Compare',('Oracle checkpoint',)),(858,'Diagnose',('First fingerprint',))]:f.box(x,310,224,87,t,b,TEAL,WHITE)
for x in (326,578,830):f.arrow(x,354,x+25,354,TEAL)
f.path('M 970 398 V 415 H 214 V 399',TEAL,2);f.arrow(214,415,214,400,TEAL)
f.box(102,445,489,56,'Human review gate',(),AMB,AL);f.box(606,445,492,56,'Publish / withdraw advisory notes',(),PUR,PL)
f.arrow(591,473,604,473,AMB);f.end('Anthropic (2026c) uses local + production + memory loops; ADIL outer loop is a local fixture analogue only.')

f=Figure('experiment','Historical reporting case — independent arithmetic','Real files, bounded slice, no worksheet formula execution. Exact financial values remain private.')
f.box(40,117,288,124,'18-page PDF',('Operating guidance','Evidence locators + hash'),TEAL,LITE);f.box(40,288,288,124,'19-sheet workbook',('4 numeric input cells','Cached data, not formulas'),TEAL,LITE)
f.box(402,117,340,124,'10 replayed claims',('18 / 18 citations match','10 immutable draft notes'),PUR,PL);f.box(402,288,340,124,'Native calculation',('Two fund groups × 3 outputs','Decimal · typed facts'),TEAL,LITE)
f.arrow(328,178,398,178);f.arrow(328,349,398,349)
f.box(816,117,344,124,'0 private notes published',('Semantic review outstanding','Re-consolidation: 0 new notes'),AMB,AL);f.box(816,288,344,124,'6 / 6 arithmetic matches',('6 review issues remain','Submission disabled'),AMB,AL)
f.arrow(742,178,812,178,PUR);f.arrow(742,349,812,349,TEAL)
f.rect(40,460,1120,82,NAVY,NAVY);f.text(61,493,'2.217 s',29,'#BCE7DA',True);f.text(223,493,'local ingest + compute',17,WHITE);f.text(61,520,'No live model call  |  No private materials in the release  |  Original file bytes unchanged',15,'#C4D9DF')
f.end('Measured in this iteration; independent arithmetic is author-prepared, not independent expert labelling.')

f=Figure('faultmatrix','Fault injection makes the gate falsifiable','Ten frozen cases; four deliberately corrupted executor variants. Green = pass, red = detected mismatch.')
cs=v.cases();modes=['clean','numeric','missing','review','authority'];data={}
for mode in modes:
 def run(req):
  r=native.execute(req,persist=False)
  if mode=='numeric':r['rows'][0]['amount_nzd']='999'
  if mode=='missing':r['rows'][0]['amount_nzd']=None
  if mode=='review':r['issues'].append({'code':'injected'})
  if mode=='authority':r['submission_allowed']=True
  return r
 data[mode]=v.suite(executor=run)
for i,c in enumerate(cs):
 x=318+i*66;f.text(x,140,str(i+1).zfill(2),16,MUT,True,'middle');f.text(x,162,'I' if c['split']=='inner' else 'O',13,PUR,False,'middle')
for j,k in enumerate(modes):
 y=198+j*64;f.text(42,y+5,k.capitalize(),21,INK,True);r=data[k]
 for i,case in enumerate(r['cases']):f.circle(318+i*66,y,17,TEAL if case['passed'] else RED);f.text(318+i*66,y+5,'✓' if case['passed'] else '×',18,WHITE,True,'middle')
 f.text(1002,y+6,f"{r['passed']}/10",23,TEAL if r['gate']=='pass' else RED,True);f.text(1150,y+4,r['gate'].upper(),13,TEAL if r['gate']=='pass' else RED,True,'end')
f.line(38,505,1160,505,LINE);f.text(42,531,'I = inner (4) · O = outer (6) · four expected rejections remain valid under output mutations.',15,MUT)
f.end('All four corrupted variants blocked. Synthetic behavioral checks, not model quality or regulatory accuracy.')

f=Figure('complexity','The intelligence explosion creates a verification bottleneck','Illustrative combinatorics — not measured enterprise complexity or a forecast.')
# left chart log pair interactions
x0,y0=78,500;top=125;h=355;f.line(x0,y0,662,y0,MUT,1.5);f.line(x0,y0,x0,top,MUT,1.5)
for pow in range(0,7,2):
 y=y0-pow/6*h;f.line(x0,y,662,y,LINE,1);f.text(x0-12,y+5,f'10^{pow}',13,MUT,False,'end')
for i,n in enumerate([10,100,1000]):
 val=n*(n-1)//2;x=147+i*185;y=y0-math.log10(val)/6*h;f.rect(x,y,105,y0-y,TEAL,TEAL,5);f.text(x+52,y-10,f'{val:,}',19,TEAL,True,'middle');f.text(x+52,524,str(n),17,INK,True,'middle')
f.text(372,552,'Number of components or capabilities (n)',15,MUT,False,'middle');f.text(92,111,'Possible pairwise interactions: n(n−1)/2',17,INK,True)
f.box(724,119,438,115,'Generation gets cheaper',('More proposals, variants and agents','More opportunities to introduce errors'),PUR,PL)
f.box(724,260,438,115,'Verification must scale',('Frozen checks, semantic contracts','Group recurring failure patterns'),TEAL,LITE)
f.box(724,400,438,132,'Memory must be selective',('Preserve reusable evidence, not all context','Publish deltas; retrieve what matters','Do not equate stored notes with truth'),AMB,AL)
f.end('Mathematical illustration only. The independence of actual enterprise interactions is not assumed.')

f=Figure('research','Three source observations — why this release exists','Anthropic-reported figures, not ADIL measurements. Different tasks, denominators and conditions.')
# 3 panels
for x,w,head,sub in [(38,354,'Verification gap','Messages API / April 2026'),(423,354,'Memory effect','CL-Bench database task'),(808,354,'Change velocity','Monorepo merges per day')]:
 f.rect(x,114,w,414,GRAY,LINE);f.text(x+17,148,head,21,INK,True);f.text(x+17,174,sub,14,MUT)
# pair bars scaled each panel
for x,vals,maxv,labels,fmt,cols in [(38,[98,25],100,['Test pass','Production inputs'],lambda x:f'~{x}%', [TEAL,AMB]),(423,[.655,.838],1,['Stateless','Memory'],lambda x:f'{x:.3f}',[MUT,TEAL]),(808,[2500,30000],30000,['May 2026','Sep 2026'],lambda x:f'{x:,}'+('+' if x==30000 else ''),[MUT,TEAL])]:
 for i,val in enumerate(vals):
  xx=x+55+i*146;hh=val/maxv*225;yy=440-hh;f.rect(xx,yy,94,hh,cols[i],cols[i],4);f.text(xx+47,yy-10,fmt(val),21,cols[i],True,'middle');f.text(xx+47,463,labels[i],13,MUT,False,'middle')
f.text(55,504,'Tests missed real traffic patterns.',13,MUT);f.text(440,504,'Opus 5.5; mean reward.',13,MUT);f.text(825,504,'Reported approximate values.',13,MUT)
f.end('Sources: Anthropic (2026c), figures 4–6; Anthropic (2026b), CL-Bench chart; Anthropic (2026a), merge-volume chart.')

f=Figure('boundary','Authority boundary — what the model may and may not do','The model proposes; typed code executes; an authorised reviewer can publish advisory memory only.')
for x,title,c,fl,rows in [(38,'MODEL / UNTRUSTED',PUR,PL,['Read permitted context','Suggest structured claims','Propose typed application','Return rationale and gaps']),(423,'RUNTIME / DETERMINISTIC',TEAL,LITE,['Validate typed data','Compute permitted operators','Verify evidence references','Run frozen behavioral checks']),(808,'HUMAN / LOCAL REVIEW',AMB,AL,['Review source and judgment','Record rationale','Publish or withdraw advice','Retain accountability'])]:
 f.rect(x,116,354,344,fl,c,15,2);f.text(x+18,150,title,17,c,True)
 for i,r in enumerate(rows):f.circle(x+24,193+i*58,5,c);f.text(x+42,199+i*58,r,17,INK)
f.arrow(392,278,419,278);f.arrow(777,278,804,278);f.rect(38,485,1124,59,RL,RED);f.text(56,519,'Never: arbitrary execution, production writes, automatic regulatory submission or policy approval.',19,RED,True)
f.end('Implemented local restrictions; not enterprise identity, isolation or security certification.')

f=Figure('roadmap','From an engineered system to a useful product','Acceptance is empirical: add complexity only when it improves independently evaluated task outcomes.')
for x,n,title,body,col,fl in [(38,'01','Local prototype',('Native reporting','Frozen oracle','Memory changesets'),TEAL,LITE),(326,'02','Real model eval',('Same provider + tools','Direct vs RAG vs ADIL','Compare cost + success'),PUR,PL),(614,'03','Design partners',('Independent labels','Correction time','Review workflow'),AMB,AL),(902,'04','Scale selectively',('Measure bottlenecks','Postgres / identity','Only then Rust / workers'),MUT,GRAY)]:
 f.rect(x,142,258,304,fl,col,14,2);f.text(x+20,184,n,38,col,True);f.text(x+20,228,title,20,INK,True);f.lines(x+20,278,body,16,INK,35)
for x in (296,584,872):f.arrow(x,292,x+26,292)
f.rect(38,475,1124,64,NAVY,NAVY);f.text(58,514,'Success metric: more independently correct, reviewable business tasks per dollar and per hour.',20,WHITE,True)
f.end('Roadmap, not completed capability. The first commercial application remains financial reporting.')

# React-compatible source produced from the exact SVG XML. No external libraries required to regenerate SVGs.
def to_jsx(el):
 tag=el.tag.split('}')[-1];attrs=[]
 for k,val in el.attrib.items():
  k=k.split('}')[-1];k=re.sub(r'-([a-z])',lambda m:m[1].upper(),k);attrs.append(f'{k}={{{json.dumps(val,ensure_ascii=False)}}}')
 inner=(f'{{{json.dumps(el.text,ensure_ascii=False)}}}' if el.text and el.text.strip() else '')+''.join(to_jsx(ch) for ch in el)
 return '<'+tag+(' '+' '.join(attrs) if attrs else '')+'>'+inner+'</'+tag+'>'
svg_files=sorted(OUT.glob('*.svg'));parts=['import React from "react";','// Generated from original editable SVGs. Re-run build_figures.py to reproduce.','const figures = {']
for p in svg_files:parts.append(f'  {json.dumps(p.stem)}: () => ({to_jsx(ET.parse(p).getroot())}),')
parts+=['};','export function Diagram({name}) { const Component = figures[name]; return Component ? <Component /> : null; }','export const figureNames = Object.keys(figures);']
(OUT/'diagrams.jsx').write_text('\n'.join(parts)+'\n');print('Built',len(svg_files),'figures')
