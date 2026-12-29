from database.postgres import get_connection
from agents.scheduler import schedule_visit


def run_tests():

    print("===== SCHEDULER INTEGRATION TESTS =====")

    with get_connection() as conn:
        with conn.cursor() as cursor:

            try:

                # TEST 1: Confirm existing appointment

                details = {
                    "appliance": "AC",
                    "problem": "Not cooling",
                    "landmark": "SBI ATM",
                    "preferred_slot": "09:00"
                }

                result = schedule_visit(
                    cursor, 1, details
                )

                assert result["action"] == "SCHEDULED"

                print("\nTEST 1: Confirm appointment")
                print(result)
                print("Result: PASS")

                # TEST 2: Request occupied slot

                details["preferred_slot"] = "10:00"

                result = schedule_visit(
                    cursor, 1, details
                )

                assert (
                    result["action"]
                    == "SLOT_UNAVAILABLE"
                )

                cursor.execute("""
                    SELECT time_slot
                    FROM visits
                    WHERE id = 1
                """)

                assert (
                    str(cursor.fetchone()["time_slot"])
                    == "09:00:00"
                )

                print("\nTEST 2: Occupied slot")
                print(result)
                print("Original booking preserved")
                print("Result: PASS")

                # TEST 3: Successful rescheduling

                details = {
                    "appliance": "Washing Machine",
                    "problem": "Not spinning",
                    "landmark": "City Mall",
                    "preferred_slot": "14:00"
                }

                result = schedule_visit(
                    cursor, 5, details
                )

                assert result["action"] == "RESCHEDULED"

                assert result["slot_released"]

                print("\nTEST 3: Reschedule appointment")
                print(result)
                print("Result: PASS")

                # TEST 4: Hindi appliance normalization

                details = {
                    "appliance": "फ्रिज",
                    "problem": "ठंडा नहीं हो रहा है",
                    "landmark": "हनुमान मंदिर",
                    "preferred_slot": "10:00"
                }

                result = schedule_visit(
                    cursor, 2, details
                )

                assert result["action"] == "SCHEDULED"

                print("\nTEST 4: Hindi appliance")
                print(result)
                print("Result: PASS")

                # TEST 5: Repeated scheduling

                result = schedule_visit(
                    cursor, 2, details
                )

                cursor.execute("""
                    SELECT COUNT(*) AS count
                    FROM final_schedule
                    WHERE visit_id = 2
                """)

                assert cursor.fetchone()["count"] == 1

                print("\nTEST 5: Duplicate request")
                print("Only one final schedule record")
                print("Result: PASS")

                print("\n===== FINAL RESULT =====")
                print("Tests passed: 5/5")

            finally:

                conn.rollback()

                print("All temporary changes rolled back.")


if __name__ == "__main__":
    run_tests()
