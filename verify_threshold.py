"""Run python3.11 verify_threshold.py from the repository root.

For each accepted integer threshold, check the unchanged site configuration
first. Then vary only the tap deadline and declaration in memory to probe the
placement function. These synthetic probes do not measure response times.
"""
from agents.core.manifest import load_manifest
from agents.core.reqai import check_manifest, placement


def main():
    if not __debug__:
        raise SystemExit("Run without -O so the checks execute.")
    manifest = load_manifest("reqai-substation")
    tap = "set_regulator_tap"
    spec = manifest.raw["reqai"]["actions"][tap]
    original = spec.copy()
    actions = ("isolate_node", tap, "reintegrate_node")
    thresholds = range(19_000, 30_001)
    matches = rejected = 0

    for threshold in thresholds:
        manifest.raw["timing"]["ledger_min_deadline_ms"] = threshold
        spec.update(original)
        check_manifest(manifest)
        assert [placement(manifest, action) for action in actions] == [
            "local", "ledger", "ledger"
        ], threshold

        for offset, expected in ((-1, "local"), (0, "ledger"), (1, "ledger")):
            deadline = threshold + offset
            for declared in ("none", "local", "ledger"):
                spec.update(deadline_ms=deadline, placement=declared)
                case = (threshold, deadline, declared, expected)
                try:
                    result = placement(manifest, tap)
                except ValueError as exc:
                    assert declared != expected and "does not follow" in str(exc), case
                    rejected += 1
                else:
                    assert declared == result == expected, case
                    matches += 1

    assert (matches, rejected) == (33_003, 66_006)
    print(f"PASS: site placements unchanged across {len(thresholds)} thresholds, "
          f"{matches} boundary matches, {rejected} mismatches rejected")


if __name__ == "__main__":
    main()
