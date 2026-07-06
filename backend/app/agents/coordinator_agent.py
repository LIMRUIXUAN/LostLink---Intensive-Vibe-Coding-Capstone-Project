from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .intake_triage_agent import IntakeTriageAgent
from .redaction_agent import RedactionAgent


class IntakeState(TypedDict, total=False):
    category: str
    user_text: str
    private_text: str
    risk_level: str
    trigger_category: str | None
    public_text: str


def build_agent_graph():
    triage = IntakeTriageAgent()
    redaction = RedactionAgent()

    def classify(state: IntakeState) -> IntakeState:
        return triage.run(state["category"], state["user_text"], state.get("private_text", ""))

    def redact(state: IntakeState) -> IntakeState:
        return {"public_text": redaction.run(state["category"], state["user_text"])}

    graph = StateGraph(IntakeState)
    graph.add_node("classify", classify)
    graph.add_node("redact", redact)
    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify", lambda state: "stop" if state["risk_level"] == "ESCALATION" else "redact",
        {"stop": END, "redact": "redact"},
    )
    graph.add_edge("redact", END)
    return graph.compile()

