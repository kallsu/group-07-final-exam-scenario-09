# Scenario S09 · Oil Registration

Group 07 · Scenario S09

This repository implements a synthetic oil-registration prototype for the controlled IoT final exam. The operator-facing prototype records tank readings, receipts, dispatches, discrepancies and authorised actuator commands. All devices, tank values, transaction IDs and run IDs must remain synthetic.

The source baseline is the IoT Lesson 11 practical at course repository commit `c12a023caf30fb917d59215850617c53470d53b1`. It supplies simulated devices, Gateway, ingestion, PostgreSQL, FastAPI and the web dashboard. The Scenario S09 API, tank simulator and MQTT ingestion worker run alongside the baseline services, using the same local broker and PostgreSQL instance. The baseline broker overlay changes only the Lesson 11 application transport; `compose.s09.external.yaml` separately routes S09 clients to the assessed public broker. The [scenario](SCENARIO.md) identifies the prototype work.

## Prerequisites

- Docker Engine with Docker Compose v2
- Python 3.12
- Node.js 22
- Git
- An MQTT client for manual transport checks (`mosquitto_pub`/`mosquitto_sub`)

The repository is tested on Windows PowerShell and POSIX shells. Run all repository commands from the repository root.

## Start the stack

Run from this repository root. Use Docker with Compose v2, Python 3.12 and Node 22 for the supplied checks. The [Compose file](compose.yaml) builds the [simulator](Dockerfile), [API](backend-api/Dockerfile), [ingestion](ingestion/Dockerfile) and [frontend](frontend-web/Dockerfile). It starts the baseline Gateway and simulator, the S09 API, tank simulator and MQTT ingestion worker, a local broker, PostgreSQL and web services. Published MQTT, API and web endpoints bind to loopback by default. [Group settings](group.yml) record the defaults and the [workflow guide](GITHUB-ACTIONS.md) gives the test commands. Keep the settings and documented commands aligned when customising the interface.

```sh
docker compose up --build --wait
docker compose ps
docker compose exec postgres pg_isready -U telemetry -d telemetry
docker compose exec public-broker mosquitto_pub -h localhost -t healthcheck -m ok
```

