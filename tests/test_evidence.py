import pandas as pd
import pytest

from agents.evaluation_agent import run_evaluation_agent
from agents.report_generator_agent import run_report_generator_agent
from evaluation.evaluator import evaluate
from tools.pdf_generator import render_pdf
from workflow.router import route_after_evaluation

DATA = pd.DataFrame({"group": ["A", "B"], "amount": [12, 8]})


@pytest.mark.parametrize(
    "claims",
    [
        [],
        [{"type": "correlation", "evidence": {}}],
        [{"type": "growth"}],
        [{"type": "group_performance"}],
    ],
)
def test_missing_evidence(claims):
    result = run_evaluation_agent({"insights": claims}, DATA)
    assert not result["is_approved"]
    assert result["evaluation_result"]["calculation_accuracy_pct"] is None
    assert result["evaluation_result"]["unchecked_claims"] == len(claims)


def test_loser_is_not_leader_even_with_correct_sum():
    claim = {
        "type": "group_performance",
        "metric": "amount",
        "dimension": "group",
        "claim": "B leads",
        "evidence": {"group": "B", "value": 8},
    }
    state = {"insights": [claim], "max_retries": 1, "user_query": "A < B & C"}
    first = run_evaluation_agent(state, DATA)
    assert route_after_evaluation(first) == "retry"
    state.update(first)
    state.update(run_evaluation_agent(state, DATA))
    assert route_after_evaluation(state) == "report_generator"
    assert not state["is_approved"]
    assert state["evaluation_result"]["disputed_claims"] == 1
    report = run_report_generator_agent(state, DATA)
    assert "UNVERIFIED" in report["final_report_md"]
    assert render_pdf(report).startswith(b"%PDF")


def test_published_questions(monkeypatch):
    monkeypatch.setattr("config.GEMINI_API_KEY", "")
    assert all(item["passed"] for item in evaluate())
