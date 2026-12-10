# Thein Htet Aung — 6804860006

**Personal branch:** `TheinHtetAung-6804860006`
**Primary role:** W3 Processing/SQL; US-03 lead; US-04 calculation/storage; F-03 validation/storage lead

## Important: branch model

Create this one personal branch from the current `main`. Use it for every child issue assigned to you. Do not create one branch per User Story, do not use another member branch, and do not commit directly to `main`.

```bash
git switch main
git pull origin main
git switch -c TheinHtetAung-6804860006
git push -u origin TheinHtetAung-6804860006
```

## Owned code files

The following files are included in this bundle at their exact repository-relative paths. Copy them into the same locations in your personal branch after the team agrees to use this implementation version. Do not copy the read-only dependencies over another member’s changes.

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

Run from the repository root after copying code:

```bash
python -m pip install -r s09/requirements.txt
python -m compileall -q s09 tests
python -m unittest discover -s tests -p 'test_s09_*.py'
node --test tests/test_s09_frontend.mjs
```

Then run the acceptance cases listed in `member-guides/Member_03_6804860006.md` and the full matrix in `TESTING.md`. Include actual observer, SQL, API and browser observations in the PR. Unit tests do not replace the Docker/public-MQTT integration run.

## Pull request rule

Open a PR from your personal branch to `main`. Reference every parent/child issue you completed (use actual GitHub issue numbers after creating them). Report files changed, tests actually run, expected vs observed results and remaining blockers. Request one member review. Merge only after CI is green.
