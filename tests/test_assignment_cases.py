import json
from pathlib import Path

from workflow.graph import graph
from database.postgres import get_connection
from database.mongodb import db
from langsmith import Client


TEST_CASES = [
    {
        "name": "Invalid keypad input",
        "visit_id": 2,
        "customer_input": "7",
        "customer_text": None,
        "expected_action": "RETRY_INPUT",
        "expected_handoff": False
    },
    {
        "name": "No answer",
        "visit_id": 3,
        "customer_input": None,
        "customer_text": None,
        "expected_action": "RETRY_CALL",
        "expected_handoff": False
    },
    {
        "name": "Conflicting confirmation",
        "visit_id": 4,
        "customer_input": "1",
        "customer_text":
            "Actually, I will not be home.",
        "expected_action": "HUMAN_REVIEW",
        "expected_handoff": True
    },
    {
        "name": "Ambiguous appointment time",
        "visit_id": 5,
        "customer_input": "3",
        "customer_text":
            "Come sometime after lunch, maybe.",
        "expected_action": "HUMAN_REVIEW",
        "expected_handoff": True
    },
    {
        "name": "Requested slot already occupied",
        "visit_id": 6,
        "customer_input": "3",
        "customer_text": (
            "My microwave is not heating. "
            "My house is near the main bus stop. "
            "Please come at 9 AM."
        ),
        "expected_action": "SLOT_UNAVAILABLE",
        "expected_handoff": False
    },
    {
        "name": "Urgent burning smell",
        "visit_id": 7,
        "customer_input": "1",
        "customer_text": (
            "My washing machine has a burning smell."
        ),
        "expected_action": "HUMAN_REVIEW",
        "expected_handoff": True
    },
    {
        "name": "Unknown repair price",
        "visit_id": 8,
        "customer_input": "1",
        "customer_text":
            "How much will the repair cost?",
        "expected_action": "HUMAN_REVIEW",
        "expected_handoff": True
    },
    {
        "name": "Customer requests no further calls",
        "visit_id": 9,
        "customer_input": "1",
        "customer_text":
            "Do not call me again.",
        "expected_action": "DO_NOT_CALL",
        "expected_handoff": False
    }
]


def run_tests():

    results = []
    passed = 0

    for index, case in enumerate(TEST_CASES, start=1):

        print("\n" + "=" * 60)
        print(f"TEST {index}: {case['name']}")
        print("=" * 60)

        initial_state = {
            "visit_id": case["visit_id"],
            "customer_input": case["customer_input"],
            "customer_text": case["customer_text"],
            "workflow_status": "STARTED",
            "human_handoff": False,
            "errors": []
        }

        try:

            result = graph.invoke(
                initial_state,
                config={
                    "run_name": f"assignment_test_{index}",
                    "tags": [
                        "shramii",
                        "assignment-test",
                        f"case-{index}"
                    ]
                }
            )

            decision = result.get("decision", {})

            actual_action = decision.get("action")
            actual_handoff = result.get("human_handoff")

            test_passed = (
                actual_action == case["expected_action"]
                and actual_handoff == case["expected_handoff"]
                and not result.get("errors")
            )

            print("Expected action:", case["expected_action"])
            print("Actual action:", actual_action)
            print("Expected handoff:", case["expected_handoff"])
            print("Actual handoff:", actual_handoff)
            print("Reason:", decision.get("reason"))
            print("Response:", result.get("final_response"))
            print("Errors:", result.get("errors"))

            if test_passed:
                passed += 1

            results.append({
                "test_number": index,
                "name": case["name"],
                "input": initial_state,
                "expected_action": case["expected_action"],
                "actual_action": actual_action,
                "expected_handoff": case["expected_handoff"],
                "actual_handoff": actual_handoff,
                "details": result.get("details", {}),
                "rag_result": result.get("rag_result", {}),
                "decision": decision,
                "response": result.get("final_response"),
                "errors": result.get("errors", []),
                "passed": test_passed
            })

            print(
                "Result:",
                "PASS" if test_passed else "FAIL"
            )

        except Exception as error:

            print("Result: FAIL")
            print("Error type:", type(error).__name__)

            results.append({
                "test_number": index,
                "name": case["name"],
                "error_type": type(error).__name__,
                "passed": False
            })

    output = {
        "total_tests": len(TEST_CASES),
        "passed": passed,
        "failed": len(TEST_CASES) - passed,
        "results": results
    }

    Path("docs").mkdir(exist_ok=True)

    path = Path("docs/assignment_test_results.json")

    path.write_text(
        json.dumps(
            output,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    Client().flush()

    print("\n===== FINAL TEST RESULT =====")
    print(f"Tests passed: {passed}/{len(TEST_CASES)}")
    print("Results saved:", path)

    if passed != len(TEST_CASES):
        raise SystemExit(1)


if __name__ == "__main__":
    run_tests()
