from langgraph.graph import (
    StateGraph,
    START,
    END
)

from workflow.state import AgentState

from workflow.nodes import (
    calling_node,
    detail_node,
    rag_node,
    decision_node,
    human_handoff_node,
    final_response_node
)

from agents.decision_agent import make_decision


# Conditional routing after Calling Agent

def route_after_call(state: AgentState):

    call_result = state.get("call_result", {})

    if call_result.get("needs_detail_agent"):

        return "detail_agent"

    return "decision_agent"


# Conditional routing after Detail Agent

def route_after_details(state: AgentState):

    details = state.get("details", {})

    preliminary = make_decision(
        state["call_outcome"],
        details
    )

    if preliminary["action"] == "RAG_REQUIRED":

        return "rag_agent"

    return "decision_agent"


# Conditional routing after Decision Agent

def route_after_decision(state: AgentState):

    if state.get("human_handoff"):

        return "human_handoff"

    return "final_response"


# Build LangGraph workflow

def build_graph():

    builder = StateGraph(AgentState)

    # Register nodes

    builder.add_node(
        "calling_agent",
        calling_node
    )

    builder.add_node(
        "detail_agent",
        detail_node
    )

    builder.add_node(
        "rag_agent",
        rag_node
    )

    builder.add_node(
        "decision_agent",
        decision_node
    )

    builder.add_node(
        "human_handoff",
        human_handoff_node
    )

    builder.add_node(
        "final_response",
        final_response_node
    )

    # Entry point

    builder.add_edge(
        START,
        "calling_agent"
    )

    # Calling Agent conditional routing

    builder.add_conditional_edges(
        "calling_agent",
        route_after_call,
        {
            "detail_agent": "detail_agent",
            "decision_agent": "decision_agent"
        }
    )

    # Detail Agent conditional routing

    builder.add_conditional_edges(
        "detail_agent",
        route_after_details,
        {
            "rag_agent": "rag_agent",
            "decision_agent": "decision_agent"
        }
    )

    # RAG Agent always proceeds to Decision Agent

    builder.add_edge(
        "rag_agent",
        "decision_agent"
    )

    # Decision Agent conditional routing

    builder.add_conditional_edges(
        "decision_agent",
        route_after_decision,
        {
            "human_handoff": "human_handoff",
            "final_response": "final_response"
        }
    )

    # Human handoff proceeds to final response

    builder.add_edge(
        "human_handoff",
        "final_response"
    )

    # End workflow

    builder.add_edge(
        "final_response",
        END
    )

    return builder.compile()


# Compiled workflow

graph = build_graph()
