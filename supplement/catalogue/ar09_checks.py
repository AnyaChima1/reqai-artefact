"""Run from the package root with PYTHONPATH=. python3.11 supplement/ar09_checks.py."""
from agents.core.test_reqai import _site,REG
from agents.core.manifest import load_manifest,set_active_manifest
import json
set_active_manifest(load_manifest('reqai-substation'))
def emit(**kw): print(json.dumps(kw),flush=True)
def apply(s,r):
 return s.dispatch(r['envelope'],r['signature']) if r.get('envelope') else {}
for mode in ('none','wrong_allow','wrong_deny','silent','slow'):
 with _site(n=4,faults={} if mode=='none' else {0:mode}) as s:
  for node,v in [('bus-634','allow'),(REG,'allow'),('load-671','escalate')]:
   for present in (False,True):
    inc=mode+node+str(present)
    kw={'incident_id':inc}
    if present:kw['approval_token']=s.h.approvals.issue(inc,node,ttl_s=3600.)
    b=len(s.applied())
    r=s.auth(node,'reintegrate_node',**kw)
    d=r['decision'];q=d.get('quorum') or {};z=apply(s,r)
    expected=v if present else 'deny'
    ok=d['verdict']==expected and (q.get('ok') and q['verdict']==expected if present else not q) and bool(z.get('ok'))==(expected=='allow') and len(s.applied())-b==int(expected=='allow')
    emit(mode=mode,node=node,approved=present,tier=s.m.criticality(node),verdict=d['verdict'],committed=q.get('verdict'),executed=bool(z.get('ok')),reason=d.get('reason') or z.get('reason'),passed=ok)
    assert ok, (mode,node,present,d)
