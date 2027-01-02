
@echo off
if not exist .venv\Scripts\python.exe (py -3 -m venv .venv)
.venv\Scripts\python -m pip install -r requirements.txt
start http://127.0.0.1:8000
.venv\Scripts\python -m uvicorn server:app --host 127.0.0.1 --port 8000
