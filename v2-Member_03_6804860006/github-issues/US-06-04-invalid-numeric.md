**Title:** `[S09][US-06] Reject non-numeric telemetry with a safe reason`

**Parent User Story:** `US-06` — create this as a direct sub-issue of the parent Issue. Replace the parent placeholder after the parent has been created.

**Assigned member:** Thein Htet Aung (`6804860006`)  
**Personal branch:** `TheinHtetAung-6804860006` — use the same personal branch for all issues assigned to you; do not create a separate branch for this child issue.
**Acceptance mapping:** S09-C25; F-03

## Operation to implement

Lead the F-03 typed-data verification: ensure the S09 SQL model uses numeric typed columns and test that invalid numeric telemetry is rejected before raw/typed persistence, with a safe rejection reason and a fresh event ID for any corrected retry.

## Exact paths

- `database/s09.sql`
- `tests/test_s09_schema_contract.py`

## Cross-owner handoffs

- Sai owns the shared numeric message contract in `s09/contracts.py`; Zay owns MQTT rejection/trace handling in `s09/ingestor.py`. Coordinate with them and do not edit their files from this branch.

## Dependencies

US-06 child 01; shared metric schema.

## Definition of done

- [ ] Run F-03 / S09-C25 with value `bad`.
- [ ] No raw/typed row; rejection reason safe; corrected retry uses a new event ID.
- [ ] Code is committed on the assigned member's personal branch and included in a PR to `main`.
- [ ] PR references this child issue and the parent User Story.
- [ ] Tests and evidence are actual observations; no fake screenshots/timings/costs.
- [ ] Shared contract changes were agreed with the group before merge.
