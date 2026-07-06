from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from ..mcp_tools.registry import AGENT_TOOL_REGISTRY
from .runtime import SAFE_OUTAGE_MESSAGE, safe_tool_call


CoordinatorIntent = Literal["intake", "redaction", "matching", "claim_question", "escalation", "notification"]


class CoordinatorState(TypedDict, total=False):
    intent: CoordinatorIntent
    category: str
    user_text: str
    private_text: str
    risk_level: str
    trigger_category: str | None
    public_text: str
    lost_report_id: str
    matches: list[Any]
    question: str
    recipient_id: str
    item_state: str
    notification: dict[str, str]
    escalation: dict[str, str]
    ok: bool
    error: str | None


def _merge_tool_result(state: CoordinatorState, result: dict, key: str | None = None) -> CoordinatorState:
    if not result["ok"]:
        return {"ok": False, "error": result.get("error") or SAFE_OUTAGE_MESSAGE}
    value = result["result"]
    if key is None:
        return {"ok": True, **value}
    return {"ok": True, key: value}


def _call_agent_tool(tool_name: str, *args, **kwargs) -> dict:
    return safe_tool_call(AGENT_TOOL_REGISTRY[tool_name], *args, **kwargs)


def build_agent_graph():
    def route_start(state: CoordinatorState) -> str:
        return state.get("intent", "intake")

    def classify(state: CoordinatorState) -> CoordinatorState:
        return _merge_tool_result(
            state,
            _call_agent_tool(
                "classify_item_risk",
                state["category"],
                state["user_text"],
                state.get("private_text", ""),
            ),
        )

    def redact(state: CoordinatorState) -> CoordinatorState:
        return _merge_tool_result(
            state,
            _call_agent_tool("redact_public_listing", state["user_text"], state["category"]),
            "public_text",
        )

    def match(state: CoordinatorState) -> CoordinatorState:
        return _merge_tool_result(
            state,
            _call_agent_tool("search_safe_candidates", state["lost_report_id"]),
            "matches",
        )

    def claim_question(state: CoordinatorState) -> CoordinatorState:
        return _merge_tool_result(state, _call_agent_tool("get_claim_question"), "question")

    def escalate(state: CoordinatorState) -> CoordinatorState:
        trigger = state.get("trigger_category") or "safety"
        return _merge_tool_result(state, _call_agent_tool("route_to_security", trigger), "escalation")

    def notify(state: CoordinatorState) -> CoordinatorState:
        return _merge_tool_result(
            state,
            _call_agent_tool("create_notification", state["recipient_id"], state["item_state"]),
            "notification",
        )

    def after_classify(state: CoordinatorState) -> str:
        if not state.get("ok", True):
            return "stop"
        return "escalation" if state.get("risk_level") == "ESCALATION" else "redaction"

    graph = StateGraph(CoordinatorState)
    graph.add_node("classify", classify)
    graph.add_node("redaction", redact)
    graph.add_node("matching", match)
    graph.add_node("claim_question", claim_question)
    graph.add_node("escalation", escalate)
    graph.add_node("notification", notify)
    graph.add_conditional_edges(
        START,
        route_start,
        {
            "intake": "classify",
            "redaction": "redaction",
            "matching": "matching",
            "claim_question": "claim_question",
            "escalation": "escalation",
            "notification": "notification",
        },
    )
    graph.add_conditional_edges("classify", after_classify, {"redaction": "redaction", "escalation": "escalation", "stop": END})
    for node in ("redaction", "matching", "claim_question", "escalation", "notification"):
        graph.add_edge(node, END)
    return graph.compile()
