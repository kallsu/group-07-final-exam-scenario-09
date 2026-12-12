# Scenario 09 — Failure and Recovery Runbook

## 1. Author and Scope

- Author: Phone Myat Htut
- Student ID: 6704864004
- Group: 07
- Workstream: W5 — Failure and Recovery
- Scenario: 09 — Oil Tank Storage and Transfer Monitoring

This runbook defines repeatable procedures for injecting, diagnosing and recovering from the four required failure scenarios.

All procedures use synthetic data in a controlled development environment.

## 2. Failure Responsibility Matrix

| Failure ID | Acceptance case | Failure type | Responsible member |
|---|---|---|---|
| F-01 | S09-C23 | Duplicate MQTT delivery | Sai |
| F-02 | S09-C24 | Database write failure | Zay |
| F-03 | S09-C25 | Invalid telemetry | Thein |
| F-04 | S09-C26 | Database read outage | Aung |

Phone coordinates integration, evidence collection, recovery verification and repeatable execution.

## 3. Common Preparation

Before executing any failure case:

1. Record the tested Git commit hash.
2. Confirm that the required Scenario 09 components are integrated.
3. Confirm that Docker services are running.
4. Generate a unique run ID.
5. Restore the documented synthetic seed state.
6. Verify that the relevant event IDs are absent from raw and SQL storage.
7. Start the independent MQTT observer.
8. Confirm that all required MQTT subscriptions are acknowledged.
9. Record the initial service status.
10. Prepare the relevant read-only SQL queries and API inspection tools.

Useful preparation commands:

```powershell
git rev-parse HEAD
docker compose ps
$runId = "g07-s09-" + (Get-Date -Format "yyyyMMdd-HHmmss")
py -u integration/mqtt_observer.py --run-id $runId
```

The required external broker is test.mosquitto.org:1883.

Local broker testing is permitted for diagnostic purposes but does not replace formal external broker verification without approval.

## 4. F-01 — Duplicate MQTT Delivery

### Reference

- Acceptance case: S09-C23
- Fixture: S09-X23
- Base event ID: s09-failure-01

### Objective

Verify that repeated delivery of the same event does not create duplicate database records or duplicate processing effects.

### Failure Injection

1. Prepare the scoped synthetic tank-level event.
2. Verify that its event ID is absent from raw and SQL storage.
3. Publish the event through the agreed simulator interface.
4. Publish the identical event again using the same event ID.
5. Capture both deliveries using the independent MQTT observer.

### Diagnosis

- Inspect MQTT observations for repeated delivery.
- Query raw storage by event ID.
- Query processed SQL storage by source event ID.
- Inspect duplicate detection logs.
- Check service status and API response.
- Verify that the duplicate does not repeat the business effect.

### Expected Result

- Exactly one raw record.
- Exactly one processed SQL record.
- Duplicate delivery is recorded.
- No duplicate processing effect.
- Services remain operational.

### Recovery and Rerun

1. Restore the normal service and write path if necessary.
2. Perform a post-recovery event-ID query.
3. Save all evidence.
4. Clear only the scoped synthetic run.
5. Restore the documented seed state.
6. Verify event-ID absence.
7. Repeat the same fixture and compare results.

### Required Evidence

- MQTT observations of both deliveries.
- Raw and SQL query results.
- Duplicate detection log.
- Service status.
- Safe API response.
- Post-recovery query.
- Rerun result.

Current status: NOT RUN.

## 5. F-02 — Database Write Failure

### Reference

- Acceptance case: S09-C24
- Fixture: S09-X24
- Base failed event ID: s09-failure-02
- Base fresh event ID: s09-failure-02-fresh

### Objective

Verify that a controlled SQL write failure preserves the accepted raw event and that database writes function correctly after restoration.

### Failure Injection

1. Verify that both failed and fresh event IDs are absent from raw and SQL storage.
2. Enable the documented single-event SQL write failure mechanism.
3. Publish the failed synthetic event.
4. Capture the MQTT event.
5. Inspect the raw record.
6. Inspect the SQL write error.
7. Query processed SQL storage for the failed event.

### Expected Result During Failure

- The MQTT event is observed.
- The accepted raw record exists.
- No processed SQL row exists for the failed event.
- The write error is recorded.

### Recovery

1. Disable the injected write failure.
2. Restore normal database writes.
3. Query the original failed event again.
4. Record whether the failed event remains missed or has been explicitly recovered.
5. Publish a fresh event using the distinct fresh event ID.
6. Query raw and processed SQL storage for the fresh event.

### Expected Result After Recovery

- The fresh event has exactly one raw record.
- The fresh event has exactly one processed SQL record.
- The original failed event remains classified as missed unless an explicit documented replay succeeds.

Successful processing of the fresh event proves that the write path has recovered. It does not prove that the original failed event was recovered.

No automatic replay is assumed.

### Required Evidence

- MQTT observations for failed and fresh events.
- Raw and SQL queries for both event IDs.
- Injected SQL write error.
- Restoration action.
- Explicit replay command and result, if applicable.
- Failed-event classification.
- Fresh-event verification.
- Clean rerun result.

Current status: NOT RUN.

## 6. F-03 — Invalid Telemetry

### Reference

- Acceptance case: S09-C25
- Fixture: S09-X25
- Base event ID: s09-failure-03

### Objective

