from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database.postgres import get_connection
from agents.scheduler import lock_scheduling_tables


def get_tomorrow():

    return (
        datetime.now(ZoneInfo("Asia/Kolkata")).date()
        + timedelta(days=1)
    )


def generate_daily_schedule(schedule_date=None):

    schedule_date = schedule_date or get_tomorrow()

    with get_connection() as conn:
        with conn.cursor() as cursor:

            lock_scheduling_tables(cursor)

            # Remove cancelled appointments

            cursor.execute("""
                DELETE FROM final_schedule f
                USING visits v
                WHERE f.visit_id = v.id
                AND v.status = 'CANCELLED'
                AND f.scheduled_date = %s
            """, (schedule_date,))

            # Include all active appointments

            cursor.execute("""
                INSERT INTO final_schedule (
                    technician_id,
                    customer_id,
                    visit_id,
                    scheduled_date,
                    time_slot,
                    decision_reason
                )
                SELECT
                    v.technician_id,
                    v.customer_id,
                    v.id,
                    v.visit_date,
                    v.time_slot,
                    CASE

                        WHEN v.status = 'CONFIRMED'
                        THEN 'Customer confirmed the appointment.'

                        WHEN v.status = 'NO_ANSWER'
                        THEN 'Original slot reserved; customer did not answer.'

                        WHEN v.status = 'HUMAN_REVIEW'
                        THEN 'Original slot reserved pending human review.'

                        WHEN v.status = 'RESCHEDULE_REQUESTED'
                        THEN 'Original slot reserved pending rescheduling.'

                        ELSE 'Original booking reserved pending confirmation.'

                    END

                FROM visits v

                WHERE v.visit_date = %s
                AND v.status != 'CANCELLED'
                AND v.technician_id IS NOT NULL

                ON CONFLICT (visit_id) DO NOTHING

            """, (schedule_date,))

            inserted = cursor.rowcount

    return {
        "schedule_date": str(schedule_date),
        "new_schedule_entries": inserted
    }


def get_daily_schedule(schedule_date=None):

    schedule_date = schedule_date or get_tomorrow()

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    t.name AS technician,
                    c.name AS customer,
                    COALESCE(
                        v.appliance,
                        w.appliance
                    ) AS appliance,
                    f.scheduled_date,
                    f.time_slot,
                    COALESCE(
                        v.status,
                        w.status
                    ) AS booking_status,
                    CASE
                        WHEN f.waiting_list_id IS NOT NULL
                        THEN 'WAITING_LIST'
                        ELSE 'ORIGINAL_BOOKING'
                    END AS booking_source,
                    f.decision_reason

                FROM final_schedule f

                JOIN technicians t
                    ON f.technician_id = t.id

                JOIN customers c
                    ON f.customer_id = c.id

                LEFT JOIN visits v
                    ON f.visit_id = v.id

                LEFT JOIN waiting_list w
                    ON f.waiting_list_id = w.id

                WHERE f.scheduled_date = %s

                ORDER BY t.name, f.time_slot

            """, (schedule_date,))

            return cursor.fetchall()


if __name__ == "__main__":

    result = generate_daily_schedule()

    print("===== SCHEDULE GENERATION =====")
    print(result)

    schedule = get_daily_schedule()

    current_technician = None

    for booking in schedule:

        if booking["technician"] != current_technician:

            current_technician = booking["technician"]

            print("\n" + "=" * 60)
            print(current_technician)
            print("=" * 60)

        print(
            booking["time_slot"].strftime("%H:%M"),
            "|", booking["customer"],
            "|", booking["appliance"],
            "|", booking["booking_status"]
        )

        print("Reason:", booking["decision_reason"])

    print("\n===== SUMMARY =====")
    print("Total reserved/scheduled appointments:", len(schedule))
