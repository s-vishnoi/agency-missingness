import json
import logging
import os
import re
import time
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel

app = FastAPI(title="Agency reporting gaps")
logger = logging.getLogger("agency")
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler())
logger.propagate = False


@app.middleware("http")
async def log_request(request: Request, call_next):
    start = time.monotonic()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        logger.info(json.dumps(dict(path=request.url.path, status=status,
                                    ms=round((time.monotonic()-start)*1000, 1))))


@app.exception_handler(psycopg.Error)
async def unavailable(request, exc):
    return JSONResponse({"detail": "Reporting data unavailable"}, status_code=503)


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=5)


@app.get("/api/agencies")
def agencies(q: str = Query(min_length=2, max_length=80)):
    with connect() as db:
        return db.execute("""
            SELECT DISTINCT ori, agency FROM agency_gap
            WHERE starts_with(ori, upper(%s)) OR strpos(upper(agency), upper(%s)) > 0
            ORDER BY ori LIMIT 50
        """, (q, q)).fetchall()


class Gap(BaseModel):
    ori: str
    agency: str | None
    year: int
    expected: int
    missing: int
    fraction: float | None
    forgiven: int
    should_exist: bool
    metadata: dict


@app.get("/api/missingness/{ori}/{year}")
def missingness(ori: str, year: int) -> Gap:
    if not re.fullmatch("[A-Za-z0-9]{7}", ori) or not 1000 <= year <= 9999:
        raise HTTPException(422, "Use a seven-character ORI and four-digit year")
    with connect() as db:
        row = db.execute("""
            SELECT g.*, metadata FROM agency_gap g CROSS JOIN agency_snapshot
            WHERE ori = %s AND year = %s
        """, (ori.upper(), year)).fetchone()
    if row is None:
        raise HTTPException(404, "No record for this agency and year")
    return Gap(**row)


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True))
