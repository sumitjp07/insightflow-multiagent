"""One compiled graph, with a private frame on every invocation."""

import time

from langgraph.graph import END, START, StateGraph

import config
from agents.data_analyst_agent import run_data_analyst_agent
from agents.evaluation_agent import run_evaluation_agent
from agents.insight_research_agent import run_insight_research_agent
from agents.planner_agent import create_execution_plan
from agents.report_generator_agent import run_report_generator_agent
from workflow.router import route_after_evaluation
from workflow.state import AgentState


def plan(state):
    proposal = create_execution_plan(state["user_query"], state["dataset_info"])
    return {"plan": proposal.model_dump(), "subtasks": [t.model_dump() for t in proposal.subtasks]}


def analyse(state):
    updates, frame = run_data_analyst_agent(state, state["frame"])
    if frame is None:
        raise ValueError("Dataset unavailable")
    return {**updates, "frame": frame}


def build_multi_agent_graph():
    graph = StateGraph(AgentState)
    graph.add_node("planner", plan)
    graph.add_node("data_analyst", analyse)
    graph.add_node("insight_research", lambda s: run_insight_research_agent(s, s["frame"]))
    graph.add_node("evaluation", lambda s: run_evaluation_agent(s, s["frame"]))
    graph.add_node("report_generator", lambda s: run_report_generator_agent(s, s["frame"]))
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "data_analyst")
    graph.add_edge("data_analyst", "insight_research")
    graph.add_edge("insight_research", "evaluation")
    graph.add_conditional_edges(
        "evaluation",
        route_after_evaluation,
        {"retry": "data_analyst", "report_generator": "report_generator"},
    )
    graph.add_edge("report_generator", END)
    return graph.compile()


GRAPH = build_multi_agent_graph()


def run_insightflow_pipeline(query, df, file_name="dataset.csv"):
    started = time.perf_counter()
    info = {
        "file_name": file_name,
        "rows": len(df),
        "columns": list(df.columns),
        "numeric_columns": list(df.select_dtypes(include="number")),
        "categorical_columns": list(df.select_dtypes(exclude="number")),
    }
    result = GRAPH.invoke(
        {
            "frame": df.copy(),
            "user_query": query,
            "dataset_info": info,
            "retry_count": 0,
            "max_retries": config.MAX_RETRIES,
        }
    )
    result.pop("frame", None)
    result["execution_time_seconds"] = round(time.perf_counter() - started, 3)
    return result
