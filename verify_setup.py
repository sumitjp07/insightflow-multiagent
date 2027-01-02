"""Offline preflight. Missing runtime packages or invalid samples fail the process."""

from memory.session_store import SAMPLES
from server import app
from tools.file_tools import parse


def verify():
    required = {"sales_data.csv", "employee_data.csv"}
    if not required.issubset(SAMPLES):
        raise RuntimeError("Required CSVs missing")
    for name in sorted(required):
        frame = parse(name, SAMPLES[name].read_bytes())
        print(name, len(frame), "rows")
    if not any(route.path == "/api/run-agent" for route in app.routes):
        raise RuntimeError("Analysis route missing")
    print("Offline checks passed")


if __name__ == "__main__":
    verify()
