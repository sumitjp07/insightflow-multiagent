"""Published checks use independent expected answers on the bundled CSVs."""

import json
from pathlib import Path

import pandas as pd

from workflow.graph import run_insightflow_pipeline

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    (
        "sales_data.csv",
        "Which product brings maximum revenue and what is the leading region?",
        [("Product", "Laptop Pro", 3330000), ("Region", "West", 2817500)],
    ),
    ("sales_data.csv", "Find revenue outliers", [("outliers", "Revenue", 3)]),
    (
        "employee_data.csv",
        "Which department leads total salary?",
        [("Department", "Engineering", 610000)],
    ),
]


def evaluate():
    results = []
    for name, query, expected in CASES:
        data = pd.read_csv(ROOT / "sample_data" / name)
        result = run_insightflow_pipeline(query, data, file_name=name)
        observed = []
        for claim in result["insights"]:
            proof = claim["evidence"]
            if claim["type"] == "group_performance":
                observed.append((claim["dimension"], proof["group"], proof["value"]))
            if claim["type"] == "anomaly":
                observed.append(("outliers", proof["column"], proof["count"]))
        results.append(
            {
                "query": query,
                "expected": expected,
                "observed": observed,
                "passed": sorted(expected) == sorted(observed)
                and result["is_approved"],
            }
        )
    return results


if __name__ == "__main__":
    results = evaluate()
    print(json.dumps(results, indent=2))
    raise SystemExit(int(not all(row["passed"] for row in results)))
