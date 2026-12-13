# Phone Myat Htut — Demonstration Guide

**Student ID:** 6704864004  
**Role:** W5/W6 — integration, recovery, reproducibility and cost  
**Your demonstrations:** startup, introduction, C21, C30, evidence collection
and coordination of all failure reruns.

The full team script is in [BROWSER-DEMONSTRATION-GUIDE.md](../BROWSER-DEMONSTRATION-GUIDE.md).

## 1. Prepare and start before the audience arrives

1. Open Docker Desktop and wait until Docker is running.
2. In the project folder, copy `.env.s09.example` to `.env.s09` using your
   editor or file manager. Set:

   ```dotenv
   S09_RUN_ID=replace-with-a-fresh-synthetic-run-id
   S09_OPERATOR_TOKEN=replace-with-a-private-random-operator-token
   S09_VIEWER_TOKEN=replace-with-a-different-private-random-viewer-token
   S09_ENABLE_FAULT_INJECTION=true
   S09_ENABLE_BROWSER_DEMO=true
   ```

3. Use a fresh run ID containing only letters, numbers, underscores or hyphens.
   Use separate private tokens. Do not commit `.env.s09`, show the tokens on
   screen, or send tokens over MQTT.
4. Open a terminal in the project folder and start the **local diagnostic**
   stack:

   ```sh
   docker compose --env-file .env.s09 up --build --wait
   ```

5. Open <http://127.0.0.1:18080/s09.html>. Under **Operator access**, enter the
   private operator token. Keep it out of screenshots.
6. Show the mobile layout using browser responsive/device mode at **390 CSS
   pixels**. The default site is loopback-only; a physical phone needs a
   separately secured network configuration.
7. During the presentation, use the browser; no fixture, MQTT or SQL terminal
   commands are needed for the guided cases.

### For assessed public-broker evidence

The local stack is for practice. With a fresh run ID, start the required
`test.mosquitto.org:1883` configuration instead:

```sh
docker compose --env-file .env.s09 -f compose.yaml -f compose.s09.external.yaml up --build --wait
```

In **Observed evidence**, verify the broker and scoped
`128-354/s09/{run_id}/...` topic. If the external broker or observer does not
connect, record the case as blocked. Do not present local results as a
successful public-broker run.

## 2. Introduce the project

Say:

> This synthetic oil depot uses an MQTT simulator, ingestion, raw and processed
> PostgreSQL records, an API and a mobile-friendly dashboard. We will demonstrate
> all seven user stories and four failures.

1. Click **Live tank** and point to **Current tank readings**.
2. Click **Movements** and point to **Tank balance**, then scroll to
   **Transaction history** and **Discrepancy alerts**.
3. Click **Controls** and point to **Remote equipment controls**.
4. Click **Demonstration** and hand over to Aung for C20.

## 3. Coordinate evidence and handovers

For each presenter's fixed case:

1. Before reset, ask the presenter whether the previous evidence was saved.
2. The presenter clicks **Reset this run**, chooses **OK**, and waits for reset.
   It deletes only the configured run's S09 data. Do not reset a shared run.
3. The presenter selects the case under **User story or failure**, clicks
   **Run selected case**, and explains the actual result.
4. Open **Observed evidence**, click **Download evidence**, and save or rename
   the default `s09-observed-evidence.txt` before downloading the next case.
   Use names such as `C20-run1.txt` or `F01-run2.txt`.
5. Save relevant screenshots. The independent browser observer retains only
   the latest 500 messages and loses them after reset or API restart.
6. Record the member, run ID, broker, topic, timestamp, case, requirement,
   fixture, event/command ID, expected and observed results, recovery and rerun.

For each F-01–F-04 failure, collect **run 1**, reset and confirm **OK**, ask
the lead to repeat the same case, and collect **run 2**. Do not mark an error or
timeout as a pass. Browser evidence does not include every required service log
or status; collect missing assessment evidence separately.

## 4. Missing numeric value

**US-06 · AC-12 · S09-C21 · S09-R21 · S09-X21**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Under **User story or failure**, select **US-06 · C21 · Missing value**.
3. Click **Run selected case** and wait for completion.
4. Open **Observed evidence**. Show `s09-bad-01` under `observations`, the
   rejection reason in `trace`, `raw: null` and an empty `sql` list.
5. Click **Download evidence** and save `C21-run1.txt`.

Say: “The missing numeric value is rejected before raw and processed records
are created.” The browser derives a missing-value input from X21; it does not
change the fixture file.

## 5. Time study: manual versus prototype

**US-07 · AC-17 · S09-C30 · S09-R30 · S09-X30 and S09-X31**

1. Choose the **same operator** for both trials. Prepare manual reconciliation
   materials and the same task presentation; do not reveal the answer before
   timing.
2. Before timing, click **Reset this run**, choose **OK**, select
   **US-04 · C08 · Discrepancy alert**, and click **Run selected case**. Wait
   for completion. This prepares `TX-01` for the prototype; keep the answer out
   of the operator's view during preparation and the manual trial.
3. Click **Time study**. Under **1. Manual baseline**, click **Start baseline**.
   The task appears and the clock starts. The operator performs the manual
   check.
4. When the operator answers, click **Stop after correct answer** in the
   **Manual baseline** card. Choose **OK** only if the answer is correct;
   otherwise cancel and let the trial continue.
5. Under **2. Prototype**, click **Start prototype**. The identical task appears
   and the clock starts. The same operator clicks **Movements**, scrolls down,
   and finds `TX-01` under **Discrepancy alerts**.
6. When the operator answers, click **Time study**, then **Stop after correct
   answer** in the **Prototype** card. Confirm **OK** only for a correct answer.
7. Correct answer for both: `TX-01` has a **10 L discrepancy alert**
   (`100 − 90 = 10`, greater than 5). Show both observed seconds and
   **prototype minus baseline**.
8. Click **Download measured results**. Transfer the actual measurements to
   [cost-benefit evidence](../evidence/cost-benefit.yml). Do not invent timings
   or projections; annual net and payback remain null without supported data.

## 6. Coordinate the four failures

| Lead | Select under **User story or failure** | Main result to record |
| --- | --- | --- |
| Sai | **F-01 · C23 · Duplicate delivery** | Two MQTT observations; one raw and one SQL row; duplicate trace. |
| Zay | **F-02 · C24 · SQL write failure and recovery** | Failed ID raw-only; fresh ID raw and SQL; failed ID remains missed without verified replay. |
| Thein | **F-03 · C25 · Invalid numeric value** | Rejection reason; no raw or SQL row. |
| Aung | **F-04 · C26 · SQL read failure and recovery** | Safe 503, then the same event readable. |

For each row, let the lead run the case, click **Download evidence**, rename it
for run 1, reset and confirm **OK**, repeat the same case, then download run 2.
Follow the [failure runbook](../integration/FAILURE_RUNBOOK.md) for all required
service status, log and post-recovery evidence.

F-04 injects a one-request failure at the API's SQL read boundary. It does
**not** stop PostgreSQL or prove a database restart.

## 7. Finish and stop

1. Coordinate the adjacent-boundary checks and two clean end-to-end runs.
   Download evidence before every reset.
2. Make sure each member records their own contribution and material AI use.
   Coordinate actual development hours, cost sources, data handling and PDPA
   information for the group record. Do not claim unobserved evidence.
3. After the presentation, stop the stack from the project folder:

   ```sh
   docker compose --env-file .env.s09 down
   ```

   This retains the database. Do not delete shared volumes. Disable the two test
   flags before using the stack outside the controlled synthetic demonstration.
