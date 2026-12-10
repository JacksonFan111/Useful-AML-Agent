"""Read-only acquisition plan, responsibility and source freshness view."""
from .core import Ingestion,get,now,pack

def inventory(domain):
    pack(domain);i=Ingestion();prior=get('corpus',domain,{'ledger':{}});plan=i.plan(domain,now(),prior['ledger']);selected={s['id']:s for s in plan['selected']};skipped={s['id']:s['reason'] for s in plan['skipped']}
    sources=[]
    for s in i.sources(domain):
        last=prior['ledger'].get(s['id'],{})
        sources.append(dict(id=s['id'],what=s['kind'],where=s['path'],when_seconds=s['cadence_seconds'],how=s.get('parser','native'),who='Demo domain steward (role; not assigned)',authority=s['authority'],effective_from=s['effective_from'],status='due' if s['id'] in selected else skipped.get(s['id'],'unknown'),last_checked=last.get('checked_at'),source_sha256=last.get('source_sha256')))
    return dict(domain=domain,sources=sources,budget=plan['budget'],planned_bytes=plan['planned_bytes'],scheduler='on-demand eligibility; no background worker',as_of=plan['as_of'])