Open [the baseline API readiness endpoint](http://127.0.0.1:18000/api/v1/health), [the dashboard](http://127.0.0.1:18080/), and the S09 page at <http://127.0.0.1:18080/s09.html>. The S09 API health endpoint is <http://127.0.0.1:18080/api/health>.

The S09 services share `S09_RUN_ID` (default `s09-local-demo`). To enable receipt, dispatch, discrepancy and actuator-command actions, set `S09_OPERATOR_TOKEN` before starting Compose; keep it private and enter the same value in the S09 page. `S09_VIEWER_TOKEN` is optional and permits read-only role checks.

### Browser demonstration

The [S09 dashboard](http://127.0.0.1:18080/s09.html) provides a guided selector for US-01 through US-06 and F-01 through F-04, plus a stopwatch for US-07. It uses the actual configured MQTT broker, simulator, ingestion service and PostgreSQL; it does not fabricate a pass or assessment evidence. The stack still needs to be started once before opening the page.

1. Copy `.env.s09.example` to `.env.s09`. Set a fresh synthetic `S09_RUN_ID` and separate private operator and viewer tokens. Set `S09_ENABLE_BROWSER_DEMO=true` and `S09_ENABLE_FAULT_INJECTION=true` for a disposable demonstration.
2. Start the stack with `docker compose --env-file .env.s09 up --build --wait`. To use the required public broker for assessed evidence, instead include `-f compose.yaml -f compose.s09.external.yaml` before `up`. The default broker is local and is not a substitute for the assessed public-broker run.
3. Open the dashboard, enter the operator token, select a case and choose **Run selected case**. The evidence panel shows the actual observer messages, raw row, typed SQL rows, ingestion trace and relevant command or movement results. Use **Test an adjacent boundary** to inject custom readings and use the movement forms for transaction and discrepancy boundaries. Download observations before resetting. The browser observer is a separate MQTT subscriber; its last 500 observations are kept in API memory and are lost on restart or reset.
4. Fixed fixture and transaction IDs require a clean run. **Reset this run** asks for confirmation, resets the synthetic simulator over MQTT, then deletes only the configured run's S09 rows. It does not delete other runs or the shared tank definition. The simulator may immediately publish fresh readings. Do not use a shared run or run demonstrations concurrently.
5. For C30 use the same operator, task and stopwatch procedure in both trials. Stop each timer only after confirming the correct answer; download the actual measurements and transfer them to `evidence/cost-benefit.yml`. Unsupported projections stay null.

F-02 uses the existing one-shot typed SQL write fault; the original event remains missed unless explicitly replayed. F-04 injects a single failure at the API's SQL read boundary; it does **not** stop PostgreSQL. The panel shows the safe 503 and the same event read after the injected failure. The guided cases do not automatically perform adjacent-boundary tests, two clean assessment runs, or create the required group evidence files; collect and verify those separately.

Browser demo endpoints are disabled by default and require the operator token. The simulator reset message is synthetic and unauthenticated on MQTT, as are the other public-broker messages; never connect real equipment, real data or credentials to this broker. Disable both test flags when finished. The default web port binds to `127.0.0.1`; use browser responsive mode at 390 CSS pixels for a phone-sized view. A physical phone requires a separately secured network configuration.

If startup fails, check `docker compose ps` and `docker compose logs gateway ingestion postgres backend s09-api s09-simulator s09-ingestion frontend`. Check the port mappings and use the browser's API requests to distinguish an empty history from a failed read. Restart with `docker compose down` followed by the startup command. This retains SQL data. For a disposable test, start with `docker compose -p s09-replay up --build --wait` and finish with `docker compose -p s09-replay down --volumes`. This erases that test project's database.

The S09 tables are created by Compose on a fresh PostgreSQL volume. If the stack already has an initialized volume, apply the additive S09 schema once from the repository root:

```sh
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U telemetry -d telemetry < database/s09.sql
```

## Validate the repository

Install the course validation dependencies and run the same local checks used by the pull-request workflow:

```sh
python -m pip install -r requirements-ci.txt
python tools/project.py install
python tools/validate.py --examples
python tools/project.py check
```

The final check verifies evidence schemas and referenced files, compiles Python sources, runs configured Python and frontend tests, and validates the Compose configuration. Full runtime generation requires GitHub Actions environment variables; use `docker compose up --build --wait` for a local stack check.

## Seed synthetic data

These instructions exercise the Lesson 11 baseline.

PostgreSQL init and backend startup apply the [migrations](database/). Use **Device registration** to register `t1` and `ac1`. Wait for Gateway activation and temperature history.

To test ingestion at the Gateway output boundary, publish [the baseline temperature fixture](fixtures/baseline-temperature.json) using a fresh event UUID and current Unix timestamp in a temporary copy. On Linux or macOS a local MQTT client can publish using the following command. On Windows use the same client options with PowerShell syntax.

```sh
mosquitto_pub -h 127.0.0.1 -p 11883 -q 1 -t my-house/gw/out -f reading.json
```

## Inspect readings and actuator state

Use the dashboard ON/OFF controls to check the reported actuator state, freshness and Environment feedback. The [OpenAPI page](http://127.0.0.1:18000/api/doc) documents registration and actuator endpoints. Use `GET /api/v1/actuators` to inspect status and `POST /api/v1/actuators/ac1/commands` with `{"command":"set_power","value":true}` to send the baseline command.

```sh
docker compose exec postgres psql -U telemetry -d telemetry
```

In the SQL client, substitute the emitted UUID for the example UUID in both queries.

```sql
SELECT event_id, raw_event FROM telemetry_events
WHERE event_id = 'b57c2762-e14a-40c5-96b1-7dc765304841';
SELECT event_id, metric, numeric_value, unit, observed_at FROM telemetry_events
WHERE event_id = 'b57c2762-e14a-40c5-96b1-7dc765304841';
```

The baseline stores the raw JSON envelope and transformed fields on the same PostgreSQL row. Read history at `GET /api/v1/telemetry?device_id=synthetic-probe` and traces at `GET /api/v1/traces?event_id=<UUID>`. Refresh the dashboard and inspect the temperature history. The default history window is five minutes. To observe the end-to-end device path, register `t1` and use its Gateway-generated event ID from the history endpoint instead of injecting directly at the output.

## External MQTT baseline test

Use the provided [external overlay](compose.external.yaml) in a disposable project with simulated devices and synthetic readings. Use a fresh unpredictable alphanumeric run ID for each attempt. The Gateway, ingestion and control publisher use unique run-prefixed client IDs, broker `test.mosquitto.org:1883` and QoS 1. The application input and output are `iot-class/<run-id>/gw/in` and `iot-class/<run-id>/gw/out`. Keep credentials, protected data and physical equipment off the public broker. The public connection is a test transport.

Stop the default stack to free the ports. Run these POSIX shell commands, or set `$env:IOT_RUN_ID` to a random value in PowerShell and use the equivalent environment variable expansion.

```sh
export IOT_RUN_ID="$(python -c 'import uuid; print(uuid.uuid4().hex)')"
docker compose -p s09-external -f compose.yaml -f compose.external.yaml up --build --wait
mosquitto_sub -h test.mosquitto.org -p 1883 -i "observe-${IOT_RUN_ID}" -q 1 -t "iot-class/${IOT_RUN_ID}/gw/out" -v
```

With the independent subscriber running, register `t1` and wait for its telemetry envelope. Match an observed UUID to the raw JSON, typed SQL and dashboard API results using the queries above. In a second terminal, a direct ingestion probe can publish a fresh fixture with `mosquitto_pub -h test.mosquitto.org -p 1883 -i "inject-${IOT_RUN_ID}" -q 1 -t "iot-class/${IOT_RUN_ID}/gw/out" -f reading.json`. Identify which observations came from the Gateway and which came from the injector. Record broker, topic, UUID, raw/SQL/UI results and limitations in group-answer YAML. Stop the independent subscriber and run `docker compose -p s09-external -f compose.yaml -f compose.external.yaml down --volumes` at the end of this disposable test. The local CI run uses the local broker.

## Oil Registration transport

The local S09 services use the local broker. For the assessed prototype, set a fresh synthetic run ID and use `compose.s09.external.yaml` to route all S09 clients to `test.mosquitto.org:1883` with QoS 1 and UTF-8 JSON. The S09 topics are `128-354/s09/{run_id}/telemetry/{device_id}`, `128-354/s09/{run_id}/command/{device_id}` and `128-354/s09/{run_id}/state/{device_id}`. Each role uses a distinct `s09-{run_id}-{role}` client ID. Start the independent observer before publishing and record topic, timestamp, payload and event or command ID. The external baseline above continues to use its `iot-class/<run-id>/gw/out` topic.

## Run S09 user-story cases

The [fixture runner](s09/run_case.py) publishes the synthetic cases from `fixtures/scenario-cases.yml` and exercises the receipt, balance, discrepancy and command API flows. The [reset helper](s09/reset_run.py) deletes only data for the selected synthetic run.

Copy `.env.s09.example` to `.env.s09`, then edit it with a unique `S09_RUN_ID` and separate random operator and viewer tokens. Keep `.env.s09` private; it is ignored by Git. Leave fault injection disabled except when running F-02.

Do not commit `.env.s09` or reuse a real credential, customer identifier or production token. The supplied operator token and viewer token are for the local synthetic stack only.

Start the local-broker stack:

```sh
docker compose --env-file .env.s09 up --build --wait
```

In one terminal, start an independent observer:

```sh
docker compose --env-file .env.s09 exec s09-api python -m s09.observer
```

In another terminal, load the same synthetic run and token settings, then run one case:

On Linux or macOS:

```sh
set -a
. ./.env.s09
set +a
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 S09_API_BASE=http://127.0.0.1:18080 python -m s09.run_case S09-C20
```

On Windows PowerShell, set the values from `.env.s09` explicitly, then run the fixture:

```powershell
$env:S09_RUN_ID = "replace-with-the-same-unique-run-id"
$env:S09_MQTT_HOST = "127.0.0.1"
$env:S09_MQTT_PORT = "11883"
$env:S09_API_BASE = "http://127.0.0.1:18080"
python -m s09.run_case S09-C20
```

For the assessed public-broker run, use a unique `S09_RUN_ID` from `.env.s09` and start with the S09 external overlay:

```sh
docker compose --env-file .env.s09 -f compose.yaml -f compose.s09.external.yaml up --build --wait
```

The observer inside `s09-api` uses the external broker automatically. In the runner terminal, set `S09_MQTT_HOST=test.mosquitto.org` and `S09_MQTT_PORT=1883` instead of the local values above. The runner defaults to the S09 API through the frontend at `http://127.0.0.1:18080`.

Run the cases separately and reset before repeating stateful cases. To inspect the raw envelope and typed records for `S09-C20`:

```sh
docker compose --env-file .env.s09 exec -T postgres psql -U telemetry -d telemetry \
  -v run_id="$S09_RUN_ID" -v event_id=s09-trace-01 <<'SQL'
SELECT event_id, device_id, observed_at, raw_payload
FROM s09_raw_events WHERE run_id = :'run_id' AND event_id = :'event_id';
SQL
docker compose --env-file .env.s09 exec -T postgres psql -U telemetry -d telemetry \
  -v run_id="$S09_RUN_ID" -v event_id=s09-trace-01 <<'SQL'
SELECT event_id, metric, numeric_value, unit, status, observed_at
FROM s09_telemetry WHERE run_id = :'run_id' AND event_id = :'event_id' ORDER BY metric;
SQL
```

On Windows PowerShell, a direct SQL probe can use `psql -c` instead of the POSIX here-document form:

```powershell
docker compose --env-file .env.s09 exec -T postgres psql -U telemetry -d telemetry -c "SELECT event_id, device_id, observed_at, raw_payload FROM s09_raw_events WHERE run_id = 'replace-with-the-same-run-id' AND event_id = 's09-trace-01';"
docker compose --env-file .env.s09 exec -T postgres psql -U telemetry -d telemetry -c "SELECT event_id, metric, numeric_value, unit, status, observed_at FROM s09_telemetry WHERE run_id = 'replace-with-the-same-run-id' AND event_id = 's09-trace-01' ORDER BY metric;"
```

Open `/s09.html`, enter the same operator token for write actions, and verify the corresponding event at a 390 CSS-pixel viewport. For command cases, compare the observer's command and separate state report, then check `GET /api/commands/<command_id>` for confirmation.

Reset only the selected run and restart the simulator to restore its in-memory device state:

```sh
docker compose --env-file .env.s09 exec -T s09-api python -m s09.reset_run --run-id "$S09_RUN_ID"
docker compose --env-file .env.s09 restart s09-simulator
```

In PowerShell, set `$env:S09_RUN_ID` before the reset command and use it in place of `$S09_RUN_ID`:

```powershell
$env:S09_RUN_ID = "replace-with-the-same-unique-run-id"
docker compose --env-file .env.s09 exec -T s09-api python -m s09.reset_run --run-id $env:S09_RUN_ID
docker compose --env-file .env.s09 restart s09-simulator
```

For F-02 only, set `S09_ENABLE_FAULT_INJECTION=true` in `.env.s09` and recreate the API:

```sh
docker compose --env-file .env.s09 up -d --force-recreate s09-api
```

Run `python -m s09.run_case S09-C24`, inspect the failed and fresh event IDs, then set the flag back to `false` and recreate `s09-api` again. Cases S09-C26 and S09-C30 require the manual recovery and stopwatch procedures described in [SCENARIO.md](SCENARIO.md); do not invent evidence or timings.

## Project materials

- [Simulator configuration](configurations/) and source for [devices](devices/), [sensors](sensors/), [actuators](actuators/), [Environment](environment/), [Gateway](gateway/), [ingestion](ingestion/), [API](backend-api/) and [dashboard](frontend-web/)

- [Student guide](STUDENT-GUIDE.md), [scenario stories](SCENARIO.md), [synthetic cases](fixtures/scenario-cases.yml) and [rubric](RUBRIC.md)
- [AI evidence guide](AI-EVIDENCE.md) and [YAML schemas and examples](template/)
- [GitHub Actions guide](GITHUB-ACTIONS.md), [PR workflow](.github/workflows/check-project.yml), [merge workflow](.github/workflows/build-submission.yml) and [S09 external broker overlay](compose.s09.external.yaml)
- [Device dependencies](requirements.txt), [API dependencies](backend-api/requirements.txt), [ingestion dependencies](ingestion/requirements.txt), [S09 dependencies](s09/requirements.txt), [CI dependencies](requirements-ci.txt), [S09 fixture runner](s09/run_case.py), [run-scoped reset helper](s09/reset_run.py) and [tests](tests/)
- [Student validation](tools/validate.py) and [build, runtime and ZIP command](tools/project.py). The merge generates `evidence/run.yml`, `evidence/runtime.yml` and `evidence/tests.yml`.
