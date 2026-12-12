# Scenario 09 — Integration Test Plan

## 1. Author and Responsibility

- Name: Phone Myat Htut
- Student ID: 6704864004
- Group: 07
- Scenario: 09 — Oil Tank Storage and Transfer Monitoring
- Workstreams: W5 (Failure and Recovery), W6 (Reproducibility and Cost)

## 2. Objective

Verify that the Scenario 09 IoT system operates correctly across all service boundaries, from simulated device telemetry to MQTT, raw storage, SQL processing, API responses and the mobile dashboard.

The test plan also verifies failure handling, recovery and reproducibility.

## 3. Test Environment

| Component | Configuration |
|---|---|
| Operating system | Windows |
| Container platform | Docker Compose |
| Database | PostgreSQL |
| MQTT broker | test.mosquitto.org |
| MQTT port | 1883 |
| Local diagnostic broker | 127.0.0.1:11883 |
| MQTT QoS | 1 |
| Message encoding | UTF-8 JSON |
| Test data | Synthetic only |
| Mobile viewport | 390 px |

The local broker is used for preliminary diagnostic testing. Formal integration testing must use the required external broker unless an alternative is approved.

## 4. Test Preconditions

Before each formal test run:

1. Record the Git commit hash.
2. Confirm that all required Scenario 09 components are integrated.
3. Verify that the required Docker services are running.
4. Generate a unique run ID.
5. Restore the documented initial seed state.
6. Verify that the test event IDs are absent from raw and SQL storage.
7. Start the independent MQTT observer.
8. Confirm successful MQTT connection and subscriptions.
9. Prepare SQL queries and browser inspection tools.

## 5. Run ID Convention

Proposed format:

`g07-s09-YYYYMMDD-HHMMSS`

Each independent test run must use a unique run ID.

The MQTT namespace is:

`128-354/s09/{run_id}`

The observer subscribes to:

- `128-354/s09/{run_id}/telemetry/+`
- `128-354/s09/{run_id}/command/+`
- `128-354/s09/{run_id}/state/+`

Event IDs must follow the agreed team scoping convention and remain consistent across MQTT, raw storage, SQL and dashboard evidence.

## 6. Acceptance Test Matrix

| Case ID | Test | Expected result | Status |
|---|---|---|---|
| S09-C20 | End-to-end telemetry | One raw and one SQL row; 900 L; inlet closed; matching phone display | Not run |
| S09-C21 | Missing numeric value | Rejected; no raw or SQL row | Not run |
| S09-C22 | Authorised actuator command | Command accepted; matching reported state; simulated condition changes | Not run |
| S09-C23 | Duplicate delivery | Exactly one raw and one SQL record; no duplicate effect | Not run |
| S09-C24 | SQL write failure | Failed event retained in raw; fresh event succeeds after restoration | Not run |
| S09-C25 | Invalid numeric field | Rejected with reason; no raw or SQL row | Not run |
| S09-C26 | Database read outage | Safe HTTP 503; same event readable after recovery | Not run |
| S09-C30 | Cost comparison | Correct answers and two observed elapsed times | Not run |

## 7. End-to-End Verification — C20

Fixture: S09-X20

Procedure:

1. Prepare the fixed TANK-01 telemetry fixture.
2. Publish the event through the agreed simulator interface.
3. Capture the event using the independent MQTT observer.
4. Query raw storage using the event ID.
5. Query processed SQL storage using the source event ID.
6. Open the dashboard at a 390 px viewport.
7. Compare the source event ID, value, unit and status across all layers.

Expected result:

- Tank level: 900 L.
- Exactly one raw record.
- Exactly one processed SQL record.
- Inlet closed status.
- Matching source event ID, value, unit and status in the phone browser.

## 8. Validation Verification — C21

Fixture: S09-X21

Procedure:

1. Prepare an invalid telemetry event.
2. Verify that its event ID does not exist in storage.
3. Inject the event through the simulator.
4. Inspect the validation result.
5. Query raw and SQL storage.

Expected result:

- Invalid telemetry is rejected.
- No raw record exists.
- No processed SQL record exists.

Fixture clarification:

The C21 description specifies a missing numeric value, but X21 supplies the string "bad". Test both conditions separately using derived inputs after team agreement. Preserve the original fixture.

## 9. Actuator Verification — C22

Fixture: S09-X22

Procedure:

1. Establish the initial simulated condition.
2. Send an authorised network command.
3. Capture the MQTT command.
4. Capture the reported actuator state.
5. Compare the process condition before and after the command.
6. Verify the correlation between command and reported state.

Expected result:

- Command accepted.
- Reported state matches the requested command.
- Simulated process behaviour changes as required.

## 10. Failure and Recovery Coordination

| Failure | Case | Responsible workstream |
|---|---|---|
| F-01: Duplicate delivery | C23 | W1 |
| F-02: Database write failure | C24 | W2 |
| F-03: Invalid telemetry | C25 | W3 |
| F-04: Database read outage | C26 | W4 |

W5 coordinates the execution, evidence collection, recovery and repeatability of all four failure cases.

Detailed procedures will be maintained in `integration/FAILURE_RUNBOOK.md`.

For F-02, successful recovery of database writes does not imply recovery of the original failed event. The failed event must be classified as missed unless explicit replay is performed and verified.

Fixture clarification:

X25 contains the valid numeric value 900 despite requiring an invalid numeric field. Preserve the original fixture and agree on a derived invalid input before formal execution.

## 11. Cost Comparison — C30

Task:

TANK-01 registered dispatch TX-01 is 100 L, metered dispatch is 90 L, and the discrepancy threshold is 5 L.

Correct answer:

TX-01 has a 10 L discrepancy alert.

Procedure:

1. Present the fixed task to the operator.
2. Measure the manual baseline lookup time.
3. Present the identical task using the implemented prototype.
4. Measure the prototype lookup time.
5. Verify that both answers are correct.
6. Calculate prototype time minus baseline time.

Use the same operator, task presentation and stopwatch procedure.

All measured values remain null until actual execution. Annual benefit and payback remain null without supported frequency and cost inputs.

## 12. Evidence Collection

Each formal test run must record:

- Run ID and Git commit hash.
- Execution timestamp.
- Broker host and port.
- Test case and fixture ID.
- Source event ID.
- MQTT topic and payload.
- Raw storage query result.
- Processed SQL query result.
- Relevant service logs and status.
- API response where applicable.
- Browser screenshot where applicable.
- Expected and observed results.
- Pass, fail or blocked status.
- Recovery action and rerun result.
- Responsible member and contribution reference.

## 13. Reset and Reproducibility

After each test:

1. Save the collected evidence.
2. Restore any interrupted services.
3. Remove only data belonging to the scoped synthetic run.
4. Restore the documented seed state.
5. Verify that the relevant test event IDs are absent.
6. Repeat the procedure with a clean run.

Two clean end-to-end runs must be completed before final verification.

Do not delete unrelated data or shared database volumes.

## 14. Current Limitations

- The independent MQTT observer has passed preliminary local message capture tests.
- The external MQTT handshake remains unresolved.
- Formal Scenario 09 tests require the integrated team implementation.
- Exact simulator commands, SQL queries, API endpoints and reset commands must be confirmed with the responsible members.
- No formal acceptance test is currently claimed as passed.

## 15. References

- SCENARIO.md
- fixtures/scenario-cases.yml
- RUBRIC.md
- integration/README.md
- integration/mqtt_observer.py
- Group 07 agreed technical base and individual work allocation