import sys,json,hashlib,subprocess,re
from pathlib import Path
src=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(src/'simulation/network_harness'),str(src)]
import actuator_relay as ar
sha='7780786081e2782c03738731be49a7febfd91907'
files=['agents/core/signer.py','agents/core/dispatch.py','simulation/network_harness/actuator_relay.py']+['agents/response/'+x+'.py' for x in ('__init__','absence_monitor','actions','mechanize','response_log')]
assert set((src/'agents/response').glob('*.py'))=={src/x for x in files[3:]}
for f in files+['simulation/pydss_models/ieee13_cosim/DSSfiles/'+x for x in ('IEEE13Nodeckt.dss','IEEELineCodes.DSS')]:
 if (src/f).is_symlink():
  assert str((src/f).readlink())==subprocess.check_output(["git","-C",str(src),"show",sha+":"+f],text=True)
  f=str((src/f).resolve().relative_to(src))
 data=(src/f).read_bytes()
 assert data==subprocess.check_output(['git','-C',str(src),'show',sha+':'+f])
 text=data.decode('utf-8',errors='replace')
 pat=r'change_protection_setting|protection_trip|protection_setting' if f in files else r'^\s*new\s+(?:object\s*=\s*)?(?:relay|recloser|fuse)\.'
 hits=[i for i,l in enumerate(text.splitlines(),1) if re.search(pat,l,re.I)]
 print(json.dumps(dict(source=f,sha256=hashlib.sha256(data).hexdigest(),hits=hits)))
 assert not hits
b=ar.HelicsRelayBinding()
for target in ('bus-634','regulator-reg1','load-671'):
 for action in ('protection_trip','change_protection_setting'):
  before=b.snapshot()
  out=b.apply(target,action,{})
  assert not out['applied'] and out['reason']=='unsupported_action' and b.snapshot()==before
  print(json.dumps(dict(rule='AR-14',target=target,action=action,outcome=out['reason'])))
assert b.apply('regulator-reg1','isolate_node',{'decision_id':'control'})['applied']
print('PASS relay control and exclusion')
