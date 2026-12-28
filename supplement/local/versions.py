from common import *
from common import _site
import dataclasses,hashlib
from agents.core.governance import GovernanceClient
orig=GovernanceClient.decide
with _site(n=4) as s:
 for mode in ('matching','mismatch','missing','restored'):
  seen=[]
  def respond(*a,**kw):
   d=orig(*a,**kw)
   if mode in ('missing','mismatch'):d=dataclasses.replace(d,policy_version=None if mode=='missing' else hashlib.sha256(b'different-test-policy').hexdigest())
   return d
  submit=decisions.submit
  def record(*a,**kw):
   result=submit(*a,**kw);seen.append(result);return result
  b=len(s.applied())
  with patch.object(GovernanceClient,'decide',respond),patch.object(decisions,'submit',record):
   r=s.auth(REG,'set_regulator_tap',command=RELEASE)
   d=r['decision'];z=apply(s,r)
  expected=mode in ('matching','restored')
  ok=bool(z.get('ok'))==expected and d['verdict']==('allow' if expected else 'escalate') and len(s.applied())-b==int(expected)
  if mode=='mismatch':ok &= len(seen)==1 and not seen[0]['accepted'] and 'policy version' in str(seen[0])
  if mode=='missing':ok &= not seen
  emit(mode=mode,verdict=d['verdict'],executed=bool(z.get('ok')),reason=d.get('reason'),submission=seen,passed=ok)
