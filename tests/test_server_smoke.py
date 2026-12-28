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
  
