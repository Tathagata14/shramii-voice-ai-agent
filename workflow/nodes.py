from agents.calling_agent import calling_agent
from agents.detail_agent import detail_agent
from agents.rag_agent import rag_agent
from database.mongodb import save_transcript

from agents.detail_validation import (
    validate_details,
    get_followup_questions
)

from agents.decision_agent import (
    make_decision,
    decision_agent
)

from workflow.state import AgentState


# NODE 1: Calling Agent

def calling_node(state: AgentState):

    result = calling_agent(
        state["visit_id"],
        state.get("customer_input")
    )

    return {
        "call_result": result,
        "call_outcome": result["outcome"],
        "customer_id": result["customer_id"],
        "customer_name": result.get("customer_name", ""),
        "language": result.get("language", "en"),
        "workflow_status": "CALL_COMPLETED"
    }


# NODE 2: Detail Agent

def detail_node(state: AgentState):

    customer_text = state.get("customer_text") or ""

    followup_text = state.get("followup_text")

    if followup_text:

        customer_text += (
            "\nAdditional clarification: "
            + followup_text
        )

    try:

        result = detail_agent(
            state["visit_id"],
            state["customer_id"],
            customer_text,
            state["call_outcome"]
        )

        save_transcript({
            "visit_id": state["visit_id"],
            "customer_id": state["customer_id"],
            "stage": "DETAIL_COLLECTION",
            "customer_input": customer_text,
            "language": result["details"].get(
                "language", state.get("language", "en")
            ),
            "extracted_details": result["details"],
            "outcome": "DETAILS_EXTRACTED"
        })

        return {
            "detail_result": result,
            "details": result["details"],
            "workflow_status": "DETAILS_EXTRACTED"
        }

    except Exception as error:

        details = validate_details(
            {"extraction_failed": True},
            customer_text
        )

        return {
            "details": details,
            "errors": state.get("errors", []) + [
                f"Detail extraction failed: {type(error).__name__}"
            ],
            "workflow_status": "DETAIL_EXTRACTION_FAILED"
        }


# NODE 3: RAG Agent

def rag_node(state: AgentState):

    details = dict(state.get("details", {}))

    question = details.get("customer_question")

    try:

        result = rag_agent(question)

        if result["answer_found"]:

            details["customer_question"] = None

        else:

            details["rag_unknown"] = True
            details["rag_reason"] = result["reason"]

        return {
            "rag_result": result,
            "details": details,
            "workflow_status": "RAG_COMPLETED"
        }

    except Exception as error:

        details["rag_unknown"] = True
        details["rag_reason"] = "Knowledge retrieval failed."

        return {
            "details": details,
            "rag_result": {
                "answer_found": False,
                "human_handoff": True,
                "answer": (
                    "Verified information is unavailable. "
                    "Human assistance is required."
                ),
                "reason": "Knowledge retrieval failed."
            },
            "errors": state.get("errors", []) + [
                f"RAG failed: {type(error).__name__}"
            ],
            "workflow_status": "RAG_FAILED"
        }


# NODE 4: Decision Agent

def decision_node(state: AgentState):

    details = dict(state.get("details", {}))

    preliminary = make_decision(
        state["call_outcome"],
        details
    )

    if preliminary["action"] == "CLARIFICATION_REQUIRED":

        details["clarification_unresolved"] = True

        details["followup_questions"] = (
            get_followup_questions(details)
        )

    result = decision_agent(
        state["visit_id"],
        state["call_outcome"],
        details
    )

    if details.get("followup_questions"):

        result["followup_questions"] = (
            details["followup_questions"]
        )

    return {
        "details": details,
        "decision": result,
        "human_handoff": result.get(
            "human_handoff", False
        ),
        "workflow_status": "DECISION_COMPLETED"
    }


# NODE 5: Human Handoff

def human_handoff_node(state: AgentState):

    decision = state.get("decision", {})

    return {
        "human_handoff": True,
        "handoff_reason": decision.get(
            "reason",
            "Human review required."
        ),
        "workflow_status": "HUMAN_REVIEW"
    }


# NODE 6: Final Response

def final_response_node(state: AgentState):

    decision = state.get("decision", {})
    details = state.get("details", {})
    rag_result = state.get("rag_result", {})

    action = decision.get("action")

    responses_en = {
        "SCHEDULED":
            "Your appointment has been confirmed.",

        "RESCHEDULED":
            "Your appointment has been rescheduled.",

        "CANCELLED":
            "Your appointment has been cancelled.",

        "RETRY_INPUT":
            "Invalid option. Please press 1, 2 or 3.",

        "RETRY_CALL":
            "No answer received. Your slot remains reserved.",

        "DO_NOT_CALL":
            "We will not call you again.",

        "CLARIFICATION_REQUIRED":
            "Additional information is required.",

        "SLOT_UNAVAILABLE":
            "Requested time is unavailable. "
            "Your original booking is preserved.",

        "HUMAN_REVIEW":
            "Your case has been recorded for human review."
    }

    responses_hi = {
        "SCHEDULED":
            "आपकी बुकिंग कन्फर्म हो गई है।",

        "RESCHEDULED":
            "आपकी बुकिंग का समय बदल दिया गया है।",

        "CANCELLED":
            "आपकी बुकिंग रद्द कर दी गई है।",

        "RETRY_INPUT":
            "गलत विकल्प। कृपया 1, 2 या 3 दबाएं।",

        "RETRY_CALL":
            "कोई जवाब नहीं मिला। आपका समय सुरक्षित है।",

        "DO_NOT_CALL":
            "हम आपको दोबारा कॉल नहीं करेंगे।",

        "CLARIFICATION_REQUIRED":
            "अधिक जानकारी की आवश्यकता है।",

        "SLOT_UNAVAILABLE":
            "यह समय उपलब्ध नहीं है। आपकी पुरानी बुकिंग सुरक्षित है।",

        "HUMAN_REVIEW":
            "आपका मामला मानव सहायता के लिए दर्ज किया गया है।"
    }

    hindi = (
        details.get("language", state.get("language")) == "hi"
    )

    responses = responses_hi if hindi else responses_en

    response = responses.get(
        action,
        "Your request has been recorded."
    )

    if decision.get("scheduled_slot"):

        label = "बुकिंग का समय: " if hindi else "Appointment time: "

        response += (
            "\n" + label + decision["scheduled_slot"]
        )

    alternatives = decision.get(
        "alternative_slots", []
    )

    if alternatives:

        label = "उपलब्ध समय: " if hindi else "Available options: "

        response += (
            "\n" + label + ", ".join(alternatives)
        )

    questions = decision.get(
        "followup_questions", []
    )

    if questions and not details.get("do_not_call"):

        response += "\n" + "\n".join(questions)

    if rag_result.get("answer"):

        if hindi and not rag_result.get("answer_found"):

            response += (
                "\nइस प्रश्न की सत्यापित जानकारी उपलब्ध नहीं है।"
            )

        else:

            response += "\n" + rag_result["answer"]

    if details.get("urgent"):

        response += (
            "\nउपकरण का उपयोग बंद करें। "
            "सुरक्षित होने पर ही बिजली का कनेक्शन हटाएं।"
            if hindi else
            "\nStop using the appliance. "
            "Disconnect power only if safe to do so."
        )

    if details.get("do_not_call") and action != "DO_NOT_CALL":

        response += (
            "\nहम आपको दोबारा कॉल नहीं करेंगे।"
            if hindi else
            "\nWe will not call you again."
        )

    return {
        "final_response": response,
        "workflow_status": (
            "HUMAN_REVIEW"
            if state.get("human_handoff")
            else "COMPLETED"
        )
    }
