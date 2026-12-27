from agents.core.test_reqai import _site,REG,RELEASE,PIN
from agents.core.manifest import load_manifest,set_active_manifest
from agents.core import decisions,ledger,reqai
from unittest.mock import patch
from contextlib import ExitStack
import json,sys,time
set_active_manifest(load_manifest('reqai-substation'))
def emit(**kw): print(json.dumps(kw),flush=True)
def apply(s,r):
 return bool(r.get('envelope') and s.dispatch(r['envelope'],r['signature'])['ok'])
def local():
 for mode in ('none','wrong_allow'):
  with _site(n=4,liar=mode) as s:
   with ExitStack() as st:
    spies={name:st.enter_context(patch.object(obj,name,wraps=getattr(obj,name))) for obj,name in [(ledger,'_rpc_one'),(decisions,'decide'),(decisions,'read_committed'),(decisions,'submit')]}
    for c,v in [(.49,'deny'),(.5,'escalate'),(.85,'escalate'),(.86,'allow'),(.95,'allow')]:
     b=len(s.applied());r=s.auth('bus-634','isolate_node',c);d=r['decision'];ok=apply(s,r)
     calls={k:x.call_count for k,x in spies.items()}
     emit(rule='AR-04/15',mode=mode,c=c,required=v,observed=d['verdict'],repeat=d['recent_repeat'],executed=ok,cumulative_calls=calls)
     assert not d['recent_repeat'] and d['verdict']==('allow' if mode=='wrong_allow' else v) and ok==(d['verdict']=='allow') and len(s.applied())==b+int(ok) and not any(calls.values())
    r=s.auth(REG,'set_regulator_tap',command=RELEASE);ok=apply(s,r)
    counts={k:x.call_count for k,x in spies.items()}
    emit(rule='AR-15 control',mode=mode,calls=counts,executed=ok)
    assert ok and all(counts.values())
def life():
 for mode in ('none','wrong_allow','wrong_deny','silent','slow'):
  with _site(n=4,faults={} if mode=='none' else {0:mode}) as s:
   for node,v in [('load-671','escalate'),('bus-634','allow')]:
    tok=s.h.approvals.issue('sample',node,ttl_s=3600.)
    r=s.auth(node,'reintegrate_node',incident_id='sample',approval_token=tok)
    d=r['decision'];ok=apply(s,r);q=d.get('quorum') or {}
    emit(rule='AR-09',mode=mode,node=node,verdict=d['verdict'],committed=q.get('verdict'),count=q.get('count'),executed=ok,reason=d.get('reason'))
    assert q.get('ok') and d['verdict']==q['verdict']==v and ok==(v=='allow')
def rating():
 for rating in ('high','normal','life_safety'):
  with _site(n=4,edit=lambda t:t.replace('"regulator-reg1" = "high"','"regulator-reg1" = "'+rating+'"')) as s:
   assert s.m.criticality(REG)==rating
   pol=s.h.signer.governance.decide('set_regulator_tap',REG,.99,recent_repeat=False,command=RELEASE)
   r=s.auth(REG,'set_regulator_tap',command=RELEASE);d=r['decision'];ok=apply(s,r)
   emit(rule='AR-10',rating=rating,engine=pol.verdict,ledger=d['quorum']['verdict'],executed=ok)
   assert pol.verdict==d['quorum']['verdict']==('escalate' if rating=='life_safety' else 'allow') and ok==(rating!='life_safety')
def quorum():
 for n in (4,7):
  with _site(n=n) as s:
   f=(n-1)//3
   for count in (2*f,2*f+1):
    r=s.auth(REG,'set_regulator_tap',command=RELEASE)
    assert r['decision']['verdict']=='allow'
    key=decisions.record_key(s.m,r['id']);eps=reqai.validators_rpc(s.m);real=ledger.query_raw
    for _ in range(40):
     vals=[real(ep,key) for ep in eps]
     if vals[0] and len(set(vals))==1:break
     time.sleep(.15)
    assert vals[0] and len(set(vals))==1
    def mask(ep,k,*args,**kw):
     if k==key and ep not in eps[:count]:return None
     return real(ep,k,*args,**kw)
    before=len(s.applied())
    with patch.object(ledger,'query_raw',mask):
     out=s.dispatch(r['envelope'],r['signature'])
    check=s.h.dispatch.quorum_checks[-1];delta=len(s.applied())-before
    emit(rule='AR-17',n=n,visible=count,observed=check['count'],executed=out['ok'],reason=out.get('reason'),applied=delta)
    assert check['count']==count and out['ok']==(count==2*f+1) and delta==int(out['ok'])
