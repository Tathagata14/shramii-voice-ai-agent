import json

from database.postgres import get_connection

from agents.scheduler import (
    cancel_visit,
    allocate_waiting_list,
    check_availability
)


def run_tests():

    print("===== WAITING LIST TESTS =====")

    with get_connection() as conn:
        with conn.cursor() as cursor:

            try:

                # TEST 1: Cancel Priya's appointment

                result = cancel_visit(cursor, 2)

                assert result["action"] == "CANCELLED"

                allocation = result["waiting_list_allocation"]

                assert allocation is not None

                assert (
                    allocation["customer_name"]
                    == "Karan Shah"
                )

                assert (
                    allocation["scheduled_slot"]
                    == "10:00"
                )

                print("\nTEST 1: Cancellation and allocation")

                print(json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                ))

                print("Result: PASS")

                # TEST 2: Verify waiting-list status

                cursor.execute("""
                    SELECT status
                    FROM waiting_list
                    WHERE id = %s
                """, (
                    allocation["waiting_list_id"],
                ))

                assert (
                    cursor.fetchone()["status"]
                    == "SCHEDULED"
                )

                print("\nTEST 2: Waiting-list status")
                print("Status: SCHEDULED")
                print("Result: PASS")

                # TEST 3: Prevent duplicate allocation

                cursor.execute("""
                    SELECT technician_id,
                           visit_date,
                           time_slot
                    FROM visits
                    WHERE id = 2
                """)

                visit = cursor.fetchone()

                duplicate = allocate_waiting_list(
                    cursor,
                    visit["technician_id"],
                    visit["visit_date"],
                    visit["time_slot"]
                )

                assert duplicate is None

                print("\nTEST 3: Duplicate allocation")
                print("Duplicate allocation prevented")
                print("Result: PASS")

                # TEST 4: Check occupied released slot

                available = check_availability(
                    cursor,
                    visit["technician_id"],
                    visit["visit_date"],
                    visit["time_slot"]
                )

                assert available is False

                print("\nTEST 4: Slot protection")
                print("Allocated slot is occupied")
                print("Result: PASS")

                # TEST 5: Cancel Sneha's appointment

                result = cancel_visit(cursor, 4)

                allocation = result["waiting_list_allocation"]

                assert allocation is not None

                assert (
                    allocation["customer_name"]
                    == "Sanjay Yadav"
                )

                print("\nTEST 5: Priority-based allocation")

                print(json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                ))

                print("Result: PASS")

                print("\n===== FINAL RESULT =====")
                print("Tests passed: 5/5")

            finally:

                conn.rollback()

                print("All temporary changes rolled back.")


if __name__ == "__main__":
    run_tests()
