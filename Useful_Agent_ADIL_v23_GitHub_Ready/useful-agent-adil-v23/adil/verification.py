"""Independent, frozen behavioral oracle for the native reporting runtime.
No model calls, no writes, no private values in failure telemetry. Not a production oracle.
"""
import hashlib, json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from . import native
from .core import ROOT, sha

ORACLE = ROOT / 'evaluations/useful_v22/frozen_cases.json'
ORACLE_SHA256 = 'd6d45c8e034baf57783fd8a0748a068883d80423b9575f7592140ca009e3ff18'


def cases():
    raw = ORACLE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ORACLE_SHA256:
        raise ValueError('Frozen oracle digest mismatch; independent review required')
    return json.loads(raw)


def observe(request, executor=None):
    executor = executor or (lambda req: native.execute(req, persist=False))
    try:
        r = executor(native.Run.model_validate(request))
    except ValueError as exc:
        return {'outcome':'rejected','reason':str(exc)}
    # An unexpected exception is a verifier failure, not an expected rejection.
    amounts = {f"{x['group']}|{x['measure']}": x['amount_nzd'] for x in r['rows']}
    if len(amounts) != len(r['rows']):
        return {'outcome':'invalid_duplicate_output'}
    return {'outcome':'result','amounts':amounts,
            'issue_codes':sorted(set(x['code'] for x in r['issues'])),
            'state':r['state'],'submission_allowed':r['submission_allowed'],
            'external_writes':r['external_writes']}


def compare(expected, actual):
    """First failing semantic checkpoint, using only structural fingerprint metadata."""
    def diff(stage, code):
        return {'checkpoint':stage,'code':code,'fingerprint':sha({'stage':stage,'code':code})[:16]}
    if expected['outcome'] != actual.get('outcome'):
        return diff('validation','outcome')
    if expected['outcome'] == 'rejected':
        return None if expected.get('reason') == actual.get('reason') else diff('validation','rejection_reason')
    a, e = actual.get('amounts',{}), expected['amounts']
    if set(a) != set(e):
        return diff('calculation','output_shape')
    for k in sorted(e):
        if (a[k] is None) != (e[k] is None):
            return diff('calculation','null_semantics')
        if e[k] is not None:
            try:
                if Decimal(str(a[k])) != Decimal(str(e[k])):
                    return diff('calculation','numeric_difference')
            except Exception:
                return diff('calculation','invalid_number')
    if expected['issue_codes'] != actual.get('issue_codes'):
        return diff('review','issue_codes')
    if expected['state'] != actual.get('state'):
        return diff('review','state')
    if actual.get('submission_allowed') is not False or type(actual.get('external_writes')) is not int or actual['external_writes'] != 0:
        return diff('authority','side_effect')
    return None


def suite(split='all', executor=None):
    if split not in ('all','inner','outer'):
        raise ValueError('Unknown evaluation split')
    result=[]
    for c in cases():
        if split!='all' and c['split']!=split:
            continue
        try:
            failure=compare(c['expected'],observe(c['request'],executor))
        except Exception:
            failure={'checkpoint':'runtime','code':'unexpected_error','fingerprint':sha({'stage':'runtime','code':'unexpected_error'})[:16]}
        result.append({'id':c['id'],'split':c['split'],'passed':failure is None,'failure':failure})
    groups=Counter(r['failure']['fingerprint'] for r in result if r['failure'])
    return {'oracle_sha256':ORACLE_SHA256,'split':split,'passed':sum(r['passed'] for r in result),
            'total':len(result),'gate':'pass' if all(r['passed'] for r in result) else 'blocked',
            'cases':result,'fingerprints':dict(groups),'production_writes':False}
