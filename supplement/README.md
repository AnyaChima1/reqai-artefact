# Authority requirements and supporting tests

`catalogue/index.html` and `catalogue/catalogue.csv` list the 24 requirements. `Table1-rows.tex` holds the rows of Table 1. `catalogue/records.json` gives the eight-field record of each requirement and `catalogue/traces.json` links each record to its tests. The [requirements file](../docs/reqai-authority-requirements.md) links to the tests in this repository.

## Verification

Run `python3.11 verify_supplement.py` from this directory. It checks the file hashes, the match between the records and Table 1, and the recorded AR-14 outcomes.

To rebuild the catalogue, run `python3.11 build_catalogue.py ..` from this directory in a disposable checkout.

## Local tests

Use Python 3.11, OPA 1.18.1 and the CometBFT 0.38.12 test binaries. From the repository root, set CHECKS to the absolute path of this directory and run `PYTHONPATH=. python3.11 "$CHECKS/ar14.py"`. The test submits a trip command to the signer and to dispatch for each of three assets. Both interfaces reject it before execution, and a valid isolation passes through the same stack. This test is separate from the 36 component tests.

`followup.txt` describes the local tests for AR-04, AR-09, AR-10, AR-15, AR-17 and AR-23.

## Timing

For each action class and cloud cell, the three runs are pooled and the N responses sorted in ascending order. The p99 is the value at zero-based index round(0.99*(N-1)). The dedicated runs are computed per run. Denials and escalations count as responses. The 33 cloud cells predate the corrections to the dispatch rating check and the audit records. The 13 dedicated runs and four approval conditions use the corrected implementation. The 296 replayed requests compare verdict and execution and take no new timings.
