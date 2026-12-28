# Verdicts, execution and response times

Run `python3.11 -B analyses/outcomes/analyse.py` from the repository root. The script reads the [archived runs](../../evidence/paper/oracle/results/) and regenerates [outcomes.csv](outcomes.csv) and [beyond.csv](beyond.csv). The first groups 23,044 requests by condition, run, proposal and outcome. The second isolates the ledger requests with one more faulty validator than the assumed bound. Counts describe scripted requests, including repetitions.

* Under the permissive engine, both placements executed all 114 allowed proposals per cell. Forbidden executions fell from 150 of 186 to 78 of 186. Dispatch blocked all 36 protection changes in each cell despite allow verdicts.
* The deadline-aware cell had 117 isolation responses. Its p99 was 13.207 ms using zero-based index `round(0.99 * (N - 1))` on sorted latencies. Of 78 forbidden isolations that executed, 77 received responses within 16 ms. The timer ends at the response and cannot establish the time of physical actuation.
* Beyond the assumed validator fault bound, 576 forbidden proposals yielded 144 committed denials, 72 committed escalations and 360 escalations without quorum. Another 372 allowed proposals escalated without quorum. A blank committed field means the harness recorded no committed verdict. The reason field distinguishes missing quorum from requests outside ledger enforcement.
* The two cells with a silent or slow engine yielded 600 escalations without execution. In the separate 13 dedicated runs, seven responses exceeded 16 ms and all seven requests executed.
