Authority requirements | ../../docs/reqai-authority-requirements.md

Table 1 supplies the statements, sources and check codes. I reconstructed the acceptance criteria and remaining fields from the site configuration, policy, tests and paper. The fault assumption records trusted components and the faults to examine. A candidate dependency states what the path relies on. The observations report the outcomes. Only the owner can make a stronger fault tolerance goal binding. AR-24 identifies the baselines.

O denotes site operating and audit rules, R asset ratings, D the IETF draft, M1 a wrong verdict and M2 a late or missing verdict. G denotes the policy grid, T component checks, P proposal cases, F local or cloud fault injection (local only for AR-07), L latency, C startup, S static inspection and A audit readback.

A tier describes authority. A verdict answers one proposal. A guard may deny an advisory request. Component requirements inherit the action tier where relevant. Check codes reproduce Table 1. The links include supplementary evidence. A blank proposal list means the 67-case suite does not label a case with this identifier. C38 and C41 each trace to two rules.

Supported means the cited checks support the stated scope. A fault conflict describes an observed failure under injection. A coverage gap or partial evidence identifies an untested branch or a narrower test. A scope check calls for wording or applicability review. AR-20 distinguishes the standard cells that missed p99 from the dedicated runs that met it.

Open index.html offline. GitHub links point to the source snapshot. records.json contains eight fields per record. traces.json and references.csv map identifiers to tests and evidence. catalogue.csv combines both.

proposal-cases.csv contains the 67 archived cases. fault-cells.csv splits 33 cells into eight workload labels per cell. The primary rule identifies the probe. AR-15 to AR-22 apply across probes. Do not average p99 values. isolation-runs.csv uses the package percentile calculation separately for each dedicated run. The verifier checks archived observations. The local component run uses existing Mac binaries. See followup.txt for the new checks and rebuild instructions. See the package README for rebuild instructions.