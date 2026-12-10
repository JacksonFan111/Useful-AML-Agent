"""Rebuild the v2.2 presentation and technical preprint from original figures and measured logs."""
from pathlib import Path
from xml.sax.saxutils import escape
import json, os, textwrap
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement
from pptx.enum.text import PP_ALIGN
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; FIG=ROOT/'docs/visuals_v22';OUT=Path(os.environ.get('ADIL_DELIVERABLES','/mnt/data'));OUT.mkdir(parents=True,exist_ok=True)
M=json.loads((ROOT/'docs/v22-real-experiment.json').read_text())
INK='142B3B'; MUT='536C7B'; TEAL='007F73'; NAVY='102B35'; PUR='6654B8'; AMB='A65E13'; WHITE='FFFFFF'; LINE='CAD8DD'; GRAY='F3F7F8'; LITE='E7F4F0'; PL='F1EEFA'; AL='FFF0D9'; RED='B43D48'
def rgb(c):return RGBColor.from_string(c)
prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
def shape(s,x,y,w,h,fill,stroke=None,round=False):
 sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if round else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=rgb(fill)
 if stroke:sh.line.color.rgb=rgb(stroke);sh.line.width=Pt(1)
 else:sh.line.fill.background()
 return sh
def text(s,x,y,w,h,t,size=20,col=INK,bold=False):
 tf=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)).text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=Pt(0)
 for i,line in enumerate(t.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Aptos';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=rgb(col);p.space_after=Pt(5)
 return tf
def new(section,dark=False):
 s=prs.slides.add_slide(prs.slide_layouts[6]);shape(s,0,0,13.333,7.5,NAVY if dark else WHITE)
 text(s,.48,.20,12,.28,'USEFUL AGENT  /  ADIL 2.2   •   '+section.upper(),11,'9FD8CB' if dark else TEAL,True)
 shape(s,.48,7.12,12.35,.012,'43616D' if dark else LINE);text(s,.48,7.23,11,.18,'ENGINEERING RELEASE   /   DECEMBER 2026   /   LOCAL RESEARCH PROTOTYPE',9,'A7C0C7' if dark else MUT);text(s,12.2,7.2,.65,.24,f'{len(prs.slides):02d}',11,'9FD8CB' if dark else TEAL,True)
 tr=OxmlElement('p:transition');tr.set('spd','med');tr.append(OxmlElement('p:fade'));s._element.insert_element_before(tr,'p:timing','p:extLst');return s
def hero(s,t,sub):text(s,.55,.77,12.25,1.15,t,36,INK,True);text(s,.57,1.87,12.1,.7,sub,17,MUT)
def pic(s,path,x,y,w,h):
 im=Image.open(path);ratio=im.width/im.height;ww=min(w,h*ratio);hh=ww/ratio;s.shapes.add_picture(str(path),Inches(x+(w-ww)/2),Inches(y+(h-hh)/2),width=Inches(ww),height=Inches(hh))
def figure(section,name):
 s=new(section);pic(s,FIG/(name+'.png'),.38,.56,12.57,6.49);return s
def cards(s,rows,y=2.65,h=3.8):
 w=(12.16-.23*(len(rows)-1))/len(rows)
 for i,(k,t,b,c,fl) in enumerate(rows):
  x=.58+i*(w+.23);shape(s,x,y,w,h,fl,None,True);text(s,x+.24,y+.25,w-.48,.5,k,13,c,True);text(s,x+.24,y+.89,w-.48,.99,t,26,c,True);text(s,x+.24,y+1.97,w-.48,h-2.15,b,17,INK)
def footer_note(s,t):text(s,.6,6.74,12.12,.32,t,11,MUT)
s=new('01 / thesis',True);shape(s,.55,.95,.1,5.55,'8CD9C6');text(s,.9,.99,11.7,.5,'THE INTELLIGENCE & COMPLEXITY EXPLOSION',15,'9FD8CB',True);text(s,.9,1.69,11.5,2.02,'Useful Agent\nIntelligence, made operational.',48,WHITE,True);text(s,.94,4.03,10.75,1.1,'An evidence-governed native enterprise runtime that verifies work, learns from experience and controls changes to knowledge.',23,'C2E3E1');text(s,.94,6.04,11,.45,'ADIL v2.2   •   Working local prototype   •   First use case: financial reporting',15,'9FD8CB')
s=new('02 / premise');hero(s,'Generation is no longer the only bottleneck.','When models can produce more work, systems must become better at checking, remembering and coordinating it.');cards(s,[('01','Verify','Separate correctness from generation; detect invalid outcomes and group failures.',TEAL,LITE),('02','Remember','Consolidate useful experience; promote only reviewed, scoped advisory knowledge.',PUR,PL),('03','Coordinate','Version every approved memory change; prevent stale concurrent publication.',AMB,AL)])
figure('03 / conceptual model','complexity');figure('04 / source evidence','research');figure('05 / system architecture','architecture');figure('06 / responsibilities','boundary');figure('07 / verification','verification');figure('08 / evaluation','faultmatrix');figure('09 / learning','memory');figure('10 / concurrency','changesets');figure('11 / continuous improvement','loops');figure('12 / historical experiment','experiment')
s=new('13 / product');hero(s,'The memory studio is a working interface.','Create a synthetic episode, consolidate notes, execute the oracle, review, publish, retrieve and withdraw.');pic(s,FIG/'memory-studio-top.png',.55,2.4,7.7,4.45);shape(s,8.48,2.55,4.22,3.98,LITE,None,True);text(s,8.73,2.8,3.75,.42,'LOCAL REVIEW',15,TEAL,True);text(s,8.73,3.4,3.75,2.75,'10/10 frozen checks\nDrafts excluded from context\nReviewer token + expected head\nWithdraw without erasing history',18,INK);footer_note(s,'Actual browser screenshot with fictional data. Browser integration used real API responses via an HTTP bridge.')
s=new('14 / measured engineering');hero(s,'306 tests passed across four batches.','The new release adds 35 tests while preserving the 271 earlier checks.');x=.62;yy=2.7
for label,n,col in [('v0.5',100,TEAL),('v0.6–0.7',38,TEAL),('v0.8–0.9',57,TEAL),('v1.1–2.0',76,TEAL),('v2.2 new',35,PUR)]:
 text(s,x,yy,2.4,.42,label,17,MUT,True);shape(s,3.1,yy+.05,7.15*n/100,.30,col);text(s,3.22+7.15*n/100,yy-.01,1.1,.4,str(n),18,col,True);yy+=.67
footer_note(s,'Counts measure software behavior. They do not measure the reliability of live frontier-model reasoning.')
s=new('15 / APIs & reproducibility');hero(s,'Small interfaces, durable state.','Retain the native runtime. Introduce two new modules instead of a new distributed platform.');cards(s,[('VERIFICATION','verification.py','Frozen fixture digest\nFirst semantic difference\nStructural error family',TEAL,LITE),('MEMORY','memory_v22.py','Immutable notes\nChangesets + CAS head\nBounded retrieval + audit',PUR,PL),('PRODUCT','native_api.py','/memory\n/api/verify\n/api/memory/*\nOptional memory in builder',AMB,AL)],2.6,3.9)
s=new('16 / next experiment');hero(s,'Make the architecture earn its complexity.','Preregister task outcomes and compare the same model and data access across four conditions.');cards(s,[('A','Direct model','Authorised source documents only.',MUT,GRAY),('B','Retrieval','Same model with source search.',TEAL,LITE),('C','Tools','Same model with typed tools and no durable memory.',PUR,PL),('D','Full ADIL','Add reviewed memory, oracle and task feedback.',AMB,AL)],2.6,3.8);footer_note(s,'Proposed evaluation: unseen institutions and periods; expert labels; task success, evidence, correction time and cost.')
figure('17 / roadmap','roadmap')
s=new('18 / YC position',True);text(s,.72,1.05,12,1.4,'AI-native software that learns how businesses work.',37,WHITE,True);text(s,.75,2.65,11.7,1.1,'Start with native financial reporting. Prove repeatable, independently verified business outcomes before expanding the platform.',25,'C2E3E1');shape(s,.75,4.38,11.8,1.68,'214651',None,True);text(s,1.0,4.65,11.3,1.05,'The model proposes.  The runtime verifies.\nThe enterprise remembers what has been reviewed.',24,'A9E5D4',True)
s=new('19 / references & limitations');hero(s,'Research, not marketing benchmarks.','The release borrows engineering principles; it does not reproduce Anthropic infrastructure or benchmark results.');text(s,.62,2.58,12.03,2.5,'Anthropic (2026a), Redesigning source control at Anthropic, 13 October.\nAnthropic (2026b), The components of agent memory, 6 November.\nAnthropic (2026c), Migrating our Messages API to Rust, 25 November.\nFull Harvard references and reproduction methods are in the technical preprint.',17,INK);shape(s,.62,5.16,12.0,1.33,AL,None,True);text(s,.84,5.39,11.56,.95,'Limits: no live model call, independent expert benchmark, production IAM, distributed storage, autonomous dreaming or Rust migration. The system is local and read-only with respect to external business systems.',16,INK)
PPT=OUT/'Useful_Agent_ADIL_YC_Pitch_v22.pptx';prs.save(PPT)

# Technical preprint: journal-like typography, figure-led pages, reproducibility and citations.
PDF=OUT/'Useful_Agent_ADIL_Engineered_System_Paper_v22.pdf';cv=canvas.Canvas(str(PDF),pagesize=A4);cv.setTitle('Useful Agent: Verification, Memory and Change Control for Agentic Enterprise Systems');cv.setAuthor('ADIL — Technical research prototype');PW,PH=A4;L=43;R=PW-43;BW=R-L;PAGE=0;Y=0
st=ParagraphStyle('body',fontName='Helvetica',fontSize=10.1,leading=14.4,textColor=colors.HexColor('#'+INK),spaceAfter=8)
small=ParagraphStyle('small',fontName='Helvetica',fontSize=8.6,leading=11.9,textColor=colors.HexColor('#'+MUT))
sec=ParagraphStyle('section',fontName='Helvetica-Bold',fontSize=13.8,leading=17.0,textColor=colors.HexColor('#'+TEAL))
title_st=ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=25,leading=29,textColor=colors.HexColor('#'+INK))
def para(t,style=st,gap=8):
 global Y
 p=Paragraph(t,style);_,h=p.wrap(BW,700)
 if Y-h<57:raise RuntimeError(f'Page {PAGE} overflow: {t[:45]}')
 p.drawOn(cv,L,Y-h);Y-=h+gap

