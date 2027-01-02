"""Cross-check structured claims. Unsupported evidence never counts as verified."""

from math import isclose, isfinite

import pandas as pd

import config


def check_claim(claim: dict, df: pd.DataFrame) -> bool | None:
    """True = supported, False = contradicted, None = insufficient evidence."""
    kind = claim.get("type")
    proof = claim.get("evidence") or {}
    try:
        if kind == "group_performance":
            groups = df.groupby(claim["dimension"])[claim["metric"]].sum(min_count=1)
            total = groups[proof["group"]]
            return bool(
                isfinite(total)
                and total == groups.max()
                and isclose(total, float(proof["value"]), abs_tol=0.005, rel_tol=0)
            )
        if kind == "anomaly":
            series = df[proof["column"]].dropna()
            if series.empty:
                return None
            low, high = series.quantile([0.25, 0.75])
            span = 1.5 * (high - low)
            bounds = (low - span, high + span)
            count = int((~series.between(*bounds)).sum())
            return (
                count == proof["count"]
                and all(
                    isclose(x, y, abs_tol=0.005, rel_tol=0)
                    for x, y in zip(bounds, proof["bounds"], strict=True)
                )
                and isclose(
                    count * 100 / len(series), proof["percentage"], abs_tol=0.005
                )
            )
        if kind == "ranking":
            col = claim["metric"]
            extreme = {"top": df[col].max, "bottom": df[col].min}[proof["order"]]()
            return bool(isfinite(extreme) and proof["top_entry"][col] == extreme)
        if kind == "correlation":
            value = df[proof["column_1"]].corr(df[proof["column_2"]])
            return bool(
                isfinite(value)
                and isclose(value, proof["correlation"], abs_tol=0.00005)
            )
    except (KeyError, TypeError, ValueError, ArithmeticError):
        return None
    return None


def run_evaluation_agent(state, df):
    checks = [check_claim(item, df) for item in state.get("insights", [])]
    verified, failed = checks.count(True), checks.count(False)
    checked = verified + failed
    total = len(checks)
    approved = bool(total and verified == total)
    attempts = state.get("retry_count", 0)
    retry = bool(failed and attempts < state.get("max_retries", config.MAX_RETRIES))
    labels = {True: "verified", False: "disputed", None: "unchecked"}
    return {
        "evaluation_result": {
            "total_claims_inspected": total,
            "verified_claims": verified,
            "disputed_claims": failed,
            "unchecked_claims": total - checked,
            "calculation_accuracy_pct": round(100 * verified / checked, 2)
            if checked
            else None,
            "evidence_coverage_pct": round(100 * checked / total, 2) if total else None,
            "accuracy_passed": approved,
            "retry_count": attempts,
        },
        "evaluation_logs": [
            f"Claim {i} · {labels[outcome]}" for i, outcome in enumerate(checks, 1)
        ],
        "current_node": "evaluation",
        "is_approved": approved,
        "retry_count": attempts + int(retry),
        "status": "retrying" if retry else ("approved" if approved else "unverified"),
    }
