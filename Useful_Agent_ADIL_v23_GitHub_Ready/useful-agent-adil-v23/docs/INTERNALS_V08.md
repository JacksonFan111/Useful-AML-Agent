# ADIL v0.8: continuous learning and professional judgment

## First principles
A competent expert separates what is true, what is required, what is observed, what worked previously, and what remains uncertain. Learning is candidate knowledge acquisition, not model-weight training. Organisational awareness means documented roles, incentives, deadlines and authority, never hidden motive detection or employee surveillance.

## Working vertical slice
`/expertise` offers six domains and five situations. `POST /api/expertise/run` accepts only domain and scenario. `expertise.py` selects trusted synthetic snapshots within a fixed deployment tenant, jurisdiction and date, checks effective periods, hashes admitted records, records refresh eligibility and preserves unchanged evidence. It distinguishes policy, external proposals, observations, role assignments and reviewed precedent. Only approved applicable policies govern the advisory rule; conflicting policies force abstention. External guidance always remains a proposal. The decision engine requires clear ownership and evidence completeness before preparing a review; it never approves. The user receives evidence references, unknowns, tradeoffs and a communication suggestion. The ledger is persisted in existing SQLite storage by scope/scenario. The existing guided and advanced applications remain intact.

## What / where / when / how / who
- What: scoped policy, observations, precedent, authority and external developments; not private personalities.
- Where: allowlisted institution repositories and approved external publisher feeds (future connectors). This demo reads a packaged JSON snapshot only.
- When: effective date gates; daily internal and weekly external eligibility; no background scheduler in this version.
- How: exact scope filtering before reasoning, typed request, hashes, conflicts, explicit advisory alternatives and review. Future live model proposes cited structured claims; a deterministic verifier checks source and scope. Never treat a model output or stakeholder assertion as a verified fact.
- How much: existing v0.7 document budget controls remain; new lab has fixed bounded fixture corpus, not arbitrary ingestion.
- Who: accountable domain owner approves; source steward maintains records; analyst verifies facts; reviewer labels evals; engineer fixes the failing module. Roles in fixtures are fictional, not authenticated identities.

## Evaluation methodology
Thirty domain-scenario checks (6 x 5), plus refresh, scope/expiry, API injection and conflicting observations. The labels were written by the developer alongside fixtures; this is a deterministic behavior test, not independent professional judgment accuracy. Future experiment: independently label anonymised cases with two qualified reviewers; adjudicate disagreements, compare deterministic baseline vs a single live model vs model+reflection. Track false approvals, cross-scope leaks, unsupported motive claims, conflict detection, appropriate escalation and useful action. Keep training/development and held-out scenarios distinct, and track cost and latency. Stop on critical policy violations even if aggregate accuracy improves.

## Limits
No live LLM, external network ingestion, real org identities or office politics inference, arbitrary new rules, hardened tenant security, human study, autonomous scheduling or production governance. The fixed tenant is not enterprise auth; the legacy local API is also unauthenticated. No private data. The lab is a new advisory module called by FastAPI, not a new MCP tool; future MCP integration must preserve the same trust boundary. Scope checks only apply to this lab, not a claim of isolation across the whole application.
