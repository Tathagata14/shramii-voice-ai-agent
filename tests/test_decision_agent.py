from agents.decision_agent import make_decision


COMPLETE_DETAILS = {
    "appliance": "AC",
    "problem": "Not cooling",
    "landmark": "SBI ATM",
    "preferred_slot": "10:00",
    "missing_fields": []
}


TEST_CASES = [
    (
        "Confirmed appointment",
        "CONFIRMED",
        COMPLETE_DETAILS,
        "CHECK_AVAILABILITY"
    ),
    (
        "Cancelled appointment",
        "CANCELLED",
        {},
        "CANCELLED"
    ),
    (
        "Reschedule request",
        "RESCHEDULE_REQUESTED",
        COMPLETE_DETAILS,
        "CHECK_AVAILABILITY"
    ),
    (
        "Invalid keypad input",
        "INVALID_INPUT",
        {},
        "RETRY_INPUT"
    ),
    (
        "No answer",
        "NO_ANSWER",
        {},
        "RETRY_CALL"
    ),
    (
        "Conflicting response",
        "CONFIRMED",
        {"conflicting_response": True},
        "CLARIFICATION_REQUIRED"
    ),
    (
        "Ambiguous time",
        "CONFIRMED",
        {"ambiguous_slot": True},
        "CLARIFICATION_REQUIRED"
    ),
    (
        "Urgent burning smell",
        "CONFIRMED",
        {"urgent": True},
        "HUMAN_REVIEW"
    ),
    (
        "Pricing question",
        "CONFIRMED",
        {
            "customer_question":
                "How much will the repair cost?"
        },
        "RAG_REQUIRED"
    ),
    (
        "Customer opt-out",
        "DO_NOT_CALL",
        {},
        "DO_NOT_CALL"
    ),
    (
        "Opt-out during detail collection",
        "CONFIRMED",
        {
            "do_not_call": True,
            "conflicting_response": True
        },
        "DO_NOT_CALL"
    ),
    (
        "Missing customer information",
        "CONFIRMED",
        {"missing_fields": ["landmark"]},
        "CLARIFICATION_REQUIRED"
    ),
    (
        "Gemini API failure",
        "CONFIRMED",
        {"extraction_failed": True},
        "HUMAN_REVIEW"
    ),
    (
        "Unknown workflow state",
        "UNKNOWN",
        {},
        "HUMAN_REVIEW"
    )
]


def run_tests():

    passed = 0

    print("===== DECISION AGENT TESTS =====")

    for name, outcome, details, expected in TEST_CASES:

        result = make_decision(outcome, details)

        success = (
            result["action"] == expected
            and bool(result["reason"])
            and result["human_handoff"]
                == (expected == "HUMAN_REVIEW")
        )

        if success:
            passed += 1

        print("\nTest:", name)
        print("Expected:", expected)
        print("Actual:", result["action"])
        print("Reason:", result["reason"])
        print("Human handoff:", result["human_handoff"])
        print("Result:", "PASS" if success else "FAIL")

    print("\n===== FINAL RESULT =====")
    print(f"Tests passed: {passed}/{len(TEST_CASES)}")

    if passed != len(TEST_CASES):
        raise SystemExit(1)


if __name__ == "__main__":
    run_tests()
