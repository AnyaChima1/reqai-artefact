# Field omission and candidate placement

Run `python3.11 -B analyses/field-omission/check.py` from the repository root. The script reads the [catalogue](../../supplement/catalogue/) and site configuration and regenerates four CSV files.

* matrix.csv lists the 24 original records with their evidence and review annotations.
* projections.csv contains 72 single-field omissions and 24 joint omissions. Blank fields denote omissions.
* tier.csv joins archived conformance cases to the configured path for their action class. A configured path does not imply a call to validators on an early refusal.
* startup.csv records six in-memory mutations that failed the configuration check. Each drops one mandatory value while leaving the other intact.

The unit is one catalogue row. Shared class values recur. These rows are not independent experimental replications. The deadline count asks whether the numerical response limit remains explicit in the same record. It does not count a repeat interval or approval lifetime, and retaining 16 ms does not in itself retain p99. The original catalogue describes the evaluated site retrospectively. Other records, the manuscript, configuration and linked tests can supply information missing from one record.

The check projects fields and counts applicable numerical limits. Human-readable fault context and response classifications come from review of the record and traces. The script does not infer general semantic necessity. The timed group includes supporting rules. The guards, exclusions, configuration constraints and audit record do not have their own operational response deadline. AR-24 denotes the baselines. AR-25 is in the catalogue.

In AR-18 and AR-19 the statements retain the fault criteria. AR-21 retains the fault-free calibration condition. A common signer, dispatch and key assumption appears across the catalogue. The owner must distinguish desired fault tolerance from dependencies of the candidate. AR-22 retains the escalation rule even after response omission. A 16 ms p99 target and a 1 s per-attempt timeout govern different events. The archived latency measurement ends at the response and does not establish exactly when execution started.
