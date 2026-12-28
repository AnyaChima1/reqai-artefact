from common import *
from common import _site
import threading
def sleep_until(ns):
 time.sleep(max(0,(ns-time.monotonic_ns())/1e9))
with _site(n=4) as s:
 for mode in ('timely','late_dispatch','late_signer'):
  b=len(s.applied()); hold={}; true=decisions.decide;read=decisions.read_committed;ident=ledger.node_identity
  batches=[];barrier=[None]
  def identity(ep,*a,**k):
   gate=barrier[0]
   if gate is not None:gate.wait(timeout=1)
   return ident(ep,*a,**k)
  def parallel(*a,**kw):
   if kw.get('key') or hold.get('done'):
    barrier[0]=threading.Barrier(4)
    q=read(*a,**kw)
    batches.append(dict(stage='request' if kw.get('key') else 'dispatch',need=q['need'],matching=q['count'],parallel=not barrier[0].broken,timeout=kw['timeout_s']))
    barrier[0]=None
    return q
   return read(*a,**kw)
  def timed(*a,**kw):
   expiry=kw['expiry_ns'];hold['expiry']=expiry
   q=true(*a,**kw);assert q['ok'] and q['verdict']=='allow'
   hold['done']=True
   if mode!='timely':sleep_until(expiry+ (20_000_000 if mode=='late_signer' else -450_000_000))
   return q
  with patch.object(ledger,'node_identity',identity),patch.object(decisions,'decide',timed),patch.object(decisions,'read_committed',parallel):
   start=time.monotonic_ns()
   r=s.auth(REG,'set_regulator_tap',command=RELEASE)
   d=r['decision'];expiry=hold['expiry']
   if mode!='late_signer': assert r['envelope']['authorization_expiry_ns']==expiry
   if mode=='late_dispatch':sleep_until(expiry+20_000_000)
   z=apply(s,r)
   elapsed=(time.monotonic_ns()-start)/1e9
   assert 20 <= (expiry-start)/1e9 < 20.05 and len(s.applied())-b==int(mode=='timely')
   assert all(x['matching']>=3 and x['parallel'] for x in batches)
   if mode=='timely':assert z['ok'] and len(batches)==2
   if mode=='late_dispatch':assert not z['ok'] and z['reason']=='authorization_timeout'
   if mode=='late_signer':assert d['verdict']=='escalate' and not r['envelope'] and d['reason']=='authorization_timeout'
   emit(mode=mode,elapsed_s=elapsed,verdict=d['verdict'],executed=bool(z.get('ok')),reason=d.get('reason') or z.get('reason'),reads=batches,passed=True)