def page(k,title=None):
 global PAGE,Y
 if PAGE:cv.showPage()
 PAGE+=1;cv.setFillColor(colors.HexColor('#'+TEAL));cv.rect(0,PH-7,PW,7,fill=1,stroke=0);cv.setFont('Helvetica-Bold',9);cv.drawString(L,PH-31,'USEFUL AGENT / ADIL 2.2');cv.setFillColor(colors.HexColor('#'+MUT));cv.setFont('Helvetica',8);cv.drawRightString(R,PH-31,'TECHNICAL PREPRINT • DECEMBER 2026');cv.setStrokeColor(colors.HexColor('#'+LINE));cv.line(L,48,R,48);cv.setFont('Helvetica',8);cv.drawString(L,32,'ADIL · local research prototype · not peer reviewed');cv.drawRightString(R,32,f'{PAGE:02d}');Y=PH-51;para(k.upper(),small,4)
 if title:para(title,title_st,11)
def fig(name,caption):
 global Y
 img=FIG/(name+'.png');w,h=Image.open(img).size;ht=BW*h/w
 if Y-ht<90:raise RuntimeError('Figure overflow')
 cv.drawImage(str(img),L,Y-ht,width=BW,height=ht,mask='auto');Y-=ht+4;para(caption,small,10)
