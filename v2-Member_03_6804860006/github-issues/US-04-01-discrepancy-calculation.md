**Title:** `[S09][US-04] Implement volume-difference calculation and threshold rule`

**Parent User Story:** `US-04` — create this as a direct sub-issue of the parent Issue. Replace the parent placeholder after the parent has been created.

**Assigned member:** Thein Htet Aung (`6804860006`)  
**Personal branch:** `TheinHtetAung-6804860006` — use the same personal branch for all issues assigned to you; do not create a separate branch for this child issue.
**Acceptance mapping:** S09-C08; S09-X08

## Operation to implement

Implement and test the discrepancy service operation that compares registered and metered volumes, calculates the absolute difference and determines whether it exceeds the supplied threshold.

## Exact paths

- `s09/service.py`
- `tests/test_s09_service.py`

## Cross-owner handoffs

- Sai owns `s09/rules.py`, the shared pure-rule module. Use its agreed threshold calculation or coordinate any contract change with Sai; do not edit that file from this branch.

## Dependencies

US-03 transaction model and threshold semantics agreed.

## Definition of done

- [ ] For registered100, metered90, threshold5, difference10 alert=true.
- [ ] For difference exactly5 with threshold5, alert=false.
- [ ] Reject negative/non-finite input.
- [ ] Code is committed on the assigned member's personal branch and included in a PR to `main`.
- [ ] PR references this child issue and the parent User Story.
- [ ] Tests and evidence are actual observations; no fake screenshots/timings/costs.
- [ ] Shared contract changes were agreed with the group before merge.