def auditcheck():
 from agents import graph
 from agents.core import audit
 with _site(n=4,edit=lambda t:t.replace('postgres = true','postgres = false')) as s:
  g=graph.build_action_graph();sink=audit.audit_sink(s.m)
  ids=[]
  for tag,act,node,c,cmd,stage,vs,tier,v,reason in [
   ('unlisted','isolate_node','unlisted-test-asset',.95,None,'precheck','not_evaluated','unavailable','escalate','undeclared_criticality'),
   ('unknown','open_breaker','bus-634',.95,None,'precheck','not_evaluated','unavailable','deny','malformed_request'),
   ('unsupported','set_regulator_tap','load-671',.95,RELEASE,'precheck','not_evaluated','prohibited','deny','unsupported_asset_action'),
   ('missing','reintegrate_node','bus-634',.95,None,'precheck','not_evaluated','advisory','deny','approval_token_missing'),
   ('low','isolate_node','bus-634',.2,None,'site','recorded','prohibited','deny',None),
   ('pinned','set_regulator_tap',REG,.95,PIN,'ledger','recorded','prohibited','deny',None),
   ('unavailable','set_regulator_tap',REG,.95,RELEASE,'ledger_unavailable','recorded','unavailable','escalate','no_ledger_quorum')]:
   item=dict(telemetry={'node_id':node,'session_elapsed_s':float(10000+len(ids)*2000)},proposed_action=act,anomaly_score=c,detection={'detector_id':'zscore','calibration_hash':s.m.calibration_hash})
   if cmd:item['proposed_command']=cmd
   eps=reqai.validators_rpc(s.m)
   with ExitStack() as stack:
    ask=stack.enter_context(patch.object(decisions,'decide',wraps=decisions.decide))
    if tag=='unavailable':
     real=ledger.query_raw
     def limited(ep,k,*args,**kwargs):return None if ep not in eps[:2] else real(ep,k,*args,**kwargs)
     stack.enter_context(patch.object(ledger,'query_raw',limited))
    res=g.invoke(item)
   did=res['decision_id'];ids.append(did);d=res['authorization']['decision']
   assert sink.flush(40)
   key=res['cometbft_commit']['queued'];rec=ledger.query(s.st.rpcs[0],key)
   assert rec and rec['decision_id']==did
   ex=rec.get('extra') or {}
   row=dict(case=tag,verdict=rec.get('policy_verdict'),reason=rec.get('policy_reason'),tier=ex.get('tier'),stage=ex.get('evaluation_stage'),status=ex.get('version_status'),version=rec.get('policy_version'),placement=ex.get('placement'),executed=bool((res.get('dispatch_result') or {}).get('ok')),count=(d.get('quorum') or {}).get('count'))
   row['matches']=row['verdict']==v==d['verdict'] and row['reason']==reason==d.get('reason') and row['tier']==tier and row['stage']==stage and row['status']==vs and row['version']==d.get('policy_version') and bool(row['version'])==(vs=='recorded') and row['placement']==reqai.placement(s.m,act) and not row['executed']
   if tag=='unavailable':
    row['request_version']=ask.call_args.kwargs['policy_version']
    row['local_verdict']=d['local_verdict']
    post=s.committed(did)
    row['after_restoring_reads']=post.get('verdict') if post else None
    row['matches'] &= row['version']==row['request_version'] and row['count']==2 and row['local_verdict']=='allow'
   emit(rule='AR-23',**row)
   assert row['matches']
  report=sink.reconcile(ids);emit(rule='AR-23 readback',verified=report['verified'],total=report['total'],on_ledger=report['on_ledger'])
  audit.reset_sinks()
if __name__=='__main__':
 for name in sys.argv[1:]:
  try:globals()[name]();print('PASS',name)
  except Exception:
   import traceback
   traceback.print_exc();raise
