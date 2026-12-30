# Deadline-Aware Placement of Authority Requirements for Autonomous Agents in Cyber-Physical Systems

Replication package for the paper. It contains the policy, the site configuration, the enforcement code, the tests, the experiment records and a results checker.

## Scope of the package

The REQAI experiments use the shared DAAISA substation simulator, signer, dispatch service and policy engine. They measure authorization from a request to refusal, escalation or a dispatch response. A separate study uses the same infrastructure to evaluate the return of isolated equipment to service. Table 2 reports only the REQAI authorization experiments.

Use the REQAI site configuration and the E16 records below. The archived inputs and shared registry retain their original build identifiers for reproducibility. The [audit example](docs/recovery-audit.md) shows how the simulator links a reintegration outcome to the authority decision for AR-23.

## Check the results

Run these commands from the repository root with Python 3.11. The five checks use the standard library and need no cloud credentials.

```sh
python3.11 verify.py
python3.11 supplement/verify_supplement.py
python3.11 verify_threshold.py
python3.11 -B analyses/field-omission/check.py
python3.11 -B analyses/outcomes/analyse.py
git diff --exit-code HEAD -- analyses
```

`verify.py` checks the input hashes, exercises the placement rule, recomputes the main counts and response times, prints each cell of Table 2 and ends with **PASS**. `verify_supplement.py` checks the 24 requirement records against Table 1 and verifies the [local observations](supplement/README.md) for reintegration, policy versions, delays and expiry.

The [field-omission analysis](analyses/field-omission/) compares the 24 requirement records and their configured paths. The [outcome analysis](analyses/outcomes/) compares verdicts, execution and response times across the 116 saved runs. Both scripts regenerate their CSV files in place. The final Git command prints nothing when the files match.

[`verify_threshold.py`](verify_threshold.py) checks that the site's placements stay the same across all 10,001 thresholds from 20,000 to 30,000 ms in 1 ms steps. At each threshold, it tests synthetic deadlines 1 ms below, exactly at and 1 ms above the threshold and checks that the rule rejects inconsistent placements.

## Contents

| Path | Content |
|---|---|
| [docs/reqai-authority-requirements.md](docs/reqai-authority-requirements.md) | The 24 authority requirements of Table 1 with their trace links |
| [supplement/catalogue/](supplement/catalogue/) | Eight-field record for each requirement and its test traces ([CSV](supplement/catalogue/catalogue.csv), `index.html` for offline search) |
| [governance/reqai/reqai.rego](governance/reqai/reqai.rego) | Policy |
| [sites/reqai-substation.toml](sites/reqai-substation.toml) | Site configuration with deadlines, threshold and timeouts |
| [agents/](agents/), [coordination/](coordination/) | Signer, dispatch, site engine client, ledger application and tests |
| [evidence/paper/](evidence/paper/) | Inputs for the reported results, pinned in [SHA256SUMS](evidence/paper/SHA256SUMS) |
| [evidence/ws18/](evidence/ws18/) | Archived inputs for the initial comparison and replay |
| [figures/make_figures.py](figures/make_figures.py) | Figures 1 and 2 |

## Evidence by research question

