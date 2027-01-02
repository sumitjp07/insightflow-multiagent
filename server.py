"""Thin transport layer for a same-origin, local InsightFlow workspace."""

import json
import logging
import sqlite3
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

import config
from memory.session_store import session
from tools.file_tools import parse
from tools.pdf_generator import render_pdf
from workflow.graph import run_insightflow_pipeline

app = FastAPI(title="InsightFlow", docs_url=None, redoc_url=None)
log = logging.getLogger("uvicorn.error")
app.add_middleware(
    SessionMiddleware,
    secret_key=config.SECRET,
    same_site="strict",
    max_age=86400,
    session_cookie="insightflow",
)


@app.middleware("http")
async def policy(request: Request, call_next):
    request_id = uuid4().hex
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Cross-origin request denied"}, 403)
        limit = config.MAX_BYTES + 16384 if request.url.path == "/api/upload" else 8192
        size = request.headers.get("content-length", "")
        if not size.isdecimal() or len(size) > 9 or int(size) > limit:
            return JSONResponse({"detail": "Invalid or oversized request"}, 413)
    try:
        response = await call_next(request)
    except (sqlite3.Error, OSError):
        log.error("storage unavailable request_id=%s", request_id)
        response = JSONResponse({"detail": "Storage unavailable. Please retry."}, 503)
    except Exception as exc:
        log.error("request failed request_id=%s error=%s", request_id, type(exc).__name__)
        response = JSONResponse({"detail": "Unexpected failure. See request ID."}, 500)
    response.headers.update(
        {
            "X-Request-ID": request_id,
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            "Cache-Control": "no-store",
        }
    )
    return response


@app.exception_handler(LookupError)
async def missing(request, exc):
    return JSONResponse({"detail": "Resource unavailable in this session"}, 404)


def owner(request):
    return request.session.setdefault("owner", uuid4().hex)


def load(request):
    with session(owner(request)) as store:
        key, name, data = store.dataset()
    return key, name, parse(name, data)


class Question(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    file_name: str | None = Field(default=None, max_length=140)


@app.get("/api/datasets")
def datasets(request: Request):
    with session(owner(request)) as store:
        return {
            "datasets": store.files(),
            "active_dataset": store.active(),
            "uploads": config.ALLOW_UPLOADS,
            "provider_enabled": bool(config.GEMINI_API_KEY and config.LLM_MODEL_NAME),
        }


@app.post("/api/switch-dataset")
def select(request: Request, file_name: str = Form(...)):
    with session(owner(request)) as store:
        store.select(file_name)
    return {"success": True}


@app.post("/api/upload")
def upload(request: Request, file: UploadFile = File(...)):
    if not config.ALLOW_UPLOADS:
        raise HTTPException(403, "Uploads are disabled")
    name = file.filename or ""
    if any(c in name for c in "/\\\r\n") or len(name) > 120:
        raise HTTPException(400, "Invalid filename")
    data = file.file.read(config.MAX_BYTES + 1)
    if len(data) > config.MAX_BYTES:
        raise HTTPException(413, "File exceeds 5 MiB")
    key = uuid4().hex
    try:
        df = parse(name, data)
        with session(owner(request)) as store:
            store.add(key, name, data)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"success": True, "file_name": key, "name": name, "rows": len(df)}


@app.get("/api/dataset-summary")
@app.get("/api/data-preview")
def summary(request: Request):
    key, name, df = load(request)
    return {
        "success": True,
        "dataset": name,
        "id": key,
        "rows": len(df),
        "columns": list(df.columns),
        "missing_count": int(df.isna().sum().sum()),
        "records": json.loads(df.head(20).to_json(orient="records")),
    }


@app.get("/api/chart-data")
def chart(request: Request, group: str = "", metric: str = ""):
    _, _, df = load(request)
    groups = list(df.select_dtypes(exclude="number"))
    metrics = list(df.select_dtypes(include="number"))
    g = group or ("Region" if "Region" in groups else next(iter(groups), None))
    m = metric or ("Revenue" if "Revenue" in metrics else metrics[0])
    if m not in metrics or (g and g not in groups):
        raise HTTPException(400, "Unknown group or metric")
    full = df.groupby(g, dropna=False)[m].sum() if g else df[m].dropna()
    top = full.nlargest(12)
    return {
        "success": True,
        "groups": groups,
        "metrics": metrics,
        "group": g,
        "metric": m,
        "labels": list(map(str, top.index)),
        "values": top.astype(float).tolist(),
        "total": float(full.sum()),
        "group_count": len(full),
    }


@app.post("/api/run-agent")
def run(request: Request, payload: Question):
    query = payload.query.strip()
    if not query:
        raise HTTPException(400, "Enter a question")
    key, name, frame = load(request)
    if payload.file_name and payload.file_name != key:
        raise HTTPException(409, "Dataset changed. Refresh before running.")
    result = run_insightflow_pipeline(query, frame, name)
    run_id = uuid4().hex
    pdf = render_pdf(result)
    with session(owner(request)) as store:
        store.save(run_id, key, name, query, result["status"], pdf)
    log.info("analysis run=%s status=%s", run_id, result["status"])
    return {
        "success": True,
        "id": run_id,
        "query": query,
        "status": result["status"],
        "duration": result["execution_time_seconds"],
        "evaluation": result["evaluation_result"],
        "mode": result["plan"]["mode"],
        "evaluation_logs": result["evaluation_logs"],
        "report_markdown": result["final_report_md"],
        "insights": [c["claim"] for c in result["insights"]],
    }


@app.get("/api/download-pdf")
def download(request: Request, run_id: str = ""):
    with session(owner(request)) as store:
        data = store.report(run_id)
    return Response(
        data,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="analysis.pdf"'},
    )


@app.get("/api/history")
def history(request: Request):
    with session(owner(request)) as store:
        return {"success": True, "sessions": store.history()}


@app.post("/api/reset")
def reset(request: Request):
    with session(owner(request)) as store:
        store.sql("DELETE FROM workspaces WHERE owner=?")
    request.session.clear()
    return {"success": True}


STATIC = config.BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
