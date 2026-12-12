-- Scenario 09 extension. Existing Lesson 11 tables remain unchanged.
-- Source event IDs are TEXT to preserve the published fixture identifiers.
-- Scenario 09 extension; preserves all Lesson 11 tables.
-- Fixture event IDs are TEXT (e.g. s09-trace-01), not UUIDs.
CREATE TABLE
    IF NOT EXISTS s09_tanks (
        tank_id TEXT PRIMARY KEY,
        opening_volume_l NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (opening_volume_l >= 0),
        capacity_l NUMERIC(12, 2) CHECK (
            capacity_l IS NULL
            OR capacity_l > 0
        ),
        created_at TIMESTAMPTZ NOT NULL DEFAULT now ()
    );

INSERT INTO
    s09_tanks (tank_id, opening_volume_l, capacity_l)
VALUES
    ('TANK-01', 500, 1000) ON CONFLICT (tank_id) DO NOTHING;

-- Raw event insertion is committed separately from typed processing for S09-C24/F-02.
CREATE TABLE
    IF NOT EXISTS s09_raw_events (
        run_id TEXT NOT NULL,
        event_id TEXT NOT NULL,
        device_id TEXT NOT NULL,
        observed_at TIMESTAMPTZ NOT NULL,
        received_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        raw_payload JSONB NOT NULL,
        PRIMARY KEY (run_id, event_id)
    );

CREATE TABLE
    IF NOT EXISTS s09_telemetry (
        run_id TEXT NOT NULL,
        event_id TEXT NOT NULL,
        tank_id TEXT NOT NULL REFERENCES s09_tanks (tank_id),
        metric TEXT NOT NULL CHECK (
            metric IN (
                'tank_level',
                'oil_temperature',
                'flow_rate',
                'pressure'
            )
        ),
        numeric_value NUMERIC(14, 3) NOT NULL,
        unit TEXT NOT NULL CHECK (
            (
                metric = 'tank_level'
                AND unit = 'L'
            )
            OR (
                metric = 'oil_temperature'
                AND unit = 'deg C'
            )
            OR (
                metric = 'flow_rate'
                AND unit = 'L/min'
            )
            OR (
                metric = 'pressure'
                AND unit = 'kPa'
            )
        ),
        < < < < < < < HEAD = = = = = = = metric TEXT NOT NULL CHECK (
            metric IN (
                'tank_level',
                'oil_temperature',
                'flow_rate',
                'pressure'
            )
        ),
        numeric_value NUMERIC(14, 3) NOT NULL,
        unit TEXT NOT NULL CHECK (unit IN ('L', 'deg C', 'L/min', 'kPa')),
        > > > > > > > origin / TheinHtetAung -6804860006 status TEXT NOT NULL DEFAULT 'observed',
        inlet_closed BOOLEAN NOT NULL DEFAULT FALSE,
        observed_at TIMESTAMPTZ NOT NULL,
        processed_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        PRIMARY KEY (run_id, event_id, metric),
        FOREIGN KEY (run_id, event_id) REFERENCES s09_raw_events (run_id, event_id)
    );

< < < < < < < HEAD = = = = = = = > > > > > > > origin / TheinHtetAung -6804860006 CREATE INDEX IF NOT EXISTS ix_s09_telemetry_tank_metric_time ON s09_telemetry (run_id, tank_id, metric, observed_at DESC);

CREATE TABLE
    IF NOT EXISTS s09_ingestion_trace (
        trace_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        run_id TEXT NOT NULL,
        event_id TEXT,
        device_id TEXT,
        stage TEXT NOT NULL,
        outcome TEXT NOT NULL CHECK (
            outcome IN ('succeeded', 'rejected', 'duplicate', 'failed')
        ),
        outcome TEXT NOT NULL CHECK (
            outcome IN ('succeeded', 'rejected', 'duplicate', 'failed')
        ),
        occurred_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        error_type TEXT,
        safe_message TEXT
    );

CREATE INDEX IF NOT EXISTS ix_s09_ingestion_trace_event ON s09_ingestion_trace (run_id, event_id, occurred_at);

CREATE INDEX IF NOT EXISTS ix_s09_ingestion_trace_event ON s09_ingestion_trace (run_id, event_id, occurred_at);

-- Event IDs are retained on oil movements so SQL and the browser can show traceability.
CREATE TABLE
    IF NOT EXISTS s09_transactions (
        run_id TEXT NOT NULL,
        transaction_id TEXT NOT NULL,
        event_id TEXT,
        tank_id TEXT NOT NULL REFERENCES s09_tanks (tank_id),
        kind TEXT NOT NULL CHECK (kind IN ('receipt', 'dispatch')),
        kind TEXT NOT NULL CHECK (kind IN ('receipt', 'dispatch')),
        volume_l NUMERIC(12, 2) NOT NULL CHECK (volume_l > 0),
        status TEXT NOT NULL DEFAULT 'registered',
        created_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        PRIMARY KEY (run_id, transaction_id)
    );

CREATE INDEX IF NOT EXISTS ix_s09_transactions_tank_time ON s09_transactions (run_id, tank_id, created_at DESC);

CREATE TABLE
    IF NOT EXISTS s09_discrepancies (
        run_id TEXT NOT NULL,
        transaction_id TEXT NOT NULL,
        event_id TEXT,
        registered_volume_l NUMERIC(12, 2) NOT NULL CHECK (registered_volume_l >= 0),
        metered_volume_l NUMERIC(12, 2) NOT NULL CHECK (metered_volume_l >= 0),
        threshold_l NUMERIC(12, 2) NOT NULL CHECK (threshold_l >= 0),
        difference_l NUMERIC(12, 2) NOT NULL CHECK (difference_l >= 0),
        alert BOOLEAN NOT NULL,
        status TEXT NOT NULL DEFAULT 'checked',
        created_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        PRIMARY KEY (run_id, transaction_id),
        FOREIGN KEY (run_id, transaction_id) REFERENCES s09_transactions (run_id, transaction_id) REFERENCES s09_transactions (run_id, transaction_id)
    );

CREATE TABLE
    IF NOT EXISTS s09_commands (
        run_id TEXT NOT NULL,
        command_id TEXT NOT NULL,
        device_id TEXT NOT NULL,
        actuator_id TEXT NOT NULL,
        command TEXT NOT NULL,
        state TEXT NOT NULL CHECK (
            state IN (
                'accepted',
                'confirmed',
                'publication_failed',
                'timed_out'
            )
        ),
        state TEXT NOT NULL CHECK (
            state IN (
                'accepted',
                'confirmed',
                'publication_failed',
                'timed_out'
            )
        ),
        reported_state TEXT,
        simulated_effect TEXT,
        requested_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        reported_at TIMESTAMPTZ,
        PRIMARY KEY (run_id, command_id)
    );

-- Deterministic opt-in typed-write fault used only to demonstrate F-02.
CREATE TABLE
    IF NOT EXISTS s09_fault_injections (
        run_id TEXT NOT NULL,
        event_id TEXT NOT NULL,
        fault_type TEXT NOT NULL CHECK (fault_type IN ('typed_write')),
        consumed BOOLEAN NOT NULL DEFAULT FALSE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now (),
        PRIMARY KEY (run_id, event_id, fault_type)
    );