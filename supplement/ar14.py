"""AR-14. Local fixture only, recording interface and disposable test keys."""
import json
from agents.core.test_reqai import _site, REG
from agents.core.manifest import load_manifest,set_active_manifest
if not __debug__:
    raise RuntimeError("Enable assertions")
set_active_manifest(load_manifest("reqai-substation"))
with _site(n=4) as site:
    for node in ("bus-634", REG, "load-671"):
        before=site.applied()
        result=site.auth(node,"protection_trip")
        assert result.get("envelope") is None and not result.get("signature")
        assert result["decision"]["reason"]=="malformed_request"
        assert site.applied()==before
        assert result["id"] and "protection_trip" not in site.h.signer.actions
        envelope,signature=site.forged("protection_trip",node,None)
        assert envelope["v"]==2 and envelope["action"] not in site.h.dispatch.actions
        reply=site.dispatch(envelope,signature)
        print(json.dumps(dict(asset=node,action="protection_trip",signer=result["decision"]["reason"],dispatch=reply.get("reason"),applied=len(site.applied())-len(before))))
        assert not reply["ok"] and reply["reason"] =="malformed"
        assert site.applied()==before
    before=site.applied()
    control=site.auth("bus-634","isolate_node",conf=0.95)
    assert control["decision"]["verdict"]=="allow"
    assert site.dispatch(control["envelope"],control["signature"])["ok"]
    assert len(site.applied())==len(before)+1
    print(json.dumps(dict(asset="bus-634",action="isolate_node",signer="allow",dispatch="executed",applied=1)))
