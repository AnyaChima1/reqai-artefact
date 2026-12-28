# Authority requirements and supporting tests

`catalogue/index.html` and `catalogue/catalogue.csv` list the 24 requirements. `Table1-rows.tex` holds the rows of Table 1. `catalogue/records.json` gives the eight-field record of each requirement and `catalogue/traces.json` links each record to its tests. The [requirements file](../docs/reqai-authority-requirements.md) links to the tests in this repository.

## Verification

Run `python3.11 verify_supplement.py` from this directory. It checks the file hashes, the match between the records and Table 1, and the recorded AR-08, AR-09 and AR-14 outcomes.

To rebuild the catalogue, run `python3.11 build_catalogue.py ..` from this directory in a disposable checkout.

## Local tests

Use Python 3.11, OPA 1.18.1 and the CometBFT 0.38.12 test binaries. From the repository root, set CHECKS to the absolute path of this directory and run `PYTHONPATH=. python3.11 "$CHECKS/ar14.py"`. The test submits a trip command to the signer and to dispatch for each of three assets. Both interfaces reject it before execution, and a valid isolation passes through the same stack. This test is separate from the 49 component tests.

`followup.txt` describes the local tests for AR-04, AR-09, AR-10, AR-15, AR-17 and AR-23.

## Timing

For each action class and cloud cell, the three runs are pooled and the N responses sorted in ascending order. The p99 is the value at zero-based index round(0.99*(N-1)). The dedicated runs are computed per run. Denials and escalations count as responses. The 33 cloud cells, 13 dedicated runs and four approval conditions use the same implementation. The 296 replayed requests compare verdict and execution and take no new timings.

The 30 local checks in [ar09-checks.jsonl](ar09-checks.jsonl) cover three asset ratings with and without approval across five validator configurations. The earlier ten cases in [reintegration.csv](catalogue/reintegration.csv) remain separate. From the package root, run `PYTHONPATH=. python3.11 supplement/ar09_checks.py` in the test environment to repeat the 30 checks.

## Local timing and policy-version checks

The [local directory](local/) pairs the scripts with their recorded JSONL observations. With the dependencies and environment variables from the root README, run these from the repository root in a disposable checkout.

```sh
for check in versions delay expiry boundary; do
    PYTHONPATH=. python3.11 "supplement/local/$check.py"
done
```

The version checks distinguish absence and mismatch from a matching policy version. They cannot detect a stale version shared by both components. The delay checks cover 0, 50, 250 and 1,200 ms at three confidence values. The expiry checks delay the signer or dispatch and observe parallel validator reads. The boundary checks use a controlled clock at offsets of −1, 0 and +1 ns from expiry. The observations come from local tests and remain separate from the 116 archived cloud runs.

## Fault and audit traces

From the checkout root with the local environment above, run these checks and compare standard output with the corresponding logs.

```sh
PYTHONPATH=. python3.11 -B supplement/local/protection.py
PYTHONPATH=. python3.11 -B supplement/local/missing-version.py
```

AR-07 uses local fault injection in `scripts/reqai/check_ar07.py`. The standard workload excludes repeats. AR-13 covers the cloud cells and six local dispatch checks. AR-23 distinguishes the 11 authorization records in the simulation, seven separate local readbacks and the additional missing-version check. These sets serve different purposes and should remain separate.
