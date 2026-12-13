# Thein Htet Aung — 6804860006

**Personal branch:** `TheinHtetAung-6804860006`
**Primary role:** W3 Processing/SQL; US-03 lead; US-04 calculation/storage; F-03 validation/storage lead

## Important: branch model

Use one personal branch for every child issue assigned to you. Do not create one branch per User Story, do not use another member branch, and do not commit directly to `main`. The commands below are for creating a new branch; if it already exists, switch to the existing branch instead. Repository history records that PR #5 was merged; the issue checklist in this historical bundle is not a current status report.

```bash
git switch main
git pull origin main
git switch -c TheinHtetAung-6804860006
git push -u origin TheinHtetAung-6804860006
```

## Owned code files

The following files are included as a historical snapshot at their repository-relative paths. They differ from the current repository versions; use the current versions and do not overwrite them with this bundle without reviewing the differences and agreeing with the team.

- `database/s09.sql`
- `s09/repository.py`
- `s09/service.py`
- `tests/test_s09_schema_contract.py`
- `tests/test_s09_service.py`

## Shared dependency files (reference only)

- `s09/__init__.py` — agree changes with its owner; read-only copy is in `_shared_reference/s09/__init__.py`.
- `s09/contracts.py` — agree changes with its owner; read-only copy is in `_shared_reference/s09/contracts.py`.
- `s09/rules.py` — agree changes with its owner; read-only copy is in `_shared_reference/s09/rules.py`.
- `s09/ingestor.py` — agree changes with its owner; read-only copy is in `_shared_reference/s09/ingestor.py`.
- `s09/requirements.txt` — agree changes with its owner; read-only copy is in `_shared_reference/s09/requirements.txt`.
- `s09/Dockerfile` — agree changes with its owner; read-only copy is in `_shared_reference/s09/Dockerfile`.
- `shared/API_AND_MQTT_CONTRACT.md` — agree changes with its owner; read-only copy is in `_shared_reference/shared/API_AND_MQTT_CONTRACT.md`.
- `fixtures/scenario-cases.yml` — agree changes with its owner; read-only copy is in `_shared_reference/fixtures/scenario-cases.yml`.

## GitHub child issues to create/own

- `US-03-01-transaction-schema.md`
- `US-03-02-receipt.md`
- `US-03-03-balance.md`
- `US-04-01-discrepancy-calculation.md`
- `US-06-04-invalid-numeric.md`

## Exact test commands

Run from the repository root:

```bash
python -m pip install -r s09/requirements.txt
python -m compileall -q s09 tests
python -m unittest discover -s tests -p 'test_s09_*.py'
node --test tests/test_s09_frontend.mjs
```

For the browser demonstration, use [Thein's demonstration guide](../member-demonstration-guides/03-thein-htet-aung.md) and the [team guide](../BROWSER-DEMONSTRATION-GUIDE.md). The scenario and case matrix are in [SCENARIO.md](../SCENARIO.md) and [fixtures/scenario-cases.yml](../fixtures/scenario-cases.yml). Include actual observer, SQL, API and browser observations in the PR. Unit tests do not replace the Docker/public-MQTT integration run.

## Pull request rule

Open a PR from your personal branch to `main`. Reference every parent/child issue you completed (use actual GitHub issue numbers after creating them). Report files changed, tests actually run, expected vs observed results and remaining blockers. Request one member review. Merge only after CI is green.
