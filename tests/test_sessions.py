import sqlite3
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import httpx
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

import config
import server
from server import app


def send(c, data, name="same.csv"):
    return c.post("/api/upload", files={"file": (name, data)})


def test_two_sessions_one_filename(monkeypatch):
    first, second = TestClient(app), TestClient(app)
    key = send(first, b"Region,Revenue\nEast,99\n").json()["file_name"]
    send(second, b"Region,Revenue\nWest,20\n")
    assert second.post("/api/switch-dataset", data={"file_name": key}).status_code == 404
    assert second.get("/api/history").json()["sessions"] == []

    def query(c):
        return c.post("/api/run-agent", json={"query": "revenue by region"}).json()

    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(query, [first, second])
    assert "East" in a["report_markdown"] and "West" in b["report_markdown"]
    assert a["id"] != b["id"]
    assert [r["id"] for r in first.get("/api/history").json()["sessions"]] == [a["id"]]
    monkeypatch.setattr(server, "render_pdf", lambda _: pytest.fail("PDF should be cached"))
    url = "/api/download-pdf?run_id=" + a["id"]
    assert first.get(url).content.startswith(b"%PDF")
    assert second.get(url).status_code == 404
    first.post("/api/reset")
    assert first.get(url).status_code == 404
    assert second.get("/api/download-pdf").status_code == 200


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("x.csv", b""),
        ("x.xls", b"1"),
        ("x.xlsx", b"not excel"),
        ("x.csv", b"a,a\n2,3"),
        ("x.csv", b"x,y\n1,2,3"),
        ("x.csv", b"only\nwords"),
        ("../a.csv", b"X\n1"),
    ],
)
def test_bad_uploads(name, data):
    assert send(TestClient(app), data, name).status_code == 400


def test_limits_and_origin(monkeypatch):
    c = TestClient(app)
    assert send(c, b"x" * (config.MAX_BYTES + 1)).status_code == 413
    assert c.post("/api/reset", headers={"origin": "https://example.net"}).status_code == 403
    assert c.post("/api/switch-dataset", data={"file_name": "../other.csv"}).status_code == 404
    assert c.post("/api/run-agent", json={"query": " "}).status_code == 400
    assert c.post("/api/run-agent", json={"query": "a" * 501}).status_code == 422
    monkeypatch.setattr(config, "ALLOW_UPLOADS", False)
    assert send(c, b"x\n1").status_code == 403


def test_excel_and_chart_total():
    book = Workbook()
    book.active.append(["Team", "Points"])
    for i in range(14):
        book.active.append([f"T{i}", 1])
    buf = BytesIO()
    book.save(buf)
    c = TestClient(app)
    assert send(c, buf.getvalue(), "scores.xlsx").status_code == 200
    result = c.get("/api/chart-data").json()
    assert len(result["values"]) == 12 and result["total"] == 14


def test_provider_timeout(monkeypatch):
    def unavailable(*args, **kwargs):
        raise httpx.ReadTimeout("fixture")

    monkeypatch.setattr(config, "GEMINI_API_KEY", "example")
    monkeypatch.setattr(config, "LLM_MODEL_NAME", "demo")
    monkeypatch.setattr(httpx, "post", unavailable)
    res = TestClient(app).post("/api/run-agent", json={"query": "total revenue by region"})
    assert res.json()["mode"] == "offline-fallback"


def test_storage_failure(monkeypatch):
    def fail(*args):
        raise sqlite3.OperationalError("private details")

    monkeypatch.setattr(server, "session", fail)
    res = TestClient(app).get("/api/history")
    assert res.status_code == 503 and "private" not in res.text and res.headers["X-Request-ID"]
