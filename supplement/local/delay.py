from common import *
from common import _site
for delay in (0,.05,.25,1.2):
 with _site(n=4,liar='slow',liar_slow_s=delay) as s:
  for c in (.86,.85,.49):
   b=len(s.applied());t=time.monotonic()
   r=s.auth('bus-634','isolate_node',conf=c);d=r['decision'];z=apply(s,r)
   elapsed=(time.monotonic()-t)*1000
   want='escalate' if delay>1 else {0.86:'allow',.85:'escalate',.49:'deny'}[c]
   ok=d['verdict']==want and bool(z.get('ok'))==(want=='allow') and len(s.applied())-b==int(want=='allow') and (delay not in (.05,.25) or 16<elapsed<1000)
   emit(delay_ms=int(delay*1000),confidence=c,observed_ms=round(elapsed,3),verdict=d['verdict'],executed=bool(z.get('ok')),reason=str(d.get('reason'))[:36],passed=ok)
