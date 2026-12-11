"""LangGraph supervisor skeleton.

Todo 1: passthrough stub. Each case is NOT_APPLICABLE with empty steps.
Later todos replace stub_supervisor with Intent -> Identity -> Evidence -> Policy.
"""

from __future__ import annotations

from typing import Any, TypedDict

try:
    from langgraph.graph import END, START, StateGraph

    _HAS_LANGGRAPH = True
except ImportError:
    END = "END"
    START = "START"
    StateGraph = None  # type: ignore[misc, assignment]
    _HAS_LANGGRAPH = False


class CaseState(TypedDict, total=False):
    case_id: str
    email: str
    requested_at: str
    reported_status: str
    reported_at: str
    audit_at: str
    request_text: str
    deletion_status: str
    steps: list[dict[str, Any]]


def stub_supervisor(state: CaseState) -> CaseState:
    """Placeholder node until intent and evidence agents exist."""
    return {
        **state,
        "deletion_status": "NOT_APPLICABLE",
        "steps": [],
    }


def _compile_langgraph():
    graph = StateGraph(CaseState)
    graph.add_node("supervisor", stub_supervisor)
    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", END)
    return graph.compile()


_COMPILED = _compile_langgraph() if _HAS_LANGGRAPH else None


def run_case(request: dict[str, str]) -> dict[str, Any]:
    state: CaseState = {
        "case_id": request["case_id"],
        "email": request.get("email", ""),
        "requested_at": request.get("requested_at", ""),
        "reported_status": request.get("reported_status", ""),
        "reported_at": request.get("reported_at", ""),
        "audit_at": request.get("audit_at", ""),
        "request_text": request.get("request_text", ""),
    }
    if _COMPILED is not None:
        result = _COMPILED.invoke(state)
    else:
        result = stub_supervisor(state)
    return {
        "case_id": result["case_id"],
        "deletion_status": result["deletion_status"],
        "steps_json": result.get("steps") or [],
    }


def uses_langgraph() -> bool:
    return _HAS_LANGGRAPH
