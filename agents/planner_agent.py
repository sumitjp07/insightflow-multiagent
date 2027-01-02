"""
agents/planner_agent.py – Autonomous Planner & Reasoning Agent
================================================================
InsightFlow ka Master Orchestrator:
  - User query ko samajhta hai (Intent Understanding)
  - Dataset ke schema & context ke hisaab se execution plan banata hai
  - Tasks ko specialized sub-agents mein divide karta hai (Decomposition)
  - Predefined tools select karta hai (Tool Calling mapping)
  - Workflow routing decisions decide karta hai
"""

import json
import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

import config

logger = logging.getLogger(__name__)


# ── Structured Output Schemas (Pydantic) ────────────────────
class SubTask(BaseModel):
    task_id: str = Field(description="Unique task identifier, e.g. task_1, task_2")
    assigned_agent: str = Field(
        description="Assigned sub-agent: data_analyst | insight_research | evaluation | report_generator"
    )
    action: str = Field(
        description="High level action: load_and_clean | compute_stats | group_analysis | find_correlations | detect_anomalies | validate_evidence | build_report"
    )
    tool_name: Optional[str] = Field(
        default=None,
        description="Predefined tool to invoke: load_dataset | get_data_summary | clean_dataset | get_column_stats | filter_data | group_analysis | calculate_correlation | detect_anomalies | get_top_bottom",
    )
    tool_params: Dict[str, Any] = Field(
        default_factory=dict, description="Exact parameter dictionary to feed to the chosen tool"
    )
    description: str = Field(description="Explanation of what this subtask aims to discover")


class ExecutionPlan(BaseModel):
    mode: str = "offline"
    user_query: str = Field(description="Original user query")
    intent_summary: str = Field(description="Concise synthesis of user objective")
    reasoning: str = Field(description="Brief tool selection summary")
    subtasks: List[SubTask] = Field(
        description="Ordered list of subtasks for multi-agent execution"
    )
    routing_decision: str = Field(
        default="execute", description="Workflow route: execute | request_clarification | reject"
    )


def _generate_fallback_plan(query: str, dataset_info: Dict[str, Any]) -> ExecutionPlan:
    """
    Intelligent heuristic fallback plan agar LLM API network timeout ho ya offline ho.
    Ensures system reliability under all network conditions.
    """
    numeric_cols = dataset_info.get("numeric_columns", [])
    cat_cols = dataset_info.get("categorical_columns", [])

    query_lower = query.lower()
    subtasks = []

    # 1. Base step: Data Analyst summary & hygiene
    subtasks.append(
        SubTask(
            task_id="task_1",
            assigned_agent="data_analyst",
            action="get_data_summary",
            tool_name="get_data_summary",
            tool_params={},
            description="Examine dataset shape, datatypes, missing values, and check data hygiene.",
        )
    )

    # 2. Heuristic mapping based on query intent
    task_idx = 2

    # Check for Group Analysis / Comparisons
    target_num = numeric_cols[0] if numeric_cols else "Value"
    target_cat = cat_cols[0] if cat_cols else "Category"
    for c in numeric_cols:
        if c.lower().replace("_", " ") in query_lower:
            target_num = c
            break
    dimensions = [c for c in cat_cols if c.lower().replace("_", " ") in query_lower]
    if not dimensions and any(k in query_lower for k in ["by ", "compare", "group"]) and cat_cols:
        dimensions = [target_cat]
    for target_cat in dimensions:
        subtasks.append(
            SubTask(
                task_id=f"task_{task_idx}",
                assigned_agent="insight_research",
                action="group_analysis",
                tool_name="group_analysis",
                tool_params={
                    "group_by": target_cat,
                    "agg_column": target_num,
                    "agg_functions": ["sum", "mean", "count"],
                },
                description=f"Aggregate {target_num} grouped by {target_cat} to compare segment performance.",
            )
        )
        task_idx += 1

    # Check for Top / Bottom
    if not dimensions and any(
        k in query_lower for k in ["top", "best", "highest", "maximum", "bottom", "worst", "lowest"]
    ):
        order = "bottom" if any(k in query_lower for k in ["bottom", "worst", "lowest"]) else "top"
        subtasks.append(
            SubTask(
                task_id=f"task_{task_idx}",
                assigned_agent="insight_research",
                action="get_top_bottom",
                tool_name="get_top_bottom",
                tool_params={"column": target_num, "n": 5, "order": order},
                description=f"Extract the {order} 5 records based on {target_num}.",
            )
        )
        task_idx += 1

    # Check for Outliers / Anomalies
    if any(
        k in query_lower for k in ["anomaly", "anomalies", "outlier", "outliers", "unusual", "odd"]
    ):
        subtasks.append(
            SubTask(
                task_id=f"task_{task_idx}",
                assigned_agent="insight_research",
                action="detect_anomalies",
                tool_name="detect_anomalies",
                tool_params={"column": target_num, "method": "iqr", "threshold": 1.5},
                description=f"Detect statistical outliers in {target_num} using IQR thresholding.",
            )
        )
        task_idx += 1

    # Check for Correlation
    if any(
        k in query_lower
        for k in ["correlation", "relationship", "relation", "relate", "vs", "versus"]
    ):
        subtasks.append(
            SubTask(
                task_id=f"task_{task_idx}",
                assigned_agent="insight_research",
                action="find_correlations",
                tool_name="calculate_correlation",
                tool_params={"columns": numeric_cols[:4] if len(numeric_cols) >= 2 else None},
                description="Compute correlation matrix across numeric features to assess dependencies.",
            )
        )
        task_idx += 1

    # 3. Always add Evaluation task
    subtasks.append(
        SubTask(
            task_id=f"task_{task_idx}",
            assigned_agent="evaluation",
            action="validate_evidence",
            tool_name="validate_evidence",
            tool_params={},
            description="Verify generated statistical claims against raw calculation metrics.",
        )
    )
    task_idx += 1

    # 4. Final step: Report Generator
    subtasks.append(
        SubTask(
            task_id=f"task_{task_idx}",
            assigned_agent="report_generator",
            action="build_report",
            tool_name="build_report",
            tool_params={"format": "markdown", "include_charts": True},
            description="Synthesize verified findings, charts, and actionable executive insights.",
        )
    )

    return ExecutionPlan(
        user_query=query,
        intent_summary=f"Automated analysis workflow targeting: {query}",
        reasoning="Heuristic Planner identified query domain, selected target columns, and scheduled pipeline execution.",
        subtasks=subtasks,
        routing_decision="execute",
    )


def create_execution_plan(query, dataset_info):
    """An optional Gemini request can suggest column names, never executable tools."""
    import re

    import httpx

    fallback = _generate_fallback_plan(query, dataset_info)
    model = config.LLM_MODEL_NAME
    if not config.GEMINI_API_KEY or not re.fullmatch(r"[a-zA-Z0-9.-]+", model):
        return fallback
    columns = dataset_info["columns"]
    try:
        response = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": config.GEMINI_API_KEY},
            json={
                "contents": [
                    {
                        "parts": [
                            {
                                "text": "Return a JSON array of exact relevant column names only. "
                                + json.dumps({"columns": columns, "question": query})
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "maxOutputTokens": 256,
                },
            },
            timeout=5,
        )
        response.raise_for_status()
        chosen = json.loads(response.json()["candidates"][0]["content"]["parts"][0]["text"])
        if (
            not isinstance(chosen, list)
            or not 1 <= len(chosen) <= 6
            or any(col not in columns for col in chosen)
        ):
            raise ValueError("Invalid hint")
        plan = _generate_fallback_plan(
            query + " " + " ".join(chosen).replace("_", " "), dataset_info
        )
        plan.user_query = query
        plan.mode = "gemini-assisted"
        return plan
    except (httpx.HTTPError, IndexError, KeyError, ValueError, TypeError):
        logger.warning("Column suggestions unavailable. Using offline planner.")
        fallback.mode = "offline-fallback"
        return fallback
