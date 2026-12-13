# Teacher Demonstration — Browser-Only Workflow

This is the short presentation version. During the demonstration, use the
browser for all project features. The only terminal commands are to start and
stop the Docker project.

## Before the teacher arrives

1. Make sure Docker Desktop is open and running.
2. In your editor, open `.env.s09` and note the value of
   `S09_OPERATOR_TOKEN`. Do not show the token to the audience or include it in
   screenshots.
3. If you want a clean balance and transaction list, remove the previous demo
   database before starting. This deletes the project's saved demo data:

   ```bash
   docker compose --env-file .env.s09 down --volumes
   ```

   This cleanup is optional. If you skip it, previous demo transactions may
   still appear.

## 1. Start the project

Open Terminal in the project folder and run:

```bash
docker compose --env-file .env.s09 up --build --wait
```

Wait for the command to finish. Then open this page in your browser:

**http://127.0.0.1:18080/s09.html**

No fixture, Python, MQTT, SQL or observer commands are needed for this browser
demonstration.

## 2. Open the dashboard

1. On the page, find **Operator access**.
2. Paste the `S09_OPERATOR_TOKEN` value you noted from `.env.s09`.
3. Click **Refresh** under **Current tank readings**.
4. If requested, resize the browser to about 390 pixels wide to show the mobile
   layout.

The simulator publishes readings automatically. Allow up to 15 seconds for a
new reading to appear, then click **Refresh** again if needed. Live readings
may differ from the fixed `900 L` example used by the command-line fixture.

Say:

> This dashboard shows current readings from a simulated oil tank. The data is
> synthetic; it is not connected to a real tank or pipeline.

## 3. Register a receipt

Under **Register a receipt**, enter:

| Field | Value |
| --- | --- |
| Transaction ID | `TX-TEACHER-RECEIPT-01` |
| Volume (L) | `100` |

Click **Register receipt**.

Show the success message and the new entry under **Transaction history**.

Say:

> I have recorded a synthetic receipt of 100 litres. The transaction is now
> visible in the history.

## 4. Register a dispatch and show the balance

Under **Register a dispatch**, enter:

| Field | Value |
| --- | --- |
| Transaction ID | `TX-TEACHER-DISPATCH-01` |
| Volume (L) | `50` |

Click **Register dispatch**, then show **Tank balance** and **Transaction
history**.

On a clean database, the expected calculation is:

```text
500 L opening + 100 L receipt - 50 L dispatch = 550 L
```

If you did not clean the database before starting, the displayed balance may
include earlier transactions.

Say:

> The system tracks receipts and dispatches and displays the resulting balance.

## 5. Show a transfer discrepancy

Under **Compare a transfer**, enter:

| Field | Value |
| --- | --- |
| Transaction ID | `TX-TEACHER-DISPATCH-01` |
| Registered volume (L) | `50` |
| Metered volume (L) | `40` |
| Threshold (L) | `5` |

Click **Calculate discrepancy**.

The comparison must use an existing dispatch transaction, and **Registered
volume** must equal the volume saved for that dispatch. Step 4 registered
`TX-TEACHER-DISPATCH-01` for `50 L`, so this example compares `50 L` registered
with `40 L` metered.

Expected result: a `10 L` difference and an **Alert**, because `10 L` is greater
than the `5 L` threshold. Show the entry in **Discrepancy alerts**.

Say:

> The metered amount differs from the registered amount by 10 litres, which is
> beyond the 5-litre threshold, so the dashboard raises an alert.

## 6. Send a simulated equipment command

Under **Remote equipment controls**, click **Close inlet** and wait for the
result.

Expected: the page shows that the command was **confirmed**, `INLET-01` reports
`closed`, and the simulated effect is that the tank level cannot increase.

Say:

> The interface waits for the simulator's separate state report. An accepted
> request alone is not treated as proof that the equipment responded.

## 7. Finish

Close with:

> This browser demonstration shows synthetic tank readings, oil movement
> registration, discrepancy detection and confirmation of a simulated
> equipment command.

When the presentation is finished, stop the project in Terminal:

```bash
docker compose --env-file .env.s09 down
```

This stops the containers and keeps the database. To stop the project and erase
its saved demo data instead, use:

```bash
docker compose --env-file .env.s09 down --volumes
```

Use the volume-removal command only when you intend to delete the saved demo
data.

## If something is not visible

- **Page does not open:** make sure the `docker compose ... up --build --wait`
  command completed successfully.
- **Readings are empty:** wait up to 15 seconds, then click **Refresh**.
- **A write action is denied:** check that you entered the operator token from
  `.env.s09`.
- **Command does not confirm:** wait for the status message. Do not describe the
  command as successful unless the dashboard says it was confirmed.