| Question | Result | Evidence |
|---|---|---|
| RQ1. What specification defects does tracing the extended authority requirements to tests reveal? | Of 58 cases, 52 had expectations and 42 verdicts matched. The 58 cases and nine controls match the resolved expectations. C55 led to AR-25. | [Initial comparison](evidence/ws18/r2/conformance/conformance.json), [cases](evidence/paper/cases.json), [resolved expectations](evidence/paper/expected.json), [outcomes](evidence/paper/conformance-final.json) |
| | 49 component tests, 3,000 site inputs, 1,500 ledger vectors, three valid and 13 invalid configurations, 296 of 296 replayed outcomes. | [Test log](evidence/paper/local-checks.txt), [ledger vectors](coordination/cometbft_daaisa/testdata/reqai_vectors.json), [configuration checks](evidence/paper/placement-final.json), [replay](evidence/paper/replay/) |
| | 11 authorization entries among 16 audit records. | [Audit readback](evidence/paper/readback-plant_verified.json), [co-simulation](evidence/paper/cosimulation.json) |
| RQ2. To what extent does deadline-aware placement preserve the authority rule under the tested faults? | With a site engine that allowed every proposal, dispatch executed 150 of 186 forbidden proposals under single-engine placement and 78 under deadline-aware placement. The signer denied 144 of 144 reintegration requests without approval. | 33 cloud cells with 9,900 requests in the [Oracle records](evidence/paper/oracle/results/), [Table 2 groups](evidence/paper/table2.json), [approval runs](evidence/paper/observations.csv) |
| RQ3. Under which fault and load conditions does each enforcement path meet its stated deadlines? | 23 of 26 deadline-aware cells met the 16 ms isolation deadline at p99. On a dedicated host, all 13 runs met it and seven of 13,000 responses exceeded 16 ms. | Same cloud cells, [dedicated runs](evidence/paper/observations.csv) |

The measured interval runs from the authorization request to the signer or dispatch response. For a sorted sample of length N, p99 is the value at zero-based index `round(0.99 * (N - 1))`. Table 2 pools the three runs of a cell. The dedicated runs are computed per run.

The [run manifest](evidence/paper/oracle/runs.csv) indexes 116 runs on the same implementation. The 33 standard cells cover 9,900 requests. The dedicated host adds 13,000 requests and the four approval conditions add 144. The local replay compares verdict and execution for eight requests per condition. Use the records in `evidence/paper` for the paper's results.

The site allows 1 s for its engine, 15 s for commitment and 2 s for each of two validator reads. The signer and dispatch share a 20 s expiry from the authorization request for ledger actions. Across 75 executed ledger actions with seven fault-free validators, p99 was 2,941.415 ms. Three times that value was 8,824.245 ms (AR-21).

## Run the implementation

Use Python 3.11, OPA 1.18.1 and the CometBFT 0.38.12 application and fault binaries ([build instructions](coordination/cometbft_daaisa/build.sh)). The tests create local validators and keys, so use a disposable working directory.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
pip install requests cryptography pytest
export DAAISA_OPA_BIN=/absolute/path/to/opa
export DAAISA_COMETBFT_BIN=/absolute/path/to/cometbft
export DAAISA_COMETBFT_FAULTS_BIN=/absolute/path/to/cometbft-faults
python -m pytest -o addopts="" -q agents/core/test_reqai.py -rs
python scripts/reqai/ledger_vectors.py --check
python -m scripts.reqai.paired
python -m scripts.reqai.boundary_check
python -m scripts.reqai.check_ar07 > ar07-live.csv
diff -u evidence/paper/ar07.csv ar07-live.csv
python -m agents.evaluation.e16_conformance conformance --cases evidence/paper/cases.json --expected evidence/paper/expected.json --out cases-live.json
python -m agents.evaluation.e16_conformance placement --out placement-live.json
python scripts/reqai/r3_regression.py --out replay-live
```

The local tests for AR-04, AR-09, AR-14, AR-15, AR-17 and AR-23 are described in [supplement/README.md](supplement/README.md). The [co-simulation driver](agents/evaluation/e16_cosim.py) needs the full plant environment, so the checker reads its saved output. The recording interface captures a dispatched command and gives no evidence of physical isolation.

To draw the figures, install matplotlib and run `python figures/make_figures.py`. For the manuscript rendering, use Matplotlib 3.9.4 for Figure 1 (`fig_model()`) and 3.11.0 for Figure 2 (`fig_paths()`). From the figures directory, run `python -c "import make_figures as f; f.fig_paths()"` in the corresponding environment, substituting `fig_model()` for Figure 1.

## Licence

MIT, see [LICENSE](LICENSE).
