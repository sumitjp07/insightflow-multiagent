import json
import shutil
from pathlib import Path

import pandas as pd

import config
from evaluation.evaluator import CASES, evaluate
from tools.pdf_generator import render_pdf
from workflow.graph import run_insightflow_pipeline

SITE = Path("site")


def publish(data):
    SITE.mkdir(exist_ok=True)
    for asset in ("app.js", "style.css", "index.html"):
        shutil.copyfile(Path("demo") / asset, SITE / asset)
    payload = json.dumps(data, allow_nan=False, ensure_ascii=True, separators=(",", ":"))
    (SITE / "data.js").write_text("const DATA = " + payload + ";\n", encoding="utf8")


def build():
    if config.GEMINI_API_KEY:
        raise RuntimeError("Build with provider access disabled")
    if not all(case["passed"] for case in evaluate()):
        raise RuntimeError("Expected answers changed")
    SITE.mkdir(exist_ok=True)
    runs = []
    for i, ((name, query, _), label) in enumerate(
        zip(
            CASES,
            ["Leading product and region", "Revenue outliers", "Salary by department"],
            strict=True,
        )
    ):
        df = pd.read_csv(config.SAMPLE_DIR / name)
        state = run_insightflow_pipeline(query, df, name)
        if not state["is_approved"]:
            raise RuntimeError("Unverified sample")
        (SITE / f"analysis-{i}.pdf").write_bytes(render_pdf(state))
        runs.append(
            {
                "label": label,
                "count": state["evaluation_result"]["verified_claims"],
                "findings": [x["claim"] for x in state["insights"]],
            }
        )
    sales = pd.read_csv(config.SAMPLE_DIR / "sales_data.csv")
    publish(
        {
            "rows": sales[
                ["Date", "Region", "Product", "Category", "Revenue", "Units_Sold"]
            ].to_dict("records"),
            "runs": runs,
        }
    )


if __name__ == "__main__":
    build()
