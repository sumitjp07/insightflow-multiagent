from fastapi.testclient import TestClient

from server import app

client = TestClient(app)


def test_home_page_serves_workspace():
  response = client.get("/")
  assert response.status_code == 200
  assert "InsightFlow" in response.text
  assert "/static/app.js" in response.text


def test_static_assets_are_served():
  assert client.get("/static/app.js").status_code == 200
  assert client.get("/static/theme.css").status_code == 200


def test_upload_csv_end_to_end():
  files = {"file": ("smoke.csv", b"a,b\n1,2\n", "text/csv")}
  response = client.post("/api/upload", files=files)
  assert response.status_code == 200
  assert response.json()["success"] is True
  

def test_dataset_summary_matches_frontend_contract():
    response = client.get("/api/dataset-summary")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    for key in ("dataset", "rows", "columns", "missing_count", "records"):
        assert key in body

def test_theme_has_modern_motion_with_reduced_motion_guard():
    css = client.get("/static/theme.css").text
    assert "@keyframes fade-up" in css
    assert "prefers-reduced-motion" in css

def test_run_agent_route_exists():
    paths = {getattr(r, 'path', '') for r in client.app.routes}
    assert '/api/run-agent' in paths

def test_chart_data_endpoint():
    body = client.get('/api/chart-data').json()
    assert body['success'] is True and len(body['labels']) == len(body['values'])
    assert client.get('/static/charts.js').status_code == 200

def test_advance_pack_assets():
    js = client.get('/static/advance.js').text
    for token in ('theme-toggle','pipeline','dropzone','prompt-chips','data-search','download-pdf'):
        assert token in js
