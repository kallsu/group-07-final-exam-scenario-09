**Title:** `[S09][US-03] Implement locked tank-balance calculation`

**Parent User Story:** `US-03` — create this as a direct sub-issue of the parent Issue. Replace the parent placeholder after the parent has been created.

**Assigned member:** Thein Htet Aung (`6804860006`)  
**Personal branch:** `TheinHtetAung-6804860006` — use the same personal branch for all issues assigned to you; do not create a separate branch for this child issue.
**Acceptance mapping:** S09-C06; S09-X06

## Operation to implement

Calculate opening volume plus receipts minus dispatches for the run/tank. Lock the tank row during dispatch validation to prevent concurrent dispatches from overspending the same balance.

## Exact paths

- `s09/repository.py`
- `s09/service.py`

## Dependencies

US-03 children 01–02.

## Definition of done

- [ ] Use opening500 + receipt100 - dispatch50 and verify exactly550 L.
- [ ] Attempt dispatch greater than available balance and verify no transaction is saved.
- [ ] Code is committed on the assigned member's personal branch and included in a PR to `main`.
- [ ] PR references this child issue and the parent User Story.
- [ ] Tests and evidence are actual observations; no fake screenshots/timings/costs.
- [ ] Shared contract changes were agreed with the group before merge.
