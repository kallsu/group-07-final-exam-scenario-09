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
| Execution date | Pending |
| Tested Git commit | Pending |
| Operator identifier | Pending |
| Stopwatch method | Pending |
| Trial order | Pending |
| Manual elapsed time (s) | null |
| Manual observed answer | Pending |
| Prototype elapsed time (s) | null |
| Prototype observed answer | Pending |
| Difference (s) | null |
| Evidence paths | Pending |
| Reviewer | Pending |
| Final status | NOT RUN |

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

## Schema Limitation

The scenario requirements specify null elapsed times before execution. However, the current cost-benefit schema requires numeric baseline, prototype and difference fields.

The existing evidence/cost-benefit.yml uses explicitly labelled zero placeholders for schema compatibility.

These placeholders are not measured results and must be replaced after actual execution.

The original schema is preserved.

## Current Status

NOT RUN.

The experiment procedure is prepared, but actual prototype timing requires the integrated Scenario 09 transaction and dashboard implementation.

No measured performance improvement, annual savings or financial payback is claimed.

## References

- SCENARIO.md
- fixtures/scenario-cases.yml
- AI-EVIDENCE.md
- template/cost-benefit.schema.yml
- evidence/cost-benefit.yml
- integration/TEST_PLAN.md