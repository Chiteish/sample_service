
import time

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST
)

app = FastAPI(title="Monitored Sample Service")
current_version = "v8"
SERVICE_NAME = "sample-service"

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["service", "method", "endpoint", "status"]
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["service", "endpoint"]
)

@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time

    route = request.scope.get("route")

    if route:
        endpoint = route.path
    else:
        endpoint = request.url.path

    REQUEST_COUNT.labels(
        service=SERVICE_NAME,
        method=request.method,
        endpoint=endpoint,
        status=str(response.status_code)
    ).inc()

    REQUEST_DURATION.labels(
        service=SERVICE_NAME,
        endpoint=endpoint
    ).observe(duration)

    return response


@app.get("/")
def home():
    return {"message": "Sample service is running"}


@app.get("/work")
def perform_work():
    time.sleep(0.2)
    return {"message": "Work completed"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/metrics")
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

@app.get("/fail")
def simulate_failure():
    return JSONResponse(
        status_code=500,
        content={"message": "Simulated server failure"}
    )

from pydantic import BaseModel


class RollbackPayload(BaseModel):
    target_version: str


@app.get("/version")
def get_current_version():
    return {
        "current_version": current_version
    }


@app.post("/admin/rollback")
def simulate_rollback(payload: RollbackPayload):
    global current_version

    previous_version = current_version
    current_version = payload.target_version

    return {
        "message": "Rollback simulated successfully",
        "previous_version": previous_version,
        "current_version": current_version
    }
