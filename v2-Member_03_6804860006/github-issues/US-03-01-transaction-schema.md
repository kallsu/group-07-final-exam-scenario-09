**Title:** `[S09][US-03] Create oil transaction and opening-balance persistence`

**Parent User Story:** `US-03` — create this as a direct sub-issue of the parent Issue. Replace the parent placeholder after the parent has been created.

**Assigned member:** Thein Htet Aung (`6804860006`)  
**Personal branch:** `TheinHtetAung-6804860006` — use the same personal branch for all issues assigned to you; do not create a separate branch for this child issue.
**Acceptance mapping:** S09-C05 to C07; S09-G01 to G03

## Operation to implement

Create run-scoped transactions with transaction_id, source event ID, tank ID, kind, volume, status and timestamp. Seed TANK-01 opening balance 500 L. Retain all baseline Lesson 11 tables.

## Exact paths

- `database/s09.sql`
- `s09/repository.py`

## Dependencies

Shared data dictionary approved.

## Definition of done

- [ ] Run migration on a clean database.
- [ ] Insert/read a synthetic receipt and dispatch; verify primary keys and positive-volume constraints.
- [ ] Code is committed on the assigned member's personal branch and included in a PR to `main`.
- [ ] PR references this child issue and the parent User Story.
- [ ] Tests and evidence are actual observations; no fake screenshots/timings/costs.
- [ ] Shared contract changes were agreed with the group before merge.
