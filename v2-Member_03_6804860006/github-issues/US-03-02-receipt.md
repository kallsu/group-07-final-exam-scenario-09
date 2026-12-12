**Title:** `[S09][US-03] Implement receipt registration`

**Parent User Story:** `US-03` — create this as a direct sub-issue of the parent Issue. Replace the parent placeholder after the parent has been created.

**Assigned member:** Thein Htet Aung (`6804860006`)  
**Personal branch:** `TheinHtetAung-6804860006` — use the same personal branch for all issues assigned to you; do not create a separate branch for this child issue.
**Acceptance mapping:** S09-C05; S09-X05

## Operation to implement

Implement an idempotent receipt operation storing transaction ID, volume and source event ID. Receipt TX-RECEIPT-01 must be 100 L.

## Exact paths

- `s09/service.py`
- `s09/repository.py`
- `database/s09.sql`

## Dependencies

US-03 child 01; Aung API route calls service.

## Definition of done

- [ ] POST receipt through API with operator token.
- [ ] Query SQL and browser: TX-RECEIPT-01 is receipt 100 L, source event ID is shown, status registered.
- [ ] Code is committed on the assigned member's personal branch and included in a PR to `main`.
- [ ] PR references this child issue and the parent User Story.
- [ ] Tests and evidence are actual observations; no fake screenshots/timings/costs.
- [ ] Shared contract changes were agreed with the group before merge.
