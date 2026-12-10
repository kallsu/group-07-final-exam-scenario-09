"""Demo operator/viewer access boundary for the synthetic S09 prototype."""
from __future__ import annotations
import hmac
import os
from fastapi import Header, HTTPException


def resolve_role(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"code": "unauthorised", "message": "Bearer token required."})
    supplied = authorization[7:]
    operator = os.getenv("S09_OPERATOR_TOKEN", "")
    viewer = os.getenv("S09_VIEWER_TOKEN", "")
    if operator and hmac.compare_digest(supplied, operator):
        return "operator"
    if viewer and hmac.compare_digest(supplied, viewer):
        return "viewer"
    raise HTTPException(status_code=401, detail={"code": "unauthorised", "message": "Token is not recognised."})


def require_operator(authorization: str | None = Header(default=None)) -> str:
    role = resolve_role(authorization)
    if role != "operator":
        raise HTTPException(status_code=403, detail={"code": "forbidden", "message": "Operator role required."})
    return role
