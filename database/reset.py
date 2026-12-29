import argparse

from database.postgres import get_connection
from database.mongodb import db
from database.seed import seed_database


EXPECTED_DATABASE = "shramii_voice_agent"


def reset_mock_data():

    # Safety checks

    if db.name != EXPECTED_DATABASE:
        raise RuntimeError(
            "Unexpected MongoDB database. Reset aborted."
        )

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT current_database() AS name
            """)

            database_name = cursor.fetchone()["name"]

            if database_name != EXPECTED_DATABASE:
                raise RuntimeError(
                    "Unexpected PostgreSQL database. Reset aborted."
                )

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM customers
                WHERE phone NOT LIKE 'MOCK-%'
            """)

            if cursor.fetchone()["total"] > 0:
                raise RuntimeError(
                    "Non-mock customers detected. Reset aborted."
                )

            cursor.execute("""
                TRUNCATE TABLE
                    final_schedule,
                    call_responses,
                    waiting_list,
                    visits,
                    technicians,
                    customers
                RESTART IDENTITY
            """)

    print("PostgreSQL mock records cleared.")

    collections = [
        "call_transcripts",
        "extracted_details",
        "decision_logs"
    ]

    for collection in collections:

        result = db[collection].delete_many({})

        print(
            collection,
            "- deleted:",
            result.deleted_count
        )

    seed_database()

    print("\nMock database reset successfully!")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Reset the Shramii mock dataset"
    )

    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Confirm deletion of existing mock records"
    )

    args = parser.parse_args()

    if not args.confirm:

        parser.error(
            "Use --confirm to explicitly authorize the reset."
        )

    reset_mock_data()