Verify that an invalid numeric field is rejected before creating raw or processed SQL records.

### Fixture Clarification

The original X25 fixture contains the valid numeric value 900, although the acceptance case requires an invalid numeric field.

Preserve the original fixture.

Use a separately documented derived invalid input after agreement with the responsible team member. A non-numeric string is a proposed invalid input.

### Failure Injection

1. Verify that the scoped invalid event ID is absent from storage.
2. Prepare the agreed invalid numeric payload.
3. Publish the invalid event.
4. Capture the MQTT observation.
5. Inspect the validation rejection reason.
6. Query raw and processed SQL storage.

### Expected Result

- Invalid telemetry is rejected with a reason.
- No raw record exists for the invalid event.
- No processed SQL record exists for the invalid event.
- Services remain operational.
- API responses remain safe.

### Recovery and Rerun

1. Verify that the normal service and write path remain available.
2. Perform a post-recovery query for the invalid event.
3. Optionally publish a valid event using a separate event ID as a recovery control.
4. Save the collected evidence.
5. Clear only the scoped synthetic run.
6. Restore the seed state.
7. Repeat the agreed invalid fixture.

### Required Evidence

- Original and derived fixture references.
- MQTT observation.
- Validation rejection reason.
- Raw and SQL query results.
- Service status.
- Safe API response.
- Post-recovery query.
- Rerun result.

Current status: NOT RUN.

## 7. F-04 — Database Read Outage

### Reference

- Acceptance case: S09-C26
- Fixture: S09-X26
- Base event ID: s09-failure-04

### Objective

Verify that a database read failure produces a safe HTTP 503 response and that the same stored event becomes readable after recovery.

### Preparation

1. Verify that the scoped event ID is initially absent.
2. Publish the valid synthetic event.
3. Capture the MQTT observation.
4. Confirm that the event exists in raw and processed SQL storage.
5. Verify that the API can retrieve the event before failure.

### Failure Injection

1. Activate the documented SQL read failure mechanism or approved service interruption.
2. Request the same event through the API.
3. Record the HTTP response status and response body.
4. Record the affected service status.

### Expected Result During Failure

- HTTP status 503.
- Safe error response.
- No exposed credentials, internal SQL details or stack traces.

### Recovery

1. Disable the read failure mechanism or restart the affected service.
2. Wait until the required service is ready.
3. Request the same event through the API again.
4. Query the processed SQL record.
5. Verify that the original event is readable without republishing it.

### Expected Result After Recovery

- The original event is readable.
- The source event ID remains unchanged.
- The stored value, unit and status remain consistent.
- Normal API operation is restored.

### Required Evidence

- Independent MQTT observation.
- Initial raw and SQL query results.
- API response before failure.
- HTTP 503 response during failure.
- Service status.
- Restoration action.
- API response after recovery.
- Post-recovery SQL query.
- Clean rerun result.

Current status: NOT RUN.

## 8. Evidence Recording Template

Complete the following fields for each actual failure test:

| Field | Recorded value |
|---|---|
| Failure ID | Pending |
| Acceptance case | Pending |
| Fixture ID | Pending |
| Run ID | Pending |
| Git commit hash | Pending |
| Execution timestamp | Pending |
| Responsible member | Pending |
| Broker and port | Pending |
| Event IDs | Pending |
| Initial service status | Pending |
| Failure injection command | Pending |
| Expected result | Pending |
| Observed result | Pending |
| Diagnosis | Pending |
| Recovery action | Pending |
| Post-recovery result | Pending |
| Evidence file paths | Pending |
| Rerun result | Pending |
| Final status | NOT RUN |

Allowed final statuses:

- PASS: All required observations match the acceptance criteria.
- FAIL: One or more required observations do not match.
- BLOCKED: A dependency or environment issue prevents execution.
- NOT RUN: Execution has not started.

## 9. Safe Reset Procedure

After each failure test:

1. Stop test-specific publishers.
2. Disable any injected failure mechanism.
3. Restore affected services.
4. Verify service readiness.
5. Preserve all collected evidence.
6. Clear only records belonging to the scoped synthetic run.
7. Restore the documented seed state.
8. Verify the relevant event IDs are absent.
9. Generate a fresh run ID for the next execution.
10. Repeat the documented test procedure.

Do not delete shared database volumes, unrelated records or other members' test evidence.

## 10. Failure Verification Summary

| Failure ID | Initial test | Recovery verification | Clean rerun |
|---|---|---|---|
| F-01 | NOT RUN | NOT RUN | NOT RUN |
| F-02 | NOT RUN | NOT RUN | NOT RUN |
| F-03 | NOT RUN | NOT RUN | NOT RUN |
| F-04 | NOT RUN | NOT RUN | NOT RUN |

## 11. Current Dependencies and Limitations

The independent MQTT observer has been verified against the local Docker broker.

The external MQTT handshake remains unresolved.

Exact simulator injection commands, database queries, failure injection mechanisms, API endpoints and scoped reset commands must be agreed with the responsible members before formal execution.

This runbook defines planned procedures only. It does not claim that any formal failure test has passed.

## 12. References

- SCENARIO.md
- fixtures/scenario-cases.yml
- RUBRIC.md
- integration/TEST_PLAN.md
- integration/README.md
- integration/mqtt_observer.py
- Group 07 agreed technical base