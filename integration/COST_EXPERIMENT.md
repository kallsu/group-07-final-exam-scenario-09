# Scenario 09 — Cost-Benefit Experiment Procedure

## Author

- Name: Phone Myat Htut
- Student ID: 6704864004
- Group: 07
- Workstream: W6 — Reproducibility and Cost
- Requirement: S09-R30
- Acceptance case: S09-C30

## Objective

Compare the elapsed time required for an oil distribution operator to identify a transfer discrepancy using manual lookup and the implemented IoT prototype.

## Fixed Synthetic Task

TANK-01 registered dispatch TX-01 is 100 L, metered dispatch is 90 L, and the discrepancy threshold is 5 L.

Correct answer: TX-01 has a 10 L discrepancy alert.

## Experimental Controls

Both trials must use:

- The same operator.
- The same synthetic transaction.
- The same task presentation.
- The same stopwatch.
- The same start and stop conditions.
- Comparable access to the required transaction information.

Installation, Docker startup and unrelated troubleshooting are excluded from the measured lookup time.

Record the trial order and acknowledge any learning effect caused by repeating the same task.

## Manual Baseline Procedure

1. Prepare the synthetic manual transaction records.
2. Ensure the operator has not started the lookup.
3. Present the fixed task and start the stopwatch.
4. Allow the operator to inspect the records and calculate the discrepancy.
5. Stop the stopwatch when the correct answer is provided.
6. Record the elapsed time in seconds.
7. Preserve the observed answer and timing evidence.

## Prototype Procedure

1. Start the integrated Scenario 09 application.
2. Verify that the TX-01 synthetic transaction is available.
3. Confirm that the dashboard displays the relevant transaction information.
4. Return the application to its documented starting view.
5. Present the identical task and start the same stopwatch.
6. Allow the same operator to locate and identify the discrepancy.
7. Stop the stopwatch when the correct answer is provided.
8. Record the elapsed time in seconds.
9. Preserve the observed answer, timing evidence and dashboard screenshot.

## Calculation

Difference in seconds = prototype elapsed time - baseline elapsed time.

Interpretation:

- Negative difference: prototype was faster.
- Positive difference: prototype was slower.
- Zero difference: equal measured elapsed time.

Report the observed result regardless of whether the prototype demonstrates an improvement.

## Measurement Record

| Field | Value |
|---|---|
| Execution date | 2026-12-13 |
| Tested Git commit | 0616f29f6885af8420536c598508d636345d37e9 (local candidate; not merged to main) |
| Operator identifier | Phone Myat Htut (user-reported) |
| Stopwatch method | Same browser-based stopwatch for both; full task from presentation to correct answer (user-reported) |
| Trial order | Pending confirmation |
| Manual elapsed time (s) | 0.4 |
| Manual observed answer | TX-01 has a 10 L discrepancy alert (user-reported) |
| Prototype elapsed time (s) | 0.6 |
| Prototype observed answer | TX-01 has a 10 L discrepancy alert |
| Difference (s) | +0.2 (prototype slower) |
| Evidence paths | Prototype result screenshot shared in chat; stopwatch/manual timing evidence not yet added to repository |
| Reviewer | Pending |
| Final status | User-reported measurements recorded; supporting timing evidence and trial order pending |

## Financial Assessment

Record actual development effort and any supported setup, hardware, hosting or operating costs.

Annual benefit requires supported task frequency and labour-cost inputs.

Annual net benefit = annual benefit - annual operating cost.

Simple payback = one-time cost / positive annual net benefit.

Do not calculate unsupported annual projections.

Until sufficient sourced inputs are available, annual benefit, annual net benefit and simple payback remain null.

## Evidence Requirements

- Manual transaction records.
- Actual stopwatch measurements.
- Observed answers for both trials.
- Prototype dashboard screenshot.
- Tested Git commit hash.
- Calculation verification.
- Cost sources, where applicable.
- Reviewer and review findings.

## Evidence Status

The current cost-benefit schema permits null elapsed times before execution. The values above are the operator's reported full-task measurements, not the earlier preliminary pre-integration timings. The shared dashboard screenshot confirms the prototype alert but does not independently verify either stopwatch value. Add the stopwatch/manual evidence and trial order before treating the results as independently verified.

## Current Status

Phone Myat Htut reported a 0.4 s manual baseline and 0.6 s prototype time on the local candidate commit listed above. The observed difference is +0.2 s, so the prototype was slower in these reported trials. The candidate is not yet merged to main, and stopwatch evidence and trial order remain pending. No annual savings or financial payback is claimed.

## References

- SCENARIO.md
- fixtures/scenario-cases.yml
- AI-EVIDENCE.md
- template/cost-benefit.schema.yml
- evidence/cost-benefit.yml
- integration/TEST_PLAN.md