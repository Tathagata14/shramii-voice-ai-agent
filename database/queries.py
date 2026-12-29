from database.postgres import get_connection
from database.mongodb import db


def get_dashboard_stats():

    tables = {
        "customers": "customers",
        "technicians": "technicians",
        "visits": "visits",
        "waiting_list": "waiting_list",
        "call_responses": "call_responses",
        "final_schedule": "final_schedule"
    }

    stats = {}

    with get_connection() as conn:
        with conn.cursor() as cursor:

            for key, table in tables.items():

                cursor.execute(
                    f"SELECT COUNT(*) AS total FROM {table}"
                )

                stats[key] = cursor.fetchone()["total"]

    stats["human_handoffs"] = db[
        "decision_logs"
    ].count_documents({
        "human_handoff": True
    })

    return stats


def get_all_visits():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    v.id AS visit_id,
                    c.id AS customer_id,
                    c.name AS customer,
                    c.language,
                    c.address,
                    c.do_not_call,
                    t.name AS technician,
                    v.appliance,
                    v.problem_description,
                    v.visit_date,
                    v.time_slot,
                    v.status
                FROM visits v
                JOIN customers c
                    ON v.customer_id = c.id
                LEFT JOIN technicians t
                    ON v.technician_id = t.id
                ORDER BY v.id
            """)

            return cursor.fetchall()


def get_waiting_list():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    w.id,
                    c.name AS customer,
                    c.do_not_call,
                    w.appliance,
                    w.problem_description,
                    w.preferred_date,
                    w.preferred_slot,
                    w.priority,
                    w.status
                FROM waiting_list w
                JOIN customers c
                    ON w.customer_id = c.id
                ORDER BY w.priority DESC, w.id
            """)

            return cursor.fetchall()


def get_call_responses():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    r.id,
                    r.visit_id,
                    c.name AS customer,
                    r.pressed_key,
                    r.outcome,
                    r.response_text,
                    r.created_at
                FROM call_responses r
                JOIN visits v
                    ON r.visit_id = v.id
                JOIN customers c
                    ON v.customer_id = c.id
                ORDER BY r.created_at DESC
            """)

            return cursor.fetchall()


def get_recent_logs(collection, limit=100):

    allowed_collections = {
        "call_transcripts",
        "extracted_details",
        "decision_logs"
    }

    if collection not in allowed_collections:

        raise ValueError("Invalid collection")

    return list(
        db[collection]
        .find({}, {"_id": 0})
        .sort("created_at", -1)
        .limit(limit)
    )
