from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from database.postgres import get_connection


TOMORROW = (
    datetime.now(ZoneInfo("Asia/Kolkata")).date()
    + timedelta(days=1)
)

CUSTOMERS = [
    ("Rahul Sharma", "Indiranagar", "en"),
    ("Priya Singh", "Whitefield", "hi"),
    ("Amit Verma", "Koramangala", "hi"),
    ("Sneha Das", "HSR Layout", "en"),
    ("Rohan Gupta", "Marathahalli", "hi"),
    ("Anjali Patel", "BTM Layout", "en"),
    ("Vikram Kumar", "Electronic City", "hi"),
    ("Neha Roy", "Jayanagar", "en"),
    ("Arjun Mehta", "Bellandur", "en"),
    ("Pooja Mishra", "Hebbal", "hi"),
    ("Karan Shah", "JP Nagar", "en"),
    ("Divya Rao", "Yelahanka", "en"),
    ("Sanjay Yadav", "Banashankari", "hi"),
    ("Meera Joshi", "Sarjapur", "hi"),
]

TECHNICIANS = [
    ("Technician A", "AC and Refrigerator"),
    ("Technician B", "Washing Machine and Microwave"),
    ("Technician C", "General Appliance Repair"),
]

VISITS = [
    (1, 1, "AC", "Not cooling", 9),
    (2, 1, "Refrigerator", "Not cooling", 10),
    (3, 1, "AC", "Water leakage", 11),
    (4, 1, "Refrigerator", "Unusual noise", 14),
    (5, 2, "Washing Machine", "Not spinning", 9),
    (6, 2, "Microwave", "Not heating", 10),
    (7, 2, "Washing Machine", "Water leakage", 11),
    (8, 3, "Water Purifier", "Low water flow", 9),
    (9, 3, "Geyser", "Not heating", 10),
    (10, 3, "Mixer Grinder", "Not starting", 14),
]

WAITING_LIST = [
    (11, "AC", "Weak cooling", 10, 3),
    (12, "Washing Machine", "Drainage issue", 11, 2),
    (13, "Refrigerator", "Not cooling", 14, 4),
    (14, "Geyser", "Water not heating", 9, 1),
]


def seed_database():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            # Prevent accidental duplicate seeding
            cursor.execute(
                "SELECT COUNT(*) AS count FROM customers"
            )

            if cursor.fetchone()["count"] > 0:
                print("Database already contains customers.")
                print("Seeding skipped to protect existing data.")
                return

            customer_ids = {}
            technician_ids = {}

            # Insert customers
            for index, customer in enumerate(CUSTOMERS, 1):

                name, address, language = customer

                cursor.execute("""
                    INSERT INTO customers
                    (name, phone, address, language)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                """, (
                    name,
                    f"MOCK-{index:04d}",
                    address + ", Bengaluru",
                    language
                ))

                customer_ids[index] = cursor.fetchone()["id"]

            # Insert technicians
            for index, technician in enumerate(TECHNICIANS, 1):

                cursor.execute("""
                    INSERT INTO technicians
                    (name, specialization)
                    VALUES (%s, %s)
                    RETURNING id
                """, technician)

                technician_ids[index] = cursor.fetchone()["id"]

            # Insert tomorrow's visits
            for customer, technician, appliance, problem, hour in VISITS:

                cursor.execute("""
                    INSERT INTO visits (
                        customer_id,
                        technician_id,
                        appliance,
                        problem_description,
                        visit_date,
                        time_slot,
                        status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, 'BOOKED')
                """, (
                    customer_ids[customer],
                    technician_ids[technician],
                    appliance,
                    problem,
                    TOMORROW,
                    time(hour, 0)
                ))

            # Insert waiting-list customers
            for customer, appliance, problem, hour, priority in WAITING_LIST:

                cursor.execute("""
                    INSERT INTO waiting_list (
                        customer_id,
                        appliance,
                        problem_description,
                        preferred_date,
                        preferred_slot,
                        priority
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    customer_ids[customer],
                    appliance,
                    problem,
                    TOMORROW,
                    time(hour, 0),
                    priority
                ))

    print("===== DATABASE SEEDING SUCCESSFUL =====")
    print("Visit date:", TOMORROW)
    print("Customers:", len(CUSTOMERS))
    print("Technicians:", len(TECHNICIANS))
    print("Booked visits:", len(VISITS))
    print("Waiting-list customers:", len(WAITING_LIST))


if __name__ == "__main__":
    seed_database()
