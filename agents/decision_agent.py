from database.postgres import get_connection
from database.mongodb import save_decision


def make_decision(call_outcome, details=None):

    details = details or {}

    def decision(action, reason, human_handoff=False):

        return {
            "action": action,
            "reason": reason,
            "human_handoff": human_handoff
        }

    # 1. Urgent safety hazards

    if details.get("urgent"):

        return decision(
            "HUMAN_REVIEW",
            "Potential appliance safety hazard requires urgent human attention.",
            True
        )

    # 2. Customer opt-out

    if (
        call_outcome == "DO_NOT_CALL"
        or details.get("do_not_call")
    ):

        return decision(
            "DO_NOT_CALL",
            "Customer requested no further calls."
        )

    # 3. AI extraction failure

    if details.get("rag_unknown"):
        return decision(
            "HUMAN_REVIEW",
            details.get(
                "rag_reason",
                "Verified knowledge-base answer unavailable."
            ),
            True
        )

    if details.get("clarification_unresolved"):
        return decision(
            "HUMAN_REVIEW",
            "Customer details remain unclear; preserve the original booking.",
            True
        )

    if details.get("extraction_failed"):

        return decision(
            "HUMAN_REVIEW",
            "AI extraction failed; preserve the original appointment.",
            True
        )

    # 4. Cancelled appointment

    if call_outcome == "CANCELLED":

        return decision(
            "CANCELLED",
            "Customer cancelled the appointment; release the slot."
        )

    # 5. Invalid keypad response

    if call_outcome == "INVALID_INPUT":

        return decision(
            "RETRY_INPUT",
            "Customer entered an unsupported keypad option."
        )

    # 6. No answer

    if call_outcome == "NO_ANSWER":

        return decision(
            "RETRY_CALL",
            "Customer did not answer; preserve the original booking."
        )

    # 7. Contradictory response

    if details.get("conflicting_response"):

        return decision(
            "CLARIFICATION_REQUIRED",
            "Customer contradicted the earlier confirmation."
        )

    # 8. Customer question

    if details.get("customer_question"):

        return decision(
            "RAG_REQUIRED",
            "Customer question requires knowledge-base retrieval."
        )

    # 9. Ambiguous appointment time

    if details.get("ambiguous_slot"):

        return decision(
            "CLARIFICATION_REQUIRED",
            "Customer provided an unclear appointment time."
        )

    # 10. Missing information

    if details.get("missing_fields"):

        return decision(
            "CLARIFICATION_REQUIRED",
            "Required customer details are missing."
        )

    # 11. Confirm or reschedule

    if call_outcome in (
        "CONFIRMED",
        "RESCHEDULE_REQUESTED"
    ):

        if not all(
            details.get(field)
            for field in (
                "appliance",
                "problem",
                "landmark",
                "preferred_slot"
            )
        ):

            return decision(
                "CLARIFICATION_REQUIRED",
                "Required appointment details are incomplete."
            )

        return decision(
            "CHECK_AVAILABILITY",
            "Customer details collected; verify technician availability."
        )

    # 12. Unknown state

    return decision(
        "HUMAN_REVIEW",
        "Unexpected workflow state requires human review.",
        True
    )


from datetime import date, time

from agents.scheduler import (
    schedule_visit,
    cancel_visit,
    allocate_waiting_list,
    lock_scheduling_tables
)


def decision_agent(
    visit_id,
    call_outcome,
    details=None
):

    details = details or {}

    result = make_decision(
        call_outcome,
        details
    )

    with get_connection() as conn:
        with conn.cursor() as cursor:

            lock_scheduling_tables(cursor)

            cursor.execute("""
                SELECT *
                FROM visits
                WHERE id = %s
                FOR UPDATE
            """, (visit_id,))

            visit = cursor.fetchone()

            if not visit:
                raise ValueError("Visit not found")

            customer_id = visit["customer_id"]

            # Persist opt-out independently of other decisions

            if (
                call_outcome == "DO_NOT_CALL"
                or details.get("do_not_call")
            ):

                cursor.execute("""
                    UPDATE customers
                    SET do_not_call = TRUE
                    WHERE id = %s
                """, (customer_id,))

            action = result["action"]

            # Cancel appointment

            if action == "CANCELLED":

                result = cancel_visit(
                    cursor,
                    visit_id
                )

            # Confirm or reschedule appointment

            elif action == "CHECK_AVAILABILITY":

                result = schedule_visit(
                    cursor,
                    visit_id,
                    details
                )

                # Allocate the previous slot after rescheduling

                if result.get("slot_released"):

                    allocation = allocate_waiting_list(
                        cursor,
                        result["technician_id"],
                        date.fromisoformat(
                            result["scheduled_date"]
                        ),
                        time.fromisoformat(
                            result["previous_slot"]
                        )
                    )

                    result["waiting_list_allocation"] = (
                        allocation
                    )

            # Preserve unresolved appointments

            elif action == "RETRY_CALL":

                cursor.execute("""
                    UPDATE visits
                    SET status = 'NO_ANSWER'
                    WHERE id = %s
                      AND status != 'CANCELLED'
                """, (visit_id,))

            elif action == "CLARIFICATION_REQUIRED":

                result["followup_questions"] = (
                    details.get("followup_questions", [])
                )

            # Persist human review

            if result.get("human_handoff"):

                cursor.execute("""
                    UPDATE visits
                    SET status = 'HUMAN_REVIEW'
                    WHERE id = %s
                      AND status != 'CANCELLED'
                """, (visit_id,))

    # PostgreSQL transaction completed

    result["visit_id"] = visit_id
    result["customer_id"] = customer_id
    result["call_outcome"] = call_outcome

    # Save decision in MongoDB

    document_id = save_decision(result)

    result["decision_log_id"] = document_id

    allocation = result.get("waiting_list_allocation")

    if allocation:

        allocation_log_id = save_decision({
            **allocation,
            "source_visit_id": visit_id
        })

        result["allocation_log_id"] = allocation_log_id

    return result
