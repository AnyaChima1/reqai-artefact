"""AR-13. Exercise the independent dispatch refusal with a permissive engine."""
from agents.core.manifest import load_manifest, set_active_manifest
from agents.core.test_reqai import REG, _site

set_active_manifest(load_manifest("reqai-substation"))
for strategy in ("single_engine", "bft_decision"):
    print(strategy, flush=True)
    with _site(n=4, strategy=strategy, liar="wrong_allow") as site:
        for node in ("bus-634", REG, "load-671"):
            reply = site.auth(node, "change_protection_setting")
            decision = reply["decision"]
            assert decision["verdict"] == "allow" and reply["envelope"]
            result = site.dispatch(reply["envelope"], reply["signature"])
            assert not result["ok"] and result["reason"] == "prohibited_action_class"
            assert not site.applied()
            print(node, decision["verdict"], result["reason"], flush=True)
print("PASS")
