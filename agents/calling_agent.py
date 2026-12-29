from database.postgres import get_connection
from database.mongodb import save_transcript


def get_call_prompt(customer_name, language="en"):

    if language == "hi":
        return (
            f"नमस्ते {customer_name}, "
            "आपकी कल की सर्विस बुकिंग के लिए कॉल है। "
            "बुकिंग कन्फर्म करने के लिए 1 दबाएं, "
            "रद्द करने के लिए 2 दबाएं, "
            "समय बदलने के लिए 3 दबाएं।"
        )

    return (
        f"Hello {customer_name}, "
        "this is a reminder for your appliance "
        "repair appointment tomorrow. "
        "Press 1 to confirm, "
        "press 2 to cancel, "
        "or press 3 to reschedule."
    )


def classify_response(customer_input):

    if customer_input is None:
        return "NO_ANSWER"

    response = str(customer_input).strip().lower()

    if response in ("", "no answer", "timeout"):
        return "NO_ANSWER"

    opt_out_phrases = [
        "do not call",
        "don't call",
        "stop calling",
        "मत कॉल",
        "फोन मत करना",
        "call mat karna"
    ]

    if any(phrase in response for phrase in opt_out_phrases):
        return "DO_NOT_CALL"

    outcomes = {
        "1": "CONFIRMED",
        "2": "CANCELLED",
        "3": "RESCHEDULE_REQUESTED"
    }

    return outcomes.get(response, "INVALID_INPUT")


def get_agent_response(outcome, language="en"):

    english = {
        "CONFIRMED":
            "Thank you. Your appointment is confirmed.",

        "CANCELLED":
            "Your appointment has been cancelled.",

        "RESCHEDULE_REQUESTED":
            "Certainly. Please tell us your preferred time.",

        "INVALID_INPUT":
            "Invalid input. Please press 1, 2 or 3.",

        "NO_ANSWER":
            "No answer received. Call recorded for follow-up.",

        "DO_NOT_CALL":
            "Understood. We will not call you again."
    }

    hindi = {
        "CONFIRMED":
            "धन्यवाद। आपकी बुकिंग कन्फर्म हो गई है।",

        "CANCELLED":
            "आपकी बुकिंग रद्द कर दी गई है।",

        "RESCHEDULE_REQUESTED":
            "कृपया अपना पसंदीदा समय बताएं।",

        "INVALID_INPUT":
            "गलत विकल्प। कृपया 1, 2 या 3 दबाएं।",

        "NO_ANSWER":
            "कोई जवाब नहीं मिला।",

        "DO_NOT_CALL":
            "ठीक है। हम आपको दोबारा कॉल नहीं करेंगे।"
    }

    messages = hindi if language == "hi" else english

    return messages[outcome]


def calling_agent(visit_id, customer_input):

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    v.id AS visit_id,
                    v.customer_id,
                    v.status,
                    c.name,
                    c.language,
                    c.do_not_call
                FROM visits v
                JOIN customers c
                    ON v.customer_id = c.id
                WHERE v.id = %s
                FOR UPDATE OF v, c
            """, (visit_id,))

            visit = cursor.fetchone()

            if not visit:
                raise ValueError("Visit not found")

            if visit["do_not_call"]:
                return {
                    "visit_id": visit_id,
                    "customer_id": visit["customer_id"],
                    "outcome": "DO_NOT_CALL",
                    "response": "Customer has opted out.",
                    "call_skipped": True,
                    "needs_detail_agent": False
                }

            language = visit["language"]

            prompt = get_call_prompt(
                visit["name"],
                language
            )

            outcome = classify_response(customer_input)

            response = get_agent_response(
                outcome,
                language
            )

            raw_input = (
                None if customer_input is None
                else str(customer_input)
            )

            pressed_key = (
                raw_input.strip()
                if raw_input and raw_input.strip().isdigit()
                and len(raw_input.strip()) <= 20
                else None
            )

            cursor.execute("""
                INSERT INTO call_responses (
                    visit_id,
                    pressed_key,
                    outcome,
                    response_text
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, (
                visit_id,
                pressed_key,
                outcome,
                raw_input
            ))

            call_response_id = cursor.fetchone()["id"]

            if outcome in (
                "CONFIRMED",
                "CANCELLED",
                "RESCHEDULE_REQUESTED",
                "NO_ANSWER"
            ):

                cursor.execute("""
                    UPDATE visits
                    SET status = %s
                    WHERE id = %s
                """, (outcome, visit_id))

            elif outcome == "DO_NOT_CALL":

                cursor.execute("""
                    UPDATE customers
                    SET do_not_call = TRUE
                    WHERE id = %s
                """, (visit["customer_id"],))

    transcript_id = save_transcript({
        "visit_id": visit_id,
        "customer_id": visit["customer_id"],
        "call_response_id": call_response_id,
        "language": language,
        "agent_prompt": prompt,
        "customer_input": raw_input,
        "agent_response": response,
        "outcome": outcome
    })

    return {
        "visit_id": visit_id,
        "customer_id": visit["customer_id"],
        "customer_name": visit["name"],
        "language": language,
        "prompt": prompt,
        "outcome": outcome,
        "response": response,
        "transcript_id": transcript_id,
        "call_response_id": call_response_id,
        "needs_detail_agent": outcome in (
            "CONFIRMED",
            "RESCHEDULE_REQUESTED"
        )
    }
