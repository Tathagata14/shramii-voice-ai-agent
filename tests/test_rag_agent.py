from agents.rag_agent import rag_agent


TEST_CASES = [
    {
        "name": "Known AC servicing price",
        "question": "How much does AC general servicing cost?",
        "expected": True,
        "expected_text": "599"
    },
    {
        "name": "Known inspection price",
        "question": "What is the washing machine inspection charge?",
        "expected": True,
        "expected_text": "299"
    },
    {
        "name": "Known cancellation policy",
        "question": "How can I cancel my appointment?",
        "expected": True,
        "expected_text": "2"
    },
    {
        "name": "Unknown replacement price",
        "question": "How much does refrigerator compressor replacement cost?",
        "expected": False
    },
    {
        "name": "Unknown repair cost",
        "question": "How much will the repair cost?",
        "expected": False
    },
    {
        "name": "Hindi pricing question",
        "question": "एसी की सामान्य सर्विस का कितना खर्च है?",
        "expected": True,
        "expected_text": "599"
    },
    {
        "name": "Unrelated question",
        "question": "Who won the football world cup?",
        "expected": False
    }
]


def run_tests():

    passed = 0

    for index, test in enumerate(TEST_CASES, 1):

        print(f"\nTEST {index}: {test['name']}")

        result = rag_agent(test["question"])

        print("Question:", test["question"])
        print("Answer:", result["answer"])
        print("Answer found:", result["answer_found"])
        print("Human handoff:", result["human_handoff"])
        print("Reason:", result["reason"])

        assert result["answer_found"] == test["expected"]

        assert (
            result["human_handoff"]
            == (not test["expected"])
        )

        if "expected_text" in test:

            assert (
                test["expected_text"]
                in result["answer"]
            )

        passed += 1

        print("Result: PASS")

    print("\n===== FINAL RESULT =====")
    print(f"Tests passed: {passed}/{len(TEST_CASES)}")


if __name__ == "__main__":
    run_tests()
