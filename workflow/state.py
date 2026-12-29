from typing import TypedDict, Optional, Any


class AgentState(TypedDict, total=False):

    # Customer input
    visit_id: int
    customer_id: int
    customer_input: Optional[str]
    customer_text: Optional[str]
    followup_text: Optional[str]

    # Calling Agent
    call_result: dict[str, Any]
    call_outcome: str
    customer_name: str
    language: str

    # Detail Agent
    details: dict[str, Any]
    detail_result: dict[str, Any]

    # RAG Agent
    rag_result: dict[str, Any]

    # Decision Agent
    decision: dict[str, Any]

    # Human handoff
    human_handoff: bool
    handoff_reason: str

    # Final output
    final_response: str
    workflow_status: str
    errors: list[str]
