from __future__ import annotations

import uuid

from fastapi import Request

TRACE_HEADER_NAME = "X-Trace-Id"


def generate_trace_id() -> str:
    return uuid.uuid4().hex


def get_trace_id(request: Request) -> str:
    trace_id = getattr(request.state, "trace_id", None)
    if trace_id:
        return trace_id

    header_value = request.headers.get(TRACE_HEADER_NAME, "").strip()
    trace_id = header_value or generate_trace_id()
    request.state.trace_id = trace_id
    return trace_id


async def trace_middleware(request: Request, call_next):
    trace_id = request.headers.get(TRACE_HEADER_NAME, "").strip() or generate_trace_id()
    request.state.trace_id = trace_id
    response = await call_next(request)
    response.headers[TRACE_HEADER_NAME] = trace_id
    return response
