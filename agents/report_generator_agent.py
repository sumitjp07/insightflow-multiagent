"""Report the checks separately from the natural-language question."""


def run_report_generator_agent(state, df):
    approved = state.get("is_approved", False)
    ev = state["evaluation_result"]
    lines = [
        "# InsightFlow analysis",
        state["user_query"],
        "Structured claims checked" if approved else "UNVERIFIED · review the evidence",
        f"{len(df)} rows · {len(df.columns)} columns",
        f"{ev['verified_claims']} verified · {ev['disputed_claims']} disputed · {ev['unchecked_claims']} unchecked",
        "## Findings",
    ]
    for item, log in zip(state["insights"], state["evaluation_logs"], strict=True):
        lines.append(f"{log} — {item['claim']}")
    lines.append(
        "Checks cover the listed calculations. They do not establish that a question was understood."
    )
    return {
        "final_report_md": "\n\n".join(lines),
        "status": "completed" if approved else "unverified",
        "current_node": "report_generator",
    }
