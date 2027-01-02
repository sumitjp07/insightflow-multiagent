def route_after_evaluation(state):
    """The evaluator owns the budget and increments it once per scheduled retry."""
    return "retry" if state.get("status") == "retrying" else "report_generator"
