"""AR-23. Suppress the policy version on an otherwise valid regulator release."""
from dataclasses import replace
from unittest.mock import patch
from agents import graph
from agents.core import audit, ledger
from agents.core.governance import GovernanceClient
from agents.core.manifest import load_manifest, set_active_manifest
from agents.core.test_reqai import REG, RELEASE, _site

original = GovernanceClient.decide

def missing_version(*args, **kwargs):
    return replace(original(*args, **kwargs), policy_version=None)

set_active_manifest(load_manifest("reqai-substation"))
with _site(n=4, edit=lambda t: t.replace("postgres = true", "postgres = false")) as site:
    workflow = graph.build_action_graph()
    sink = audit.audit_sink(site.m)
    request = dict(telemetry=dict(node_id=REG, session_elapsed_s=10000.0),
                   proposed_action="set_regulator_tap", proposed_command=RELEASE,
                   anomaly_score=.95, detection=dict(detector_id="zscore",
                                                     calibration_hash=site.m.calibration_hash))
    with patch.object(GovernanceClient, "decide", missing_version):
        result = workflow.invoke(request)
    assert sink.flush(40)
    record = ledger.query(site.st.rpcs[0], result["cometbft_commit"]["queued"])
    assert record["decision_id"] == result["decision_id"] and not site.applied()
    assert record["policy_verdict"] == "escalate"
    assert record["policy_reason"] == "policy_version_missing"
    assert not record.get("policy_version")
    fields = record["extra"]
    assert fields["version_status"] == "unavailable" and fields["placement"] == "ledger"
    print(record["policy_verdict"], record["policy_reason"], fields["version_status"], fields["placement"])
    audit.reset_sinks()
print("PASS")
