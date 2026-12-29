import json

from agents.detail_agent import extract_customer_details


TEST_CASES = [
    {
        "name": "English response",
        "text": (
            "My washing machine is leaking water. "
            "I live near the SBI ATM. "
            "Please come at 11 AM."
        ),
        "expected": {
            "preferred_slot": "11:00",
            "language": "en",
            "urgent": False,
            "missing_fields": []
        }
    },
    {
        "name": "Hindi response",
        "text": (
            "मेरा फ्रिज ठंडा नहीं हो रहा है। "
            "मेरा घर हनुमान मंदिर के पास है। "
            "दोपहर 2 बजे आ जाइए।"
        ),
        "expected": {
            "preferred_slot": "14:00",
            "language": "hi",
            "urgent": False,
            "missing_fields": []
        }
    },
    {
        "name": "Ambiguous time slot",
        "text": "Come sometime after lunch, maybe.",
        "expected": {
            "preferred_slot": None,
            "ambiguous_slot": True
        }
    },
    {
        "name": "Conflicting confirmation",
        "text": "Actually, I will not be home.",
        "expected": {
            "conflicting_response": True
        }
    },
    {
        "name": "Urgent safety hazard",
        "text": (
            "My washing machine has a burning smell."
        ),
        "expected": {
            "urgent": True
        }
    },
    {
        "name": "Customer pricing question",
        "text": "How much will the repair cost?",
        "expected": {
            "urgent": False
        },
        "question_required": True
    },
    {
        "name": "Customer opt-out",
        "text": "Do not call me again.",
        "expected": {
            "do_not_call": True
        }
    }
]


def run_tests():

    passed = 0

    print("===== DETAIL AGENT TESTS =====")

    for index, case in enumerate(TEST_CASES, start=1):

        print(f"\nTEST {index}: {case['name']}")
        print("Input:", case["text"])

        try:

            result = extract_customer_details(
                case["text"],
                call_outcome="CONFIRMED"
            )

            print(json.dumps(
                result,
                indent=2,
                ensure_ascii=False
            ))

            errors = []

            for field, expected in case["expected"].items():

                actual = result.get(field)

                if actual != expected:
                    errors.append(
                        f"{field}: expected {expected}, "
                        f"received {actual}"
                    )

            if case.get("question_required"):
                if not result.get("customer_question"):
                    errors.append(
                        "Customer question was not extracted"
                    )

            if errors:

                print("Result: FAIL")

                for error in errors:
                    print("Error:", error)

            else:

                passed += 1
                print("Result: PASS")

        except Exception as error:

            print("Result: ERROR")
            print("Error:", error)

    print("\n===== FINAL RESULT =====")
    print(f"Tests passed: {passed}/{len(TEST_CASES)}")

    if passed != len(TEST_CASES):
        raise SystemExit(1)


if __name__ == "__main__":
    run_tests()
