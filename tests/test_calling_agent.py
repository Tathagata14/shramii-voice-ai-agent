from agents.calling_agent import calling_agent
from database.postgres import get_connection
from database.mongodb import db
from bson import ObjectId


TEST_CASES = [
    ("1", "CONFIRMED"),
    ("2", "CANCELLED"),
    ("3", "RESCHEDULE_REQUESTED"),
    ("7", "INVALID_INPUT"),
    (None, "NO_ANSWER"),
    ("Do not call me again", "DO_NOT_CALL")
]


def run_tests():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    v.id,
                    v.status,
                    v.customer_id,
                    c.do_not_call
                FROM visits v
                JOIN customers c
                    ON v.customer_id = c.id
                WHERE v.status = 'BOOKED'
                  AND c.do_not_call = FALSE
                ORDER BY v.id
                LIMIT 6
            """)

            visits = cursor.fetchall()

    if len(visits) < 6:
        raise RuntimeError("Not enough mock visits for testing")

    passed = 0

    print("===== CALLING AGENT INTEGRATION TEST =====")

    for visit, test in zip(visits, TEST_CASES):

        customer_input, expected = test
        result = None

        try:

            result = calling_agent(
                visit["id"],
                customer_input
            )

            with get_connection() as conn:
                with conn.cursor() as cursor:

                    cursor.execute("""
                        SELECT
                            v.status,
                            c.do_not_call
                        FROM visits v
                        JOIN customers c
                            ON v.customer_id = c.id
                        WHERE v.id = %s
                    """, (visit["id"],))

                    updated = cursor.fetchone()

                    cursor.execute("""
                        SELECT outcome
                        FROM call_responses
                        WHERE id = %s
                    """, (result["call_response_id"],))

                    saved_response = cursor.fetchone()

            transcript = db["call_transcripts"].find_one({
                "_id": ObjectId(result["transcript_id"])
            })

            expected_status = (
                visit["status"]
                if expected in ("INVALID_INPUT", "DO_NOT_CALL")
                else expected
            )

            expected_opt_out = (
                expected == "DO_NOT_CALL"
                or visit["do_not_call"]
            )

            assert result["outcome"] == expected
            assert updated["status"] == expected_status
            assert updated["do_not_call"] == expected_opt_out
            assert saved_response["outcome"] == expected
            assert transcript is not None
            assert transcript["outcome"] == expected

            if expected == "DO_NOT_CALL":

                skipped = calling_agent(visit["id"], "1")

                assert skipped["call_skipped"] is True

            passed += 1

            print(f"\nInput: {customer_input}")
            print("Outcome:", result["outcome"])
            print("PostgreSQL: PASS")
            print("MongoDB: PASS")
            print("Result: PASS")

        except Exception as error:

            print(f"\nInput: {customer_input}")
            print("Result: FAIL")
            print("Error:", error)

        finally:

            with get_connection() as conn:
                with conn.cursor() as cursor:

                    cursor.execute("""
                        UPDATE visits
                        SET status = %s
                        WHERE id = %s
                    """, (
                        visit["status"],
                        visit["id"]
                    ))

                    cursor.execute("""
                        UPDATE customers
                        SET do_not_call = %s
                        WHERE id = %s
                    """, (
                        visit["do_not_call"],
                        visit["customer_id"]
                    ))

                    if result and result.get("call_response_id"):

                        cursor.execute("""
                            DELETE FROM call_responses
                            WHERE id = %s
                        """, (result["call_response_id"],))

            if result and result.get("transcript_id"):

                db["call_transcripts"].delete_one({
                    "_id": ObjectId(result["transcript_id"])
                })

    print("\n===== FINAL RESULT =====")
    print(f"Tests passed: {passed}/{len(TEST_CASES)}")
    print("Original booking statuses restored.")

    if passed != len(TEST_CASES):
        raise SystemExit(1)


if __name__ == "__main__":
    run_tests()
