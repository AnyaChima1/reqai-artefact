from common import *
from agents.core import dispatch
from types import SimpleNamespace
import threading
m=load_manifest('reqai-substation')
T=int(reqai.ledger_budget_s(m)*1e9)
assert T==20_000_000_000
a='set_regulator_tap'
r=dict(site=decisions.site_of(m),decision_id='case',node_id=REG,action=a,command=reqai.normalize_command(a,RELEASE),manifest_hash=m.manifest_hash,placement='ledger',policy_version='test',verdict='allow')
q={'ok':True,'record':r,'count':3}
for delta in (-1,0,1):
 now=[4_000_000_000]
 clock=SimpleNamespace(monotonic_ns=lambda:now[0])
 def read(*args,**kw):
  now[0]=18_500_000_000
  return q
 def confirm(*args,timeout_s):
  assert timeout_s==1.5
  now[0]=T+delta
 with patch.object(decisions,'time',clock),patch.object(decisions,'submit',return_value={'accepted':True}),patch.object(decisions,'read_committed',read),patch.object(decisions,'request_problem',confirm):
  ans=decisions.decide(m,None,decision_id='case',node_id=REG,action=a,command=RELEASE,threat_confidence=.99,policy_version='test',timeout_s=15,expiry_ns=T)
  assert ans['ok']==(delta<0)
 core=SimpleNamespace(manifest=m,_lock=threading.Lock(),quorum_checks=[])
 now[0]=T-500_000_000
 def check(*args,timeout_s):
  assert timeout_s==.5
  now[0]=T+delta
  return q
 with patch.object(dispatch,'time',clock),patch.object(decisions,'read_committed',check):
  refusal=dispatch.DispatchCore._reqai_check(core,dict(r,authorization_expiry_ns=T))
  assert refusal==(None if delta<0 else ('authorization_timeout',None))
 emit(offset_ns=delta,signer_verification=ans['ok'],dispatch_verification=refusal is None,passed=True)
