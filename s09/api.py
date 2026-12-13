"""FastAPI application for the S09 extension; baseline /api/v1 remains separate."""
from __future__ import annotations
from contextlib import asynccontextmanager
import os
import math
from fastapi import FastAPI, APIRouter, Body, Depends, HTTPException
from fastapi.responses import JSONResponse
import psycopg
from s09.auth import require_operator
from s09.mqtt import S09Mqtt
from s09.repository import S09Repository
from s09.service import S09Service
from s09.demo import DemoObserver, fixture_payload


def create_app(repository=None, mqtt_transport=None, service=None):
    repo = repository or S09Repository()
    mqtt_client = mqtt_transport or S09Mqtt(on_state=lambda report: None)
    svc = service or S09Service(repo, mqtt_client)
    demo = DemoObserver(svc.run_id)

    def require_demo():
        if os.getenv("S09_ENABLE_BROWSER_DEMO", "false").lower() != "true":
            raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Browser demo is disabled."})

    @asynccontextmanager
    async def lifespan(app):
        repo.ensure_schema()
        if mqtt_transport is None:
            mqtt_client.on_state = svc.receive_state
            mqtt_client.start()
        if os.getenv("S09_ENABLE_BROWSER_DEMO", "false").lower() == "true":
            demo.start()
        try:
            yield
        finally:
            if os.getenv("S09_ENABLE_BROWSER_DEMO", "false").lower() == "true":
                demo.stop()
            if mqtt_transport is None:
                mqtt_client.stop()

    app = FastAPI(title="Scenario 09 Oil Registration API", version="1.0.0", lifespan=lifespan)
    router = APIRouter(prefix="/api")

    @router.get("/health")
    def health():
        repo.list_tanks()
        return {"status": "ok", "scenario": "S09"}

    @router.get("/tanks")
    def tanks():
        return svc.tanks()

    @router.get("/tanks/{tank_id}/telemetry")
    def telemetry(tank_id: str):
        return svc.telemetry(tank_id)

    @router.get("/tanks/{tank_id}/balance")
    def balance(tank_id: str):
        return svc.balance(tank_id)

    @router.get("/transactions")
    def transactions(tank_id: str | None = None):
        return svc.transactions(tank_id)

    @router.post("/transactions/receipts", status_code=201)
    def receipt(payload: object = Body(...), role: str = Depends(require_operator)):
        return svc.add_transaction(payload, "receipt")

    @router.post("/transactions/dispatches", status_code=201)
    def dispatch(payload: object = Body(...), role: str = Depends(require_operator)):
        return svc.add_transaction(payload, "dispatch")

    @router.get("/discrepancies")
    def discrepancies():
        return svc.discrepancies()

    @router.post("/discrepancies/compare", status_code=201)
    def compare(payload: object = Body(...), role: str = Depends(require_operator)):
        return svc.create_discrepancy(payload)

    @router.post("/devices/{device_id}/commands", status_code=202)
    def command(device_id: str, payload: object = Body(...), role: str = Depends(require_operator)):
        return svc.command(device_id, payload)

    @router.get("/commands/{command_id}")
    def command_status(command_id: str):
        result = svc.get_command(command_id)
        if result is None:
            raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Command not found."})
        return result

    @router.post("/testing/faults/sql-write", status_code=201)
    def inject_sql_write_fault(payload: object = Body(...), role: str = Depends(require_operator)):
        if os.getenv("S09_ENABLE_FAULT_INJECTION", "false").lower() != "true":
            raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Testing endpoint is disabled."})
        if type(payload) is not dict or type(payload.get("event_id")) is not str or not payload["event_id"].strip():
            raise ValueError("event_id is required")
        return svc.inject_typed_write_failure(payload["event_id"])

    @router.get("/testing/demo")
    def demo_status(role: str = Depends(require_operator)):
        require_demo()
        return {"run_id": svc.run_id, "observer_connected": demo.connected.is_set(),
                "broker": f"{os.getenv('S09_MQTT_HOST', 'public-broker')}:{os.getenv('S09_MQTT_PORT', '1883')}"}

    @router.post("/testing/fixtures/{fixture_id}")
    def inject_fixture(fixture_id: str, payload: object = Body(default={}), role: str = Depends(require_operator)):
        require_demo()
        if not isinstance(payload, dict) or set(payload) - {"variant", "duplicate", "event_id", "value"}:
            raise ValueError("Invalid fixture options")
        allowed = {"S09-X01", "S09-X02", "S09-X03", "S09-X04", "S09-X09",
                   "S09-X20", "S09-X21", "S09-X23", "S09-X24", "S09-X25", "S09-X26"}
        if fixture_id not in allowed:
            raise ValueError("Fixture is not a telemetry demonstration")
        event = fixture_payload(fixture_id, svc.run_id, payload.get("variant"))
        if "value" in payload:
            value = payload["value"]
            if fixture_id not in {"S09-X01", "S09-X02", "S09-X03", "S09-X04"}:
                raise ValueError("Custom values require a single-metric fixture")
            try:
                valid_value = type(value) in (int, float) and math.isfinite(value) and value >= 0
            except OverflowError:
                valid_value = False
            if not valid_value:
                raise ValueError("value must be a finite non-negative number")
            event["value"] = value
        if "event_id" in payload:
            event_id = payload["event_id"]
            if not isinstance(event_id, str) or not event_id.strip() or len(event_id) > 128:
                raise ValueError("event_id must be a non-empty string no longer than 128 characters")
            event["event_id"] = event_id
        duplicate = payload.get("duplicate", False)
        if type(duplicate) is not bool:
            raise ValueError("duplicate must be a boolean")
        topic = demo.publish(event, count=2 if duplicate else 1)
        return {"fixture_id": fixture_id, "event_id": event["event_id"], "topic": topic, "payload": event}

    @router.get("/testing/events/{event_id}")
    def event_evidence(event_id: str, role: str = Depends(require_operator)):
        require_demo()
        return {"run_id": svc.run_id, "event_id": event_id,
                "observations": demo.observations(event_id),
                "raw": repo.raw_event(svc.run_id, event_id),
                "sql": repo.event_telemetry(svc.run_id, event_id),
                "movements": repo.event_movements(svc.run_id, event_id),
                "trace": repo.event_trace(svc.run_id, event_id)}

    @router.get("/testing/read-probe/{event_id}")
    def read_probe(event_id: str, fail: bool = False, role: str = Depends(require_operator)):
        require_demo()
        if fail:
            raise psycopg.OperationalError("Injected demo read failure")
        return {"event_id": event_id, "items": repo.event_telemetry(svc.run_id, event_id)}

    @router.post("/testing/reset")
    def reset_demo(role: str = Depends(require_operator)):
        require_demo()
        demo.reset_simulator()
        repo.reset_run(svc.run_id)
        demo.clear()
        return {"run_id": svc.run_id, "result": "reset"}

    app.include_router(router)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        detail = exc.detail if isinstance(exc.detail, dict) else {"code": "request_error", "message": str(exc.detail)}
        return JSONResponse(status_code=exc.status_code, content={"error": detail})

    @app.exception_handler(ValueError)
    async def value_error(request, exc):
        return JSONResponse(status_code=400, content={"error": {"code": "invalid_input", "message": str(exc)}})

    @app.exception_handler(KeyError)
    async def not_found_error(request, exc):
        return JSONResponse(status_code=404, content={"error": {"code": "not_found", "message": str(exc).strip("'")}})

    @app.exception_handler(FileExistsError)
    async def conflict_error(request, exc):
        return JSONResponse(status_code=409, content={"error": {"code": "conflict", "message": str(exc)}})

    @app.exception_handler(ConnectionError)
    async def mqtt_error(request, exc):
        return JSONResponse(status_code=503, content={"error": {"code": "mqtt_unavailable", "message": "MQTT or the simulator is unavailable; check the service and retry."}})

    @app.exception_handler(psycopg.Error)
    async def database_error(request, exc):
        return JSONResponse(status_code=503, content={"error": {"code": "database_unavailable", "message": "Oil registration data is temporarily unavailable."}})

    return app

app = create_app()
