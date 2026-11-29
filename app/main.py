from fastapi import FastAPI, Query

from app.incidents import (
    get_all_incidents,
    get_incidents_by_severity,
    get_incidents_by_status,
    get_incidents_paginated,
)

app = FastAPI()


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/incidents")
def list_incidents():
    return get_all_incidents()


@app.get("/incidents/paginated")
def list_incidents_paginated(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1),
):
    return get_incidents_paginated(page=page, page_size=page_size)


@app.get("/incidents/status/{status}")
def list_incidents_by_status(status: str):
    return get_incidents_by_status(status)


@app.get("/incidents/severity/{severity}")
def list_incidents_by_severity(severity: str):
    return get_incidents_by_severity(severity)