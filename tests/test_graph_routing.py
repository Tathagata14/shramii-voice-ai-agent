from workflow.graph import (
    route_after_call,
    route_after_details,
    route_after_decision
)


TESTS = [

    (
        "Confirmed appointment",
        route_after_call,
        {
            "call_result": {
                "needs_detail_agent": True
            }
        },
        "detail_agent"
    ),

    (
        "Cancelled appointment",
        route_after_call,
        {
            "call_result": {
                "needs_detail_agent": False
            }
        },
        "decision_agent"
    ),

    (
        "Customer pricing question",
        route_after_details,
        {
            "call_outcome": "CONFIRMED",
            "details": {
                "customer_question":
                    "How much will the repair cost?"
            }
        },
        "rag_agent"
    ),

    (
        "Urgent appliance issue",
        route_after_details,
        {
            "call_outcome": "CONFIRMED",
            "details": {
                "urgent": True,
                "customer_question": "Repair cost?"
            }
        },
        "decision_agent"
    ),

    (
        "Customer opt-out",
        route_after_details,
        {
            "call_outcome": "CONFIRMED",
            "details": {
                "do_not_call": True
            }
        },
        "decision_agent"
    ),

    (
        "Normal scheduling decision",
        route_after_decision,
        {
            "human_handoff": False
        },
        "final_response"
    ),

    (
        "Human escalation",
        route_after_decision,
        {
            "human_handoff": True
        },
        "human_handoff"
    ),

    (
        "Gemini extraction failure",
        route_after_details,
        {
            "call_outcome": "CONFIRMED",
            "details": {
                "extraction_failed": True
            }
        },
        "decision_agent"
    )

]


def run_tests():

    passed = 0

    print("===== LANGGRAPH ROUTING TESTS =====")

    for name, function, state, expected in TESTS:

        actual = function(state)

        print("\nTest:", name)
        print("Expected:", expected)
        print("Actual:", actual)

        assert actual == expected, name

        passed += 1

        print("Result: PASS")

    print("\n===== FINAL RESULT =====")
    print(f"Tests passed: {passed}/{len(TESTS)}")


if __name__ == "__main__":

    run_tests()
