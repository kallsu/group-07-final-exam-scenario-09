"""FastAPI application for the S09 extension; baseline /api/v1 remains separate."""
from __future__ import annotations
from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, APIRouter, Body, Depends, HTTPException
from fastapi.responses import JSONResponse
import psycopg
from s09.auth import require_operator
from s09.mqtt import S09Mqtt
from s09.repository import S09Repository
from s09.service import S09Service


def create_app(repository=None, mqtt_transport=None, service=None):
    repo = repository or S09Repository()
    mqtt_client = mqtt_transport or S09Mqtt(on_state=lambda report: None)
    svc = service or S09Service(repo, mqtt_client)

    @asynccontextmanager
    async def lifespan(app):
        repo.ensure_schema()
        if mqtt_transport is None:
            mqtt_client.on_state = svc.receive_state
            mqtt_client.start()
        try:
            yield
        finally:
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
        return JSONResponse(status_code=503, content={"error": {"code": "mqtt_unavailable", "message": "Device command could not be published."}})

    @app.exception_handler(psycopg.Error)
    async def database_error(request, exc):
        return JSONResponse(status_code=503, content={"error": {"code": "database_unavailable", "message": "Oil registration data is temporarily unavailable."}})

    return app

app = create_app()
