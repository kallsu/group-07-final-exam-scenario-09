"""PostgreSQL persistence for Scenario 09."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from s09.rules import tank_balance


class S09Repository:
    def __init__(self, database_url: str | None = None):
        self.database_url = database_url or os.getenv("DATABASE_URL")
        if not self.database_url:
            raise RuntimeError("DATABASE_URL is required")

    def connection(self):
        return psycopg.connect(self.database_url, row_factory=dict_row, connect_timeout=5)

    def ensure_schema(self, sql_path: str | None = None) -> None:
        path = Path(sql_path) if sql_path else Path(__file__).resolve().parents[1] / "database" / "s09.sql"
        if not path.is_file():
            path = Path("/app/database/s09.sql")
        with self.connection() as conn:
            conn.execute(path.read_text(encoding="utf-8"))

    def record_trace(
        self,
        run_id: str,
        event_id: str | None,
        device_id: str | None,
        stage: str,
        outcome: str,
        error: Exception | None = None,
        safe_message: str | None = None,
    ) -> None:
        safe_message = safe_message or (f"{stage} failed ({type(error).__name__})" if error else None)
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO s09_ingestion_trace
                    (run_id, event_id, device_id, stage, outcome, error_type, safe_message)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    run_id,
                    event_id,
                    device_id,
                    stage,
                    outcome,
                    type(error).__name__ if error else None,
                    safe_message,
                ),
            )

    @staticmethod
    def _insert_raw(conn, event: dict[str, Any]) -> bool:
        row = conn.execute(
            """
            INSERT INTO s09_raw_events
                (run_id, event_id, device_id, observed_at, raw_payload)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (run_id, event_id) DO NOTHING
            RETURNING event_id
            """,
            (
                event["run_id"],
                event["event_id"],
                event["device_id"],
                event["observed_at"],
                Jsonb(event["raw_event"]),
            ),
        ).fetchone()
        return row is not None

    def save_raw(self, event: dict[str, Any]) -> bool:
        with self.connection() as conn:
            return self._insert_raw(conn, event)

    def _consume_typed_write_fault(self, run_id: str, event_id: str) -> bool:
        with self.connection() as conn:
            row = conn.execute(
                """
                UPDATE s09_fault_injections
                SET consumed = TRUE
                WHERE run_id = %s AND event_id = %s
                  AND fault_type = 'typed_write' AND consumed = FALSE
                RETURNING event_id
                """,
                (run_id, event_id),
            ).fetchone()
        return row is not None

    @staticmethod
    def telemetry_status(event: dict[str, Any], pressure_kpa: object | None = None) -> str:
        metric = event["metric"]
        value = Decimal(str(event["numeric_value"]))
        if metric == "tank_level" and value >= 900:
            return "inlet_closed"
        if metric == "oil_temperature" and value > 40:
            return "cooling_required"
        if metric == "flow_rate" and value < 20:
            if pressure_kpa is not None and Decimal(str(pressure_kpa)) > 300:
                return "safety_shutdown"
            return "pump_increase_required"
        if metric == "pressure" and value > 300:
            return "safety_valve_close_required"
        return "normal"

    def save_processed_batch(self, events: list[dict[str, Any]]) -> bool:
        if not events:
            raise ValueError("at least one normalised telemetry event is required")
        first = events[0]
        identity = (first["run_id"], first["event_id"], first["device_id"])
        if any((event["run_id"], event["event_id"], event["device_id"]) != identity for event in events):
            raise ValueError("a telemetry batch must share run, event and device IDs")
        if len({event["metric"] for event in events}) != len(events):
            raise ValueError("a telemetry batch cannot repeat a metric")

        fail_id = os.getenv("S09_FAIL_TYPED_WRITE_EVENT_ID")
        if fail_id == first["event_id"] or self._consume_typed_write_fault(first["run_id"], first["event_id"]):
            raise RuntimeError("Injected Scenario 09 typed SQL write failure")

        with self.connection() as conn:
            inserted = True
            pressure_kpa = next(
                (event["numeric_value"] for event in events if event["metric"] == "pressure"),
                None,
            )
            for event in events:
                if event["metric"] == "flow_rate" and pressure_kpa is None:
                    pressure_row = conn.execute(
                        """
                        SELECT numeric_value
                        FROM s09_telemetry
                        WHERE run_id = %s AND tank_id = %s AND metric = 'pressure'
                        ORDER BY observed_at DESC, processed_at DESC
                        LIMIT 1
                        """,
                        (event["run_id"], event["tank_id"]),
                    ).fetchone()
                    if pressure_row is not None:
                        pressure_kpa = pressure_row["numeric_value"]
                inlet_closed = event["metric"] == "tank_level" and Decimal(
                    str(event["numeric_value"])
                ) >= 900
                row = conn.execute(
                    """
                    INSERT INTO s09_telemetry
                        (run_id, event_id, tank_id, metric, numeric_value, unit, status,
                         inlet_closed, observed_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (run_id, event_id, metric) DO NOTHING
                    RETURNING event_id
                    """,
                    (
                        event["run_id"],
                        event["event_id"],
                        event["tank_id"],
                        event["metric"],
                        event["numeric_value"],
                        event["unit"],
                        self.telemetry_status(event, pressure_kpa),
                        inlet_closed,
                        event["observed_at"],
                    ),
                ).fetchone()
                inserted = inserted and row is not None
        return inserted

    def save_telemetry_batch(self, events: list[dict[str, Any]]) -> str:
        if not events:
            raise ValueError("at least one normalised telemetry event is required")
        first = events[0]
        identity = (first["run_id"], first["event_id"], first["device_id"])
        if any((event["run_id"], event["event_id"], event["device_id"]) != identity for event in events):
            raise ValueError("a telemetry batch must share run, event and device IDs")
        if not self.save_raw(first):
            return "duplicate"
        self.save_processed_batch(events)
        return "inserted"

    def save_telemetry(self, event: dict[str, Any]) -> str:
        return self.save_telemetry_batch([event])

    def list_tanks(self):
        with self.connection() as conn:
            return conn.execute(
                "SELECT tank_id, opening_volume_l, capacity_l FROM s09_tanks ORDER BY tank_id"
            ).fetchall()

    def latest_telemetry(self, run_id: str, tank_id: str, limit: int = 100):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT DISTINCT ON (metric)
                    run_id, event_id, tank_id, metric, numeric_value, unit, status,
                    inlet_closed, observed_at
                FROM s09_telemetry
                WHERE run_id = %s AND tank_id = %s
                ORDER BY metric, observed_at DESC, event_id DESC
                LIMIT %s
                """,
                (run_id, tank_id, limit),
            ).fetchall()

    def event_telemetry(self, run_id: str, event_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT run_id, event_id, tank_id, metric, numeric_value, unit,
                       status, inlet_closed, observed_at
                FROM s09_telemetry
                WHERE run_id = %s AND event_id = %s
                ORDER BY metric
                """,
                (run_id, event_id),
            ).fetchall()

    def raw_event(self, run_id: str, event_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT run_id, event_id, device_id, observed_at, received_at, raw_payload
                FROM s09_raw_events
                WHERE run_id = %s AND event_id = %s
                """,
                (run_id, event_id),
            ).fetchone()

    def event_trace(self, run_id: str, event_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT stage, outcome, occurred_at, error_type, safe_message
                FROM s09_ingestion_trace
                WHERE run_id = %s AND event_id = %s
                ORDER BY trace_id
                """,
                (run_id, event_id),
            ).fetchall()

    def event_movements(self, run_id: str, event_id: str):
        with self.connection() as conn:
            transactions = conn.execute(
                """SELECT transaction_id, event_id, tank_id, kind, volume_l, status, created_at
                   FROM s09_transactions WHERE run_id = %s AND event_id = %s ORDER BY created_at""",
                (run_id, event_id),
            ).fetchall()
            discrepancies = conn.execute(
                """SELECT transaction_id, event_id, registered_volume_l, metered_volume_l,
                          threshold_l, difference_l, alert, status, created_at
                   FROM s09_discrepancies WHERE run_id = %s AND event_id = %s""",
                (run_id, event_id),
            ).fetchall()
        return {"transactions": transactions, "discrepancies": discrepancies}

    @staticmethod
    def _volume(value: object, field: str) -> Decimal:
        if type(value) not in (int, float, Decimal):
            raise ValueError(f"{field} must be numeric")
        try:
            volume = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError(f"{field} must be numeric") from exc
        if not volume.is_finite() or volume < 0:
            raise ValueError(f"{field} must be a finite non-negative number")
        return volume

    def add_transaction(
        self,
        run_id: str,
        transaction_id: str,
        event_id: str,
        tank_id: str,
        kind: str,
        volume_l: float,
        raw_payload: dict[str, Any] | None = None,
    ):
        if kind not in ("receipt", "dispatch"):
            raise ValueError("kind must be receipt or dispatch")
        volume = self._volume(volume_l, "volume_l")
        if volume <= 0:
            raise ValueError("volume_l must be positive")
        now = datetime.now(timezone.utc)
        raw_event = {
            "run_id": run_id,
            "event_id": event_id,
            "device_id": "TANK-01",
            "observed_at": now,
            "raw_event": raw_payload,
        }
        with self.connection() as conn:
            tank = conn.execute(
                """
                SELECT opening_volume_l, capacity_l
                FROM s09_tanks WHERE tank_id = %s
                FOR UPDATE
                """,
                (tank_id,),
            ).fetchone()
            if tank is None:
                raise KeyError("Tank not found")
            totals = conn.execute(
                """
                SELECT
                    COALESCE(SUM(volume_l) FILTER (WHERE kind = 'receipt'), 0) AS receipts_l,
                    COALESCE(SUM(volume_l) FILTER (WHERE kind = 'dispatch'), 0) AS dispatches_l
                FROM s09_transactions
                WHERE run_id = %s AND tank_id = %s
                """,
                (run_id, tank_id),
            ).fetchone()
            available = tank_balance(
                tank["opening_volume_l"],
                totals["receipts_l"],
                totals["dispatches_l"],
            )
            if kind == "dispatch" and volume > available:
                raise ValueError("dispatch volume exceeds available tank balance")
            if kind == "receipt" and tank["capacity_l"] is not None and available + volume > tank["capacity_l"]:
                raise ValueError("receipt volume exceeds tank capacity")
            if raw_payload is not None:
                self._insert_raw(conn, raw_event)
            row = conn.execute(
                """
                INSERT INTO s09_transactions
                    (run_id, transaction_id, event_id, tank_id, kind, volume_l, status)
                VALUES (%s, %s, %s, %s, %s, %s, 'registered')
                ON CONFLICT (run_id, transaction_id) DO NOTHING
                RETURNING run_id, transaction_id, event_id, tank_id, kind,
                          volume_l, status, created_at
                """,
                (run_id, transaction_id, event_id, tank_id, kind, volume),
            ).fetchone()
            if row is None:
                raise FileExistsError("transaction_id already exists in this run")
        return row

    def inject_typed_write_failure(self, run_id: str, event_id: str) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO s09_fault_injections (run_id, event_id, fault_type, consumed)
                VALUES (%s, %s, 'typed_write', FALSE)
                ON CONFLICT (run_id, event_id, fault_type)
                DO UPDATE SET consumed = FALSE, created_at = now()
                """,
                (run_id, event_id),
            )

    def transactions(self, run_id: str, tank_id: str | None = None):
        query = """
            SELECT run_id, transaction_id, event_id, tank_id, kind, volume_l, status, created_at
            FROM s09_transactions WHERE run_id = %s
        """
        params: list[Any] = [run_id]
        if tank_id is not None:
            query += " AND tank_id = %s"
            params.append(tank_id)
        query += " ORDER BY created_at, transaction_id"
        with self.connection() as conn:
            return conn.execute(query, params).fetchall()

    def balance(self, run_id: str, tank_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT
                    t.opening_volume_l
                        + COALESCE(SUM(CASE
                            WHEN x.kind = 'receipt' THEN x.volume_l
                            WHEN x.kind = 'dispatch' THEN -x.volume_l
                        END), 0) AS current_balance_l,
                    t.opening_volume_l,
                    COALESCE(SUM(x.volume_l) FILTER (WHERE x.kind = 'receipt'), 0) AS receipts_l,
                    COALESCE(SUM(x.volume_l) FILTER (WHERE x.kind = 'dispatch'), 0) AS dispatches_l
                FROM s09_tanks AS t
                LEFT JOIN s09_transactions AS x
                    ON x.tank_id = t.tank_id AND x.run_id = %s
                WHERE t.tank_id = %s
                GROUP BY t.tank_id, t.opening_volume_l
                """,
                (run_id, tank_id),
            ).fetchone()

    def add_discrepancy(
        self,
        run_id: str,
        transaction_id: str,
        event_id: str,
        registered: float,
        metered: float,
        threshold: float,
        raw_payload: dict[str, Any] | None = None,
    ):
        registered_volume = self._volume(registered, "registered_volume_l")
        metered_volume = self._volume(metered, "metered_volume_l")
        threshold_volume = self._volume(threshold, "threshold_l")
        difference = abs(registered_volume - metered_volume)
        observed_at = datetime.now(timezone.utc)
        with self.connection() as conn:
            if raw_payload is not None:
                self._insert_raw(
                    conn,
                    {
                        "run_id": run_id,
                        "event_id": event_id,
                        "device_id": "TANK-01",
                        "observed_at": observed_at,
                        "raw_event": raw_payload,
                    },
                )
            return conn.execute(
                """
                INSERT INTO s09_discrepancies
                    (run_id, transaction_id, event_id, registered_volume_l, metered_volume_l,
                     threshold_l, difference_l, alert, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'checked')
                ON CONFLICT (run_id, transaction_id) DO UPDATE SET
                    event_id = EXCLUDED.event_id,
                    registered_volume_l = EXCLUDED.registered_volume_l,
                    metered_volume_l = EXCLUDED.metered_volume_l,
                    threshold_l = EXCLUDED.threshold_l,
                    difference_l = EXCLUDED.difference_l,
                    alert = EXCLUDED.alert,
                    status = 'checked',
                    created_at = now()
                RETURNING run_id, transaction_id, event_id, registered_volume_l,
                          metered_volume_l, threshold_l, difference_l, alert, status, created_at
                """,
                (
                    run_id,
                    transaction_id,
                    event_id,
                    registered_volume,
                    metered_volume,
                    threshold_volume,
                    difference,
                    difference > threshold_volume,
                ),
            ).fetchone()

    def discrepancies(self, run_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT run_id, transaction_id, event_id, registered_volume_l,
                       metered_volume_l, threshold_l, difference_l, alert, status, created_at
                FROM s09_discrepancies
                WHERE run_id = %s
                ORDER BY created_at DESC
                """,
                (run_id,),
            ).fetchall()

    def create_command(
        self, run_id: str, command_id: str, device_id: str, actuator_id: str, command: str
    ):
        with self.connection() as conn:
            return conn.execute(
                """
                INSERT INTO s09_commands
                    (run_id, command_id, device_id, actuator_id, command, state)
                VALUES (%s, %s, %s, %s, %s, 'accepted')
                RETURNING run_id, command_id, device_id, actuator_id, command,
                          state, reported_state, simulated_effect, requested_at, reported_at
                """,
                (run_id, command_id, device_id, actuator_id, command),
            ).fetchone()

    def mark_command_failed(self, run_id: str, command_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                UPDATE s09_commands SET state = 'publication_failed'
                WHERE run_id = %s AND command_id = %s
                RETURNING run_id, command_id, state
                """,
                (run_id, command_id),
            ).fetchone()

    def confirm_command(self, report: dict[str, Any]):
        from s09.contracts import ACTUATOR_BY_COMMAND

        with self.connection() as conn:
            expected = conn.execute(
                """
                SELECT actuator_id, command, state
                FROM s09_commands
                WHERE run_id = %s AND command_id = %s AND device_id = %s
                FOR UPDATE
                """,
                (report["run_id"], report["command_id"], report["device_id"]),
            ).fetchone()
            if expected is None or expected["state"] != "accepted":
                return None
            expected_actuator, expected_state = ACTUATOR_BY_COMMAND[expected["command"]]
            if report.get("actuator_id") != expected_actuator:
                return None
            if report.get("reported_state") != expected_state:
                return None
            return conn.execute(
                """
                UPDATE s09_commands
                SET state = 'confirmed', reported_state = %s, simulated_effect = %s,
                    reported_at = now()
                WHERE run_id = %s AND command_id = %s AND device_id = %s
                RETURNING run_id, command_id, device_id, actuator_id, command,
                          state, reported_state, simulated_effect, requested_at, reported_at
                """,
                (
                    report["reported_state"],
                    report.get("simulated_effect"),
                    report["run_id"],
                    report["command_id"],
                    report["device_id"],
                ),
            ).fetchone()

    def get_command(self, run_id: str, command_id: str):
        with self.connection() as conn:
            return conn.execute(
                """
                SELECT run_id, command_id, device_id, actuator_id, command, state,
                       reported_state, simulated_effect, requested_at, reported_at
                FROM s09_commands WHERE run_id = %s AND command_id = %s
                """,
                (run_id, command_id),
            ).fetchone()

    def reset_run(self, run_id: str) -> None:
        with self.connection() as conn:
            for table in (
                "s09_discrepancies",
                "s09_transactions",
                "s09_commands",
                "s09_telemetry",
                "s09_raw_events",
                "s09_ingestion_trace",
                "s09_fault_injections",
            ):
                conn.execute(f"DELETE FROM {table} WHERE run_id = %s", (run_id,))