def sub(t):para(t,sec,5)
def body(t):para(t)
page('Abstract & contributions','Useful Agent: Verification, Memory and Change Control for Agentic Enterprise Systems')
para('An engineered ADIL runtime for the intelligence and complexity explosion',sec,11)
body('<b>Abstract.</b> As foundation models become more capable, the cost of generating candidate work may fall faster than the cost of determining whether it is valid. Enterprise AI consequently faces a systems problem: preserve evidentiary context, evaluate work, and coordinate changes without conferring unearned authority on model outputs. We describe Useful Agent v2.2, a local extension to ADIL (Agentic Domain Intelligence Layer) comprising a fixed behavioral verifier, a scoped and versioned advisory memory, and a native reporting runtime. A historical PDF and spreadsheet experiment reproduced six selected arithmetic outputs and created ten draft notes from prior citation-checked proposals. A separate synthetic exercise verified reviewed publication, retrieval, withdrawal and stale-head rejection. Four deliberately corrupted executor variants failed the fixed oracle; 306 software tests passed in distinct batches. These are bounded engineering results, not evidence of general agent competence, regulatory accuracy or production readiness.')
sub('Contributions')
body('We make three concrete contributions: (1) a semantic checkpoint verifier whose fixed expected outcomes are external to the execution function; (2) a local memory service that separates immutable notes, active membership and bounded retrieval; and (3) an append-only changeset protocol with atomic expected-head publication and replay auditing. A reproducible experiment connects these components to the existing native financial-reporting application.')
sub('Research question')
body('Can an agent runtime preserve useful experience and expose invalid results while retaining a small, independently inspectable execution boundary? The stronger hypothesis—that durable reviewed memory materially improves live frontier-model task success—remains untested. The release is designed to permit that test, not to assume its outcome.')
page('1 / Motivation','When intelligence scales, coordination becomes scarce')
fig('complexity','Fig. 1. A mathematical illustration of pairwise interaction growth. This is a thought experiment, not observed enterprise growth or a prediction.')
body('The relationship between system size and testing burden is not necessarily linear. For n components, the maximum number of unordered pairwise interactions is n(n − 1)/2. Real interactions are often sparse and constrained, but the illustration motivates careful contract design. The proposed architecture separates cognitive generation from bounded execution and separately governs knowledge changes, avoiding the assumption that increased model capability automatically creates reliable enterprise outcomes.')
sub('Design implications')
body('The project treats each generated application specification, retrieved note and calculation result as an object with distinct authority. A more capable model may generate better proposals and choose better evidence; it must not be allowed to silently modify an oracle or grant itself write permissions. Verification is a product capability, not only a development convenience.')
page('2 / Related work','Three engineering signals from Anthropic')
fig('research','Fig. 2. Reported observations from three separate Anthropic engineering reports (2026a–c). The panels use different units and are not comparable to ADIL performance.')
body('Anthropic (2026a) describes agent-scale source-control pressure and a server-centered changeset design. We adopt content addressing and expected-head updates for knowledge objects, not its distributed infrastructure. Anthropic (2026b) separates retained notes, memory representations and injected context, emphasizing selective consolidation. We adopt this separation with reviewed advisory notes. Anthropic (2026c) uses checkpoint comparisons, failure fingerprints and repeated verification to test a live API rewrite. We adopt a local behavioral oracle and structured mismatch records; we have no live production traffic to shadow.')
sub('Positioning')
body('The present work is neither a Rust migration nor a reimplementation of Scion. It borrows architectural principles suited to its present workload, deliberately retaining Python, SQLite and a small typed application language. The engineering choice is contingent: a future measured bottleneck may justify a compiled hot path or distributed storage. The cited benchmarks are reported by Anthropic and are not independently replicated here.')
page('3 / Architecture','An evidence-governed native runtime')
fig('architecture','Fig. 3. The three planes of ADIL: evidence and model proposals, deterministic execution and verification, and durable reviewed learning. The optional provider path was mocked in testing.')
body('The cognition plane ingests permitted materials, preserves exact source locators and proposes structured claims. In the execution plane, a typed application accepts dated monetary facts and performs approved arithmetic. In the learning plane, a consolidation pass produces immutable notes from retained learning records and user feedback. Reviewed changesets control which notes are available to future tasks.')
sub('Boundary and data model')
body('The existing native runtime supports SUM for quarterly flows, SNAPSHOT for exact quarter-end balances, and DIFFERENCE for compatible measures. Values use Decimal arithmetic and preserve provenance. Missing values are not silently converted to zero. The reporting domain is fixed in this release; other domain modules remain historical extensions, not evidence of generalized learning. The model cannot submit a report or run arbitrary code through the application contract.')
page('4 / Verification','A fixed oracle and first-difference telemetry')
fig('verification','Fig. 4. Semantic checkpoints compare expected and observed output signatures. A mismatch record stores the failure category, not financial values. The dot grouping is illustrative.')
body('Let E(c) be the frozen expected signature of fixture c and O(c) the observed signature from the native runtime. Define C(E,O) as the first nonmatching checkpoint in the ordered sequence validation, calculation, review, authority. A successful result has no mismatching checkpoint. An expected rejection must match its declared error reason. Output shape, null semantics and exact decimal value are compared separately, followed by required issue categories and review state. No external writes or regulatory submissions are permitted.')
body('The verifier returns a fingerprint derived from the checkpoint and error category. Different defects can collide at this deliberately coarse level; grouping helps triage but cannot establish identical root causes. The expected fixtures are SHA-256 pinned and maintained separately from the execution function. A repository author could still alter both the cases and pin; independent review and protected CI would be necessary for a production-grade oracle.')
page('5 / Memory','Consolidate experience without promoting speculation')
fig('memory','Fig. 5. A local memory hierarchy informed by Anthropic (2026b): retained source records, immutable notes, a derived active index, and bounded task context.')
body('A source record can be a citation-checked learning claim or feedback from a retained reporting run. A note is a structured object containing scope, category, statement, applicability, authority label and source linkage. The note ID is the hash of its canonical payload. Consolidation is deterministic, explicit and idempotent; it does not perform autonomous model-driven dreaming. Notes remain draft until a reviewer selects them, provides a rationale and supplies the configured local reviewer token.')
body('Context assembly selects active notes by task keywords, checks source-record linkage, deduplicates equivalent text within its authority and applicability, and enforces a maximum of 4,000 characters. It omits source excerpts; they can be fetched by note ID. This is a bounded lexical representation, not a semantic graph or a full wiki. Reviewed feedback is distinct from an approved rule, and active notes remain advisory. Conflicts, effective-date interpretation and source truth require human expertise.')
page('6 / Change control','Version knowledge like a durable engineering artifact')
fig('changesets','Fig. 6. A local two-writer scenario. A stale expected head receives a conflict; withdrawal is a compensating changeset rather than history deletion.')
body('Let H be the current scope head, N the set of active note IDs, and D the proposed publish or withdraw operations. A change is accepted only if the reviewer is authorised, the frozen runtime gate passes, all referenced notes resolve, the proposed membership change is valid, and the supplied expected head equals H. A new changeset stores the parent pointer, delta and rationale. Its ID hashes the payload. Within a SQLite write transaction, the active index and head are updated together.')
body('The compare-and-swap check prevents stale overwrites when two clients propose changes against the same head. The losing client must reload state and review again; this prototype does not auto-merge competing advice. The audit routine replays the chain from root and compares reconstructed membership with the materialized index. Content hashes detect accidental alteration, not a privileged attacker rewriting the database and its hashes. Withdrawals preserve history; deletion and retention policy remain separate requirements.')
page('7 / Learning loops','Separate fast checks, broader checks and memory')
fig('loops','Fig. 7. Local analogues of inner, outer and memory loops. The outer loop contains six fixed extension cases rather than production shadow requests.')
body('The inner loop is four fast fixture cases focused on exact amounts, missing inputs, duplicate facts and invalid snapshots. The outer loop is six additional fixed cases exercising ordering, unit conversion, zero values, additional date and duplicate constraints, and precision. Both use the same evaluator. Because the cases and engine were authored within the same project, this split does not imply statistical independence or unseen distribution performance.')
body('The memory loop is an operator-triggered pass over selected retained learning or feedback records. It preserves important experience as a candidate note and records a separate human decision. A review gate requires successful runtime verification, but passing the gate does not prove the note correct. In a future experiment, independently reviewed notes could be compared across repeated tasks to measure whether they reduce correction time or improve success.')
page('8 / Historical experiment','Real documents, selected native business outputs')
fig('experiment','Fig. 8. Historical reporting experiment using the user-provided 18-page operating guide and 19-sheet working workbook. Values and originals are not distributed.')
body('The operator supplied the RBNZ Managed Funds Survey Q3 2026 PDF and its corresponding workbook, along with previously generated draft proposals. The parser indexed both files; ten historical claims were replayed and eighteen citations matched. A source adapter checked labels and extracted four numeric non-formula cells in workbook sheet 6: two fund groups, deposits and other withdrawals. Six native outputs included each input measure and a selected arithmetic difference. The difference is not total net flows.')
body('A separate openpyxl read and Decimal arithmetic check recomputed expected amounts from the same four cells; all six matched. The elapsed local ingest and calculation time was 2.217 seconds, excluding external inference. Six review issues persisted, and submission remained disabled. The ten private candidate notes were not published; a repeat consolidation produced zero additional notes. Original file bytes were unchanged. This experiment is a bounded retrospective slice and does not verify a full regulatory return.')
page('9 / Failure experiment','Detect deliberate corruptions rather than trust a green test count')
fig('faultmatrix','Fig. 9. Actual replay of ten synthetic fixed cases against clean and deliberately altered executor outputs. Four expected rejections are unaffected by output-stage mutations.')
body('Four injected variants modify the first returned amount, replace a present amount with null, add an unexpected review issue, or incorrectly permit submission. The unmodified runtime passed ten of ten cases. Each corrupted variant passed four expected-rejection cases but failed six result cases, producing a blocked gate and one structural fingerprint family. These tests demonstrate detection of the chosen mutations; they do not establish completeness of the verifier or robust detection of arbitrary errors.')
sub('Regression and interaction tests')
body('The retained suites and new tests were run in four batches: 100 earlier v0.5 tests, 38 v0.6–0.7 tests, 57 v0.8–0.9 tests, and 111 v1.1–v2.2 tests. Total: 306 passing tests, including 35 new checks. The new checks cover source drift, content tampering, bounded retrieval, stale writes, concurrent publication and optional model-context contract behavior. A Chromium component workflow passed with actual local API responses through an HTTP bridge. No new external provider call occurred.')
page('10 / Authority and review','Reliability must not be confused with authority')
fig('boundary','Fig. 10. Implemented separation of model proposals, deterministic runtime checks and local review. It is not a production security or identity model.')
body('A separate fictional feedback episode exercised the review mechanism: a single advisory note was published, retrieved as 278 characters of context under a 4,000-character cap, and withdrawn by a second changeset. A replayed stale-head request received HTTP 409. Journal replay verified both changesets and zero active notes after withdrawal. This exercise intentionally did not approve any private reporting knowledge. A reviewer identity string and shared local token are demonstration controls, not authenticated enterprise identity.')
body('The use of retained memory in the optional Claude application builder is explicitly opt-in and requires external-processing permission. Context carries the selected head and note IDs in the application proposal result. The mocked-provider test establishes the software contract only. Prompts alone do not guarantee immunity to instruction injection; private materials must not be sent to an external provider without appropriate authorization.')
page('11 / Evaluation agenda','A falsifiable path from prototype to product')
fig('roadmap','Fig. 11. Proposed product and validation milestones; only the local prototype and bounded experiments have been completed.')
body('The next study should preregister tasks from unseen institutions and reporting periods, with independent domain-expert expectations. Compare a direct model, retrieval-augmented model, tool-enabled model without durable memory, and the complete ADIL runtime using the same provider, task materials and permissions. Measure task success, citation entailment, appropriate abstention, contamination, correction minutes, inference cost and memory overhead. Run repeated trials and report uncertainty, error categories and evaluator disagreement. An ablation should remove each additional component to test its incremental contribution.')
sub('Limitations and conclusion')
body('The current system does not demonstrate autonomous learning, distributed source control, a Rust implementation, production authentication, tenant isolation or live-model performance. Its rules are bounded to one application language and the local reporting domain. It nevertheless provides a working substrate for measuring the hypothesis: as models improve, explicit verification, selective memory and reversible changes may make generated work more useful. Their value must be demonstrated by outcomes, not asserted from architecture alone.')
page('References & reproduction','References (Harvard author–date)')
for t in [
'Anthropic (2026a) “Redesigning source control at Anthropic”, 13 October (updated 15 October). Available at: https://www.anthropic.com/research/redesigning-source-control (Accessed: 11 December 2026).',
'Anthropic (2026b) “The components of agent memory”, 6 November. Available at: https://www.anthropic.com/research/components-of-agent-memory (Accessed: 11 December 2026).',
'Anthropic (2026c) “Migrating our Messages API to Rust”, 25 November. Available at: https://www.anthropic.com/research/migrating-api-to-rust (Accessed: 11 December 2026).',
'ADIL (2026) <i>Useful Agent v2.2 implementation, frozen cases and experimental log</i>. Accompanying source archive: docs/v22-real-experiment.json; evaluations/useful_v22/frozen_cases.json.',
'User-supplied (2026a) <i>RBNZ Managed Funds Survey – 2026 Q3 – NEW-19Oct2026</i>. Private operating guide, 18 pages. Not distributed.',
'User-supplied (2026b) <i>managed-funds-quarterly2026-Q3 WIP_19Oct2026_filled_v2</i>. Private working workbook, 19 worksheets. Not distributed.',
'ADIL (2026) <i>Prior draft knowledge and evaluation package</i>. Private model-assisted proposals, not approved policy. Not distributed.']:
 body(t)
sub('Reproducibility and confidentiality')
body('The source package contains the local Python runtime, synthetic examples, frozen fixture file and digest, tests, original SVG/PNG/JSX figures, and a script for private-file reproduction. To repeat the historical run, supply the authorised PDF, XLSX and prior proposal JSON to scripts/reproduce_useful_v22.py. Only aggregate counts are exported. The public release excludes the source documents, private proposal content, database, tokens and financial values. See docs/USEFUL_AGENT_V22.md for startup and test instructions. The research paper is a technical preprint, not peer reviewed.')
cv.save();print('Built',PPT,PDF,'slides',len(prs.slides),'pages',PAGE)
