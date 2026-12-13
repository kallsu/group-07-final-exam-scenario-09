# S09 Oil Registration: Startup and Team Demonstration

This guide covers all seven user stories and all four failures in
[SCENARIO.md](SCENARIO.md). After the initial startup, use the browser for the
demonstration; no fixture, MQTT or SQL terminal commands are needed.

The tank, readings, devices and transactions are **synthetic only**. Never use
real customer data, real equipment or real credentials.

## 1. Team responsibilities

The workstreams and failure leads below follow the existing
[scenario](SCENARIO.md#workstreams), [failure runbook](integration/FAILURE_RUNBOOK.md)
and [member 03 guide](v2-Member_03_6804860006/MEMBER_GUIDE.md). The presentation
split is a suggested way to demonstrate each person's role.

| Member | Workstream and responsibility | Presentation |
| --- | --- | --- |
| Sai Thit Swan Thu — 6804860018 | W1: simulated devices, rules and gateway; F-01 lead | Introduce tank behaviour; demonstrate C01 and C09 with Aung; lead F-01 |
| Zay Yan Linn Htet — 6804860016 | W2: MQTT ingestion and raw storage; F-02 lead | Explain MQTT-to-raw ingestion; demonstrate C02 and lead F-02 |
| Thein Htet Aung — 6804860006 | W3: processing and SQL; US-03 lead, US-04 storage support, F-03 lead | Demonstrate C03, C05–C08 and F-03 |
| Aung Pyae Sone — 6704864036 | W4: dashboard, API and remote control; F-04 lead | Demonstrate C20, C04, C22 and F-04; assist with C09 |
| Phone Myat Htut — 6704864004 | W5/W6: integration, recovery, reproducibility and cost | Introduce and coordinate the demo; demonstrate C21 and C30; collect evidence and coordinate resets and reruns |

Phone coordinates all four failure investigations; each failure lead explains
their own result. Other members can support questions about their handoffs.

## 2. Prepare and start

### Before the audience arrives

1. Start Docker Desktop and make sure Docker Compose is available.
2. In the project folder, copy `.env.s09.example` to `.env.s09`, using your
   editor or file manager. Edit the new file:

   ```dotenv
   S09_RUN_ID=replace-with-a-fresh-synthetic-run-id
   S09_OPERATOR_TOKEN=replace-with-a-private-random-operator-token
   S09_VIEWER_TOKEN=replace-with-a-different-private-random-viewer-token
   S09_ENABLE_FAULT_INJECTION=true
   S09_ENABLE_BROWSER_DEMO=true
   ```

3. Use a fresh run ID containing only letters, numbers, underscores or hyphens.
   Never commit `.env.s09`, expose tokens on screen, or send tokens over MQTT.
4. From a terminal opened in the project folder, start the **local diagnostic**
   stack:

   ```sh
   docker compose --env-file .env.s09 up --build --wait
   ```

5. Open <http://127.0.0.1:18080/s09.html>. Under **Operator access**, enter the
   operator token privately. The token stays in the page, not browser storage.
6. Select a case under **Run a scenario**. The first run checks that the
   independent browser observer is connected. If it is not connected, wait and
   retry; do not describe an unobserved event as successful.
7. For the phone view, use browser responsive/device mode at **390 CSS pixels**.
   The default web address is loopback-only; a physical phone needs a separately
   secured network configuration.

### Required public-broker run

The local broker is for practice and diagnostics. The scenario requires
`test.mosquitto.org:1883`, QoS 1, for assessed evidence. With a fresh run ID,
start the public-broker configuration instead:

```sh
docker compose --env-file .env.s09 -f compose.yaml -f compose.s09.external.yaml up --build --wait
```

In the evidence panel, check the broker and scoped topic
`128-354/s09/{run_id}/...`. A successful local demonstration is **not** proof
that the public broker worked. If the external connection or subscription fails,
record the attempt as blocked rather than claiming a pass.

## 3. How to operate and collect evidence

For each fixed case:

1. Select the named case in **Run a scenario** and click **Run selected case**.
2. Wait for completion. Open **Observed evidence** and compare the actual
   results with the expected result in this guide. A command is confirmed only
   when its separate state report arrives.
3. Click **Download evidence** and save screenshots as needed **before reset**.
   The independent subscriber's observations are held in API memory, limited
   to the latest 500 messages, and disappear after a reset or restart.
4. Click **Reset this run** and confirm before the next fixed case. This resets
   the simulator and removes only S09 records belonging to the configured run.
   It does not delete other runs; new periodic readings may appear immediately.
   Never reset a shared run or run demonstrations concurrently.
5. If a case fails, report the actual error. Do not mark the case as passed.

The evidence download is named `s09-observed-evidence.txt` by default. Use your
browser's save dialog or rename each downloaded file in the Downloads folder
to the suggested case/run name before downloading the next one.

For telemetry, inspect `sent`, `observations`, `raw`, `sql` and `trace` in the
evidence panel. For movements, inspect `raw`, `movements.transactions` and
`movements.discrepancies`, plus the dashboard tables. Movement fixtures are
registered through the API; do not claim they were MQTT telemetry. For commands,
compare the command and state topics and their matching `command_id`.

The page's evidence panel is useful for the presentation but does not
automatically create the required assessment records or capture all service
logs. Record the run ID, broker, topic, timestamp, case/requirement/fixture ID,
event or command ID, expected and observed result, browser view, service
status/log evidence, recovery and rerun result separately.

## 4. Introduction — Phone

Say:

> This synthetic oil depot uses an MQTT simulator, ingestion, raw and processed
> PostgreSQL records, an API and a mobile-friendly dashboard. We will demonstrate
> the user stories, then inject and recover from four failures.

1. Click **Live tank** and point to **Current tank readings**.
2. Click **Movements** and point to **Tank balance**, then scroll down to
   **Transaction history** and **Discrepancy alerts**.
3. Click **Controls** and point to **Remote equipment controls**.
4. Click **Demonstration** to return to the case selector and hand over to Aung.

## 5. US-01: Phone reading — Aung, with Sai

**AC-01 · S09-C20 · S09-R20 · S09-X20**

1. **Aung:** Click **Reset this run**, choose **OK** in the confirmation, and
   wait for the reset message.
2. Under **User story or failure**, select **US-01 · C20 · Phone reading and trace**.
3. Click **Run selected case** and wait for **Case completed**. The page
   automatically publishes event `s09-trace-01`; you do not need to type it.
4. Open **Observed evidence**. Show `s09-trace-01` under `observations`, `raw`
   and `sql`, and show `numeric_value: 900`, `unit: L` and `inlet_closed: true`.
5. Click **Live tank**, set the browser to 390 px and show the `tank_level`
   card. Click **Refresh** if needed.
6. **Sai:** Explain how the simulator sends the reading through MQTT. **Phone:**
   click **Download evidence** and save it with a name such as `C20-run1.txt`.
   The simulator publishes periodically; show the evidence panel if a newer
   reading replaces the card.

Expected: one raw row and one typed tank-level row for that source event;
`inlet_closed` is true. Do not confuse a calculated reading status with a
confirmed actuator command.

## 6. US-02: Tank and transfer controls

For every case below, **Phone** saves the evidence before the next presenter
clicks **Reset this run**. All fixture values and event IDs are supplied by the
selected case; presenters do **not** enter them manually.

### Sai: high tank level and inlet valve

**AC-02 · S09-C01 · S09-R01 · S09-X01**

1. Click **Reset this run**, confirm with **OK**, and wait for the reset message.
2. Under **User story or failure**, select **US-02 · C01 · High tank level / inlet**.
3. Click **Run selected case** and wait for **Case completed**.
4. Open **Observed evidence** and find `s09-event-01` and the initial `900 L`.
5. Show `commands`: `INLET-01` reports `closed`. Show `clamped`: the attempted
   950 L increase remains at **900 L**.
6. Ask Phone to click **Download evidence** and save it as `C01-run1.txt`.

Say: “Closing the simulated inlet prevents the tank level from increasing.”

### Zay: high temperature and cooling

**AC-03 · S09-C02 · S09-R02 · S09-X02**

1. Click **Reset this run**, then **OK**, and wait for reset.
2. Select **US-02 · C02 · High temperature / cooling**.
3. Click **Run selected case** and wait for completion.
4. Open **Observed evidence**. Show `s09-event-02` with the initial value
   `42 deg C`, the `COOL-01` state `on`, and `updated_reading` at `40 deg C`.
5. Click **Live tank** and show **oil_temperature**, if it is still visible.
6. Ask Phone to click **Download evidence** and save `C02-run1.txt`.

Say: “The cooler reports on and reduces the synthetic oil temperature by 2 °C.”

### Thein: low flow and pump speed

**AC-04 · S09-C03 · S09-R03 · S09-X03**

1. Click **Reset this run**, then **OK**, and wait for reset.
2. Select **US-02 · C03 · Low flow / pump**.
3. Click **Run selected case** and wait for completion.
4. In **Observed evidence**, show `s09-event-03` with initial `15 L/min`,
   `PUMP-01` reporting `high`, and `updated_reading` at `20 L/min`.
5. Ask Phone to click **Download evidence** and save `C03-run1.txt`.

Say: “When flow is below the target, the pump reports high and flow reaches 20 L/min.”

### Aung: high pressure and safety shut-off

**AC-05 · S09-C04 · S09-R04 · S09-X04**

1. Click **Reset this run**, then **OK**, and wait for reset.
2. Select **US-02 · C04 · High pressure / shut-off**.
3. Click **Run selected case** and wait for completion.
4. In **Observed evidence**, show `s09-event-04` at `310 kPa`,
   `SAFETY-01` reporting `closed`, and `updated_reading` at `0 L/min`.
5. Ask Phone to click **Download evidence** and save `C04-run1.txt`.

Say: “At high pressure, the simulated safety valve closes and transfer stops.”

### Sai and Aung: combined safety interlock

**AC-06 · S09-C09 · S09-R09 · S09-X09**

1. **Sai:** Click **Reset this run**, then **OK**, and wait for reset.
2. Select **US-02 · C09 · Combined safety interlock**.
3. Click **Run selected case** and wait for completion.
4. In **Observed evidence**, show `s09-rule-09` containing `tank_level_l: 900`
   and `pressure_kpa: 310`, together with the typed SQL readings.
5. **Aung:** Show both entries under `commands`: `INLET-01` and `SAFETY-01`
   report `closed`; show `updated_reading` at `0 L/min`.
6. **Phone:** Click **Download evidence** and save `C09-run1.txt`.

### Adjacent boundaries

**Each case presenter** can perform their own boundary checks:

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Expand **Test an adjacent boundary**.
3. Under **Reading**, select the item assigned to you below.
4. In **Value**, enter the first number and click **Publish boundary reading**.
5. Open **Observed evidence**, show `sql` and its `status`, then click
   **Download evidence**. Save it under a distinct filename.
6. Reset again, repeat with the second number, and compare the results.

| Presenter | **Reading** | First **Value** | Second **Value** | Expected status comparison |
| --- | --- | ---: | ---: | --- |
| Sai | **Tank level (L)** | 899 | 900 | `normal` / `inlet_closed` |
| Zay | **Oil temperature (deg C)** | 40 | 41 | `normal` / `cooling_required` |
| Thein | **Flow (L/min)** | 19 | 20 | `pump_increase_required` / `normal` |
| Aung | **Pressure (kPa)** | 300 | 301 | `normal` / `safety_valve_close_required` |

These are reading statuses. If a command is appropriate, scroll to **Remote
equipment controls**, click its button, and wait for confirmation. The boundary
form injects **one metric at a time**; it does not itself run the combined
two-field C09 fixture or automatically issue commands.

## 7. US-03 and US-04: Registration and reconciliation — Thein

**Thein** performs the four cases below. The guided case creates the listed
transaction IDs automatically; do not enter them in the forms first. **Phone**
downloads the evidence before each reset.

### Receipt

**AC-07 · S09-C05 · S09-R05 · S09-X05**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-03 · C05 · Receipt** and click **Run selected case**.
3. Wait for completion. Open **Observed evidence** and show
   `s09-rule-05` and `TX-RECEIPT-01`, receipt, `100 L`, `registered`.
4. Click **Movements** and scroll to **Transaction history**. Show the same
   transaction and source event. Click **Download evidence**.

### Balance

**AC-08 · S09-C06 · S09-R06 · S09-X06**

1. Click **Reset this run**, choose **OK**, and wait for reset. This restores
   the clean 500 L opening balance needed by C06.
2. Select **US-03 · C06 · Storage balance** and click **Run selected case**.
3. Open **Observed evidence**. Show receipt `TX-C06-RECEIPT`, dispatch
   `TX-C06-DISPATCH`, source event `s09-rule-06` and balance `550 L`.
4. Click **Movements** and show **Tank balance**: `500 + 100 − 50 = 550 L`.
   Click **Download evidence**.

### Dispatch

**AC-09 · S09-C07 · S09-R07 · S09-X07**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-03 · C07 · Dispatch** and click **Run selected case**.
3. In **Observed evidence**, show `s09-rule-07` and `TX-DISPATCH-01`,
   dispatch, `50 L`, `registered`.
4. Scroll to **Transaction history** and show the same transaction. Click
   **Download evidence**.

### Discrepancy alert

**AC-10 · S09-C08 · S09-R08 · S09-X08**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-04 · C08 · Discrepancy alert** and click **Run selected case**.
3. In **Observed evidence**, show event `s09-rule-08`, transaction `TX-01`,
   registered `100 L`, metered `90 L`, threshold `5 L`, difference `10 L` and
   `alert: true`.
4. Scroll to **Discrepancy alerts** and show `TX-01` and **ALERT**. Click
   **Download evidence**.

### Discrepancy boundary: exactly 5 L

1. **After C08 and before resetting**, scroll to **Compare a transfer**.
2. Enter **Transaction ID** `TX-01`, **Registered volume (L)** `100`,
   **Metered volume (L)** `95`, and **Threshold (L)** `5`.
3. Click **Calculate discrepancy**. Show **Within threshold** and the `5 L`
   difference. The rule alerts only when the difference is *greater than* 5 L.
4. Save a screenshot. This comparison updates the `TX-01` alert, so rerun C08
   after a reset before the time study in section 10.

### Transaction boundaries: available balance and capacity

Perform each numbered test from a reset run; use the exact form and values shown.
Save a screenshot of each success or error before the next reset.

1. **Dispatch at balance:** click **Reset this run**, then **OK**. In
   **Register a dispatch**, enter **Transaction ID** `TX-LIMIT-DISPATCH-500`
   and **Volume (L)** `500`. Click **Register dispatch**. Expect success.
2. **Dispatch above balance:** reset again. Enter `TX-LIMIT-DISPATCH-501` and
   `501` in the same form. Click **Register dispatch**. Expect an error:
   dispatch exceeds the 500 L available balance.
3. **Receipt at capacity:** reset again. In **Register a receipt**, enter
   **Transaction ID** `TX-LIMIT-RECEIPT-500` and **Volume (L)** `500`.
   Click **Register receipt**. Expect success and a 1,000 L balance.
4. **Receipt above capacity:** reset again. Enter `TX-LIMIT-RECEIPT-501` and
   `501` in the receipt form. Click **Register receipt**. Expect an error:
   the receipt exceeds tank capacity.

## 8. US-05: Confirm a remote command — Aung

**AC-11 · S09-C22 · S09-R22 · S09-X22**

1. **Aung:** Click **Reset this run**, choose **OK**, and wait for reset.
2. Under **User story or failure**, select **US-05 · C22 · Command confirmation**.
3. Click **Run selected case** and wait for **Case completed**.
4. Open **Observed evidence**. Under `command`, show `INLET-01`,
   `state: confirmed` and `reported_state: closed`.
5. Under `broker`, show the command and separate state messages. Point out the
   matching `command_id` in both messages.
6. Under `initial` and `clamped`, show the initial 900 L and the attempted
   950 L increase held at 900 L. The page automatically uses derived IDs
   `s09-command-01-initial` and `s09-command-01-attempt-clamped`.
7. **Phone:** Click **Download evidence** and save `C22-run1.txt`.

Say:

> An accepted request is not confirmation. The matching device report and the
> observed clamped reading show the simulated response.

## 9. US-06: Missing value — Phone

**AC-12 · S09-C21 · S09-R21 · S09-X21**

1. **Phone:** Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-06 · C21 · Missing value** and click **Run selected case**.
3. Wait for completion and open **Observed evidence**.
4. Show `s09-bad-01` under `observations`. In `trace`, show the rejection
   reason. Show `raw: null` and an empty `sql` list.
5. Click **Download evidence** and save `C21-run1.txt`.

The browser derives a missing-value input from X21, whose original value is the
string `bad`; it does not alter the fixture file. A rejected event must not
create a raw or processed telemetry row.

## 10. US-07: Time study — Phone

**AC-17 · S09-C30 · S09-R30 · S09-X30 and S09-X31**

1. **Phone:** Choose one operator for both trials. Prepare the manual
   reconciliation materials, but do not reveal the answer before the clock
   starts.
2. Before timing, click **Reset this run**, choose **OK**, select
   **US-04 · C08 · Discrepancy alert**, and click **Run selected case**. Wait
   for completion; this prepares `TX-01` for the prototype trial. Keep the
   answer out of the operator's view during preparation and the manual trial.
3. Click **Time study**. Under **1. Manual baseline**, click **Start baseline**.
   The same fixed task appears and the clock starts. The operator uses the
   manual materials to answer.
4. When the operator answers, click the **Stop after correct answer** button in
   the **Manual baseline** card. Choose **OK** only if the answer is correct;
   otherwise cancel and let the trial continue.
5. Under **2. Prototype**, click **Start prototype**. The identical task appears
   and the clock starts. The same operator clicks **Movements**, scrolls down,
   and finds `TX-01` under **Discrepancy alerts**.
6. When the operator answers, click **Time study**, then the **Stop after correct
   answer** button in the **Prototype** card. Confirm **OK** only for a correct
   answer.
7. The correct answer for both trials is `TX-01`, **10 L discrepancy alert**
   (`100 − 90 = 10`, which is greater than 5). Show the two measured seconds
   and **prototype minus baseline**. Click **Download measured results**.
8. Transfer the actual observations to
   [cost-benefit evidence](evidence/cost-benefit.yml). Do not invent times,
   annual savings, net benefit or payback; unsupported projections remain null.

## 11. Failures and recovery

For each failure: save evidence, reset, run the case, compare expected and
observed results, download evidence, reset and **repeat the same case**.
Phone coordinates the recovery and records both runs. Follow the detailed
[failure runbook](integration/FAILURE_RUNBOOK.md) for the full evidence checklist.

### F-01: Duplicate delivery — Sai

**AC-13 · S09-C23 · S09-R23 · S09-X23**

1. **Sai:** Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **F-01 · C23 · Duplicate delivery**, then click **Run selected case**.
3. Open **Observed evidence**. Show two entries for `s09-failure-01` under
   `observations`, one `raw` record, one `sql` row and `duplicate` in `trace`.
4. Explain that the repeated event did not produce a second processing effect.
5. **Phone:** Click **Download evidence** and save `F01-run1.txt`. Click **Reset
   this run**, choose **OK**, repeat steps 2–3, then download `F01-run2.txt`.
   Compare the two observed results.

### F-02: SQL write failure — Zay

**AC-14 · S09-C24 · S09-R24 · S09-X24**

1. **Zay:** Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **F-02 · C24 · SQL write failure and recovery**, then click **Run
   selected case**. The page arms and consumes the one-shot fault automatically.
3. Open **Observed evidence**. Under `evidence`, show `s09-failure-02`, a raw
   record, an empty `sql` list and a failed persistence trace.
4. Under `fresh`, show `s09-failure-02-fresh` with one raw and one SQL row.
   Under `failed_after_recovery`, show the original event still has no SQL row.
5. **Phone:** Click **Download evidence** and save `F02-run1.txt`. Click **Reset
   this run**, choose **OK**, repeat steps 2–4, then download `F02-run2.txt`.

Say: **the failed event is missed unless an explicit replay is performed and
verified**. A fresh event succeeding does not prove that the failed event was
recovered.

### F-03: Invalid numeric value — Thein

**AC-15 · S09-C25 · S09-R25 · S09-X25**

1. **Thein:** Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **F-03 · C25 · Invalid numeric value**, then click **Run selected case**.
3. Open **Observed evidence**. Under `sent` or `observations`, show event
   `s09-failure-03` and `value: "not-a-number"`.
4. Show the rejection reason in `trace`, `raw: null` and an empty `sql` list.
5. **Phone:** Click **Download evidence** and save `F03-run1.txt`. Click **Reset
   this run**, choose **OK**, repeat steps 2–4, then download `F03-run2.txt`.

This is a derived invalid input; the original X25 fixture remains unchanged.

### F-04: SQL read failure — Aung

**AC-16 · S09-C26 · S09-R26 · S09-X26**

1. **Aung:** Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **F-04 · C26 · SQL read failure and recovery**, then click **Run
   selected case**.
3. Open **Observed evidence**. Under `evidence`, show the stored raw and SQL
   rows for `s09-failure-04`.
4. Show `read_failure` with the safe HTTP `503` message. Then show
   `read_after_recovery` containing the **same event ID**.
5. **Phone:** Click **Download evidence** and save `F04-run1.txt`. Click **Reset
   this run**, choose **OK**, repeat steps 2–4, then download `F04-run2.txt`.

This demonstration injects a failure at the API's SQL read boundary for one
request. It does **not** stop PostgreSQL or prove a database restart. Explain
that distinction when presenting the result.

## 12. Finish, limitations and cleanup

- Perform the required adjacent-boundary checks and two clean end-to-end runs;
  download each observation before resetting. The guided runner does not
  automatically perform the complete assessment or save the group evidence.
- The default UI does not display complete container logs or all service
  statuses. Collect any missing logs, service status, API and post-recovery
  evidence separately as required by the scenario and rubric.
- Phone coordinates the final evidence, reproducibility, actual development
  hours and unsupported cost inputs; every member records their own contribution
  and material AI use. Explain data access, retention, deletion and PDPA rights
  in the group answer.
- Only after the presentation, stop the stack from the project folder:

  ```sh
  docker compose --env-file .env.s09 down
  ```

  This retains the database. Do not delete shared volumes. Disable the two test
  flags before using the stack outside this controlled synthetic demonstration.

### If something goes wrong

| Symptom | Action |
| --- | --- |
| Page unavailable | Confirm that initial Docker startup finished and open the URL above. |
| Operator action denied | Enter the configured operator token privately; a viewer token cannot run cases. |
| Demo endpoint disabled | Set both demo flags as shown and recreate the stack before presenting. |
| Observer not connected | Check the selected broker and network. Wait for connection; record external broker failure as blocked if unresolved. |
| Event already exists | Download existing evidence, then confirm **Reset this run**. |
| No state confirmation | Wait for the timeout; report the missing report, not a successful command. |
| Empty readings after reset | Wait up to 15 seconds for simulator telemetry, then click **Refresh**. |
