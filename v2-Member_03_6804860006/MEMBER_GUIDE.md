# Member 03 — Thein Htet Aung (6804860006)

**Branch:** `TheinHtetAung-6804860006`  
**Workstream:** W3 — Processing and SQL  
**Primary scope:** US-03 (lead), US-04 calculation/storage support; F-03 lead

## Files to create or update

- `database/s09.sql`
- `s09/repository.py`
- `s09/service.py`
- `tests/test_s09_schema_contract.py`
- `tests/test_s09_service.py`

## Implementation order

1. Create additive S09 tables in `database/s09.sql`. Retain the Lesson 11 schema. Use TEXT event IDs to match the published S09 fixture IDs.
2. Create/seed synthetic TANK-01 with opening volume 500 L and capacity suitable for the fixtures. Add raw events, typed telemetry, ingestion traces, transactions, discrepancies, command results and opt-in fault-injection tables.
3. Implement `S09Repository` with parameterised SQL, run-scoped queries, raw/typed writes, trace records, transaction registration, locked balance calculation, discrepancy storage and command-state updates.
4. Use the shared `tank_balance()` and `discrepancy()` helpers in `s09/rules.py` (owned by Sai) rather than editing that shared file. Implement the repository/service formula and validation: opening + receipts - dispatches; reject dispatch above available volume. Use a tank-row lock to serialize concurrent dispatch checks.
5. Implement transaction records with source event ID and status so the UI/SQL can trace the same fixture event. Keep idempotent transaction IDs.
6. Implement discrepancy persistence using absolute volume difference; alert only when difference > threshold, not equal to it.
7. Implement F-02 raw-first/typed-second persistence; consume the injected failure separately so it is one-shot. Do not silently replay the failed ID.

## Required tests

- [ ] `python -m unittest discover -s tests -p "test_s09_schema_contract.py"`
- [ ] `python -m unittest discover -s tests -p "test_s09_service.py"`
- [ ] S09-C05: TX-RECEIPT-01 stored as receipt 100 L with event ID/status.
- [ ] S09-C06: opening500 + receipt100 - dispatch50 = 550 L, SQL result and API agree.
- [ ] S09-C07: TX-DISPATCH-01 records dispatch50 L; reject non-operator API request and over-balance dispatch.
- [ ] S09-C08: TX-01 registered100/metered90/threshold5 produces difference10 and alert true; also test difference exactly5 produces no alert.
- [ ] Support Zay’s F-02/F-03 SQL assertions and ensure raw/typed lookups use the same event ID.

## Handoffs

Aung calls `S09Service` and the repository through the API routes. Zay calls `save_telemetry` and `record_trace`. Phone uses `reset_run` and read-only SQL queries. Changes to table/column names must be agreed with the whole team.

## Branch and PR rules

- Create only your personal branch from the latest `main`; do not create a branch for each User Story and do not commit directly to `main`.
- Your branch can contain multiple child issues that you own. Reference every relevant child issue in your PR.
- Before opening a PR, fetch and rebase on the latest `origin/main`, rerun your tests and push.
- Ask the reviewer before changing shared database/API/MQTT contracts.
- Do not claim tests passed until you have run them. Attach actual logs, SQL output, observer capture or browser evidence where applicable.
