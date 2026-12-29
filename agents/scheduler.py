from datetime import time

from database.postgres import get_connection


AVAILABLE_SLOTS = [
    time(9, 0),
    time(10, 0),
    time(11, 0),
    time(14, 0)
]


def is_compatible(specialization, appliance):

    specialization = specialization.lower().strip()
    appliance = appliance.lower().strip()

    if specialization == "general appliance repair":
        return True

    supported = specialization.split(" and ")

    return appliance in supported


def check_availability(
    cursor,
    technician_id,
    visit_date,
    time_slot,
    exclude_visit_id=None
):

    if time_slot not in AVAILABLE_SLOTS:
        return False

    cursor.execute("""
        SELECT is_available
        FROM technicians
        WHERE id = %s
    """, (technician_id,))

    technician = cursor.fetchone()

    if not technician or not technician["is_available"]:
        return False

    cursor.execute("""
        SELECT id
        FROM visits
        WHERE technician_id = %s
          AND visit_date = %s
          AND time_slot = %s
          AND status != 'CANCELLED'
          AND id IS DISTINCT FROM %s
        LIMIT 1
    """, (
        technician_id,
        visit_date,
        time_slot,
        exclude_visit_id
    ))

    if cursor.fetchone():
        return False

    cursor.execute("""
        SELECT id
        FROM final_schedule
        WHERE technician_id = %s
          AND scheduled_date = %s
          AND time_slot = %s
          AND (
              visit_id IS NULL
              OR visit_id IS DISTINCT FROM %s
          )
        LIMIT 1
    """, (
        technician_id,
        visit_date,
        time_slot,
        exclude_visit_id
    ))

    if cursor.fetchone():
        return False

    return True


def get_alternative_slots(
    cursor,
    technician_id,
    visit_date,
    exclude_visit_id=None
):

    available = []

    for slot in AVAILABLE_SLOTS:

        if check_availability(
            cursor,
            technician_id,
            visit_date,
            slot,
            exclude_visit_id
        ):

            available.append(
                slot.strftime("%H:%M")
            )

    return available


APPLIANCE_ALIASES = {
    "ac": "AC",
    "air conditioner": "AC",
    "एसी": "AC",
    "refrigerator": "Refrigerator",
    "fridge": "Refrigerator",
    "फ्रिज": "Refrigerator",
    "washing machine": "Washing Machine",
    "वॉशिंग मशीन": "Washing Machine",
    "microwave": "Microwave",
    "माइक्रोवेव": "Microwave",
    "geyser": "Geyser",
    "गीजर": "Geyser",
    "water purifier": "Water Purifier",
    "mixer grinder": "Mixer Grinder"
}


def normalize_appliance(appliance):

    value = appliance.strip()

    return APPLIANCE_ALIASES.get(
        value.lower(),
        value
    )


def lock_scheduling_tables(cursor):

    cursor.execute("""
        LOCK TABLE visits, technicians,
                   waiting_list, final_schedule
        IN SHARE ROW EXCLUSIVE MODE
    """)


def schedule_visit(cursor, visit_id, details):

    lock_scheduling_tables(cursor)

    cursor.execute("""
        SELECT
            v.*,
            t.specialization,
            t.is_available
        FROM visits v
        LEFT JOIN technicians t
            ON v.technician_id = t.id
        WHERE v.id = %s
        FOR UPDATE OF v
    """, (visit_id,))

    visit = cursor.fetchone()

    if not visit:
        raise ValueError("Visit not found")

    if visit["status"] == "CANCELLED":

        return {
            "action": "HUMAN_REVIEW",
            "reason": "Cancelled appointment cannot be automatically restored.",
            "human_handoff": True
        }

    if not visit["technician_id"]:

        return {
            "action": "HUMAN_REVIEW",
            "reason": "No technician assigned to this appointment.",
            "human_handoff": True
        }

    try:

        requested_slot = time.fromisoformat(
            details["preferred_slot"]
        )

    except (ValueError, KeyError, TypeError):

        return {
            "action": "CLARIFICATION_REQUIRED",
            "reason": "A valid appointment time is required.",
            "human_handoff": False
        }

    appliance = normalize_appliance(
        details.get("appliance") or visit["appliance"]
    )

    if not is_compatible(
        visit["specialization"],
        appliance
    ):

        return {
            "action": "HUMAN_REVIEW",
            "reason": "Assigned technician does not support this appliance.",
            "human_handoff": True
        }

    available = check_availability(
        cursor,
        visit["technician_id"],
        visit["visit_date"],
        requested_slot,
        exclude_visit_id=visit_id
    )

    if not available:

        alternatives = get_alternative_slots(
            cursor,
            visit["technician_id"],
            visit["visit_date"],
            exclude_visit_id=visit_id
        )

        return {
            "action": "SLOT_UNAVAILABLE",
            "reason": "Requested slot is unavailable; original booking preserved.",
            "alternative_slots": alternatives,
            "human_handoff": not bool(alternatives)
        }

    old_slot = visit["time_slot"]

    rescheduled = old_slot != requested_slot

    action = (
        "RESCHEDULED"
        if rescheduled
        else "SCHEDULED"
    )

    reason = (
        "Customer requested a new available slot."
        if rescheduled
        else "Customer confirmed the existing appointment."
    )

    cursor.execute("""
        UPDATE visits
        SET appliance = %s,
            problem_description = %s,
            landmark = %s,
            time_slot = %s,
            status = 'CONFIRMED'
        WHERE id = %s
    """, (
        appliance,
        details.get("problem"),
        details.get("landmark"),
        requested_slot,
        visit_id
    ))

    cursor.execute("""
        INSERT INTO final_schedule (
            technician_id,
            customer_id,
            visit_id,
            scheduled_date,
            time_slot,
            decision_reason
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (visit_id)
        DO UPDATE SET
            technician_id = EXCLUDED.technician_id,
            customer_id = EXCLUDED.customer_id,
            scheduled_date = EXCLUDED.scheduled_date,
            time_slot = EXCLUDED.time_slot,
            decision_reason = EXCLUDED.decision_reason
        RETURNING id
    """, (
        visit["technician_id"],
        visit["customer_id"],
        visit_id,
        visit["visit_date"],
        requested_slot,
        reason
    ))

    schedule_id = cursor.fetchone()["id"]

    return {
        "action": action,
        "reason": reason,
        "human_handoff": False,
        "schedule_id": schedule_id,
        "visit_id": visit_id,
        "technician_id": visit["technician_id"],
        "scheduled_date": str(visit["visit_date"]),
        "previous_slot": old_slot.strftime("%H:%M"),
        "scheduled_slot": requested_slot.strftime("%H:%M"),
        "slot_released": rescheduled
    }


def allocate_waiting_list(
    cursor,
    technician_id,
    visit_date,
    time_slot
):

    lock_scheduling_tables(cursor)

    if not check_availability(
        cursor,
        technician_id,
        visit_date,
        time_slot
    ):
        return None

    cursor.execute("""
        SELECT specialization
        FROM technicians
        WHERE id = %s
          AND is_available = TRUE
    """, (technician_id,))

    technician = cursor.fetchone()

    if not technician:
        return None

    cursor.execute("""
        SELECT
            w.id,
            w.customer_id,
            w.appliance,
            w.priority,
            c.name
        FROM waiting_list w
        JOIN customers c
            ON w.customer_id = c.id
        WHERE w.status = 'WAITING'
          AND w.preferred_date = %s
          AND (
              w.preferred_slot = %s
              OR w.preferred_slot IS NULL
          )
          AND c.do_not_call = FALSE
        ORDER BY
            w.priority DESC,
            w.created_at ASC,
            w.id ASC
        FOR UPDATE OF w
    """, (
        visit_date,
        time_slot
    ))

    candidates = cursor.fetchall()

    for candidate in candidates:

        appliance = normalize_appliance(
            candidate["appliance"]
        )

        if not is_compatible(
            technician["specialization"],
            appliance
        ):
            continue

        reason = (
            "Allocated released slot to an eligible "
            "waiting-list customer based on priority, "
            "preferred time and technician specialization."
        )

        cursor.execute("""
            INSERT INTO final_schedule (
                technician_id,
                customer_id,
                waiting_list_id,
                scheduled_date,
                time_slot,
                decision_reason
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (
            technician_id,
            candidate["customer_id"],
            candidate["id"],
            visit_date,
            time_slot,
            reason
        ))

        schedule_id = cursor.fetchone()["id"]

        cursor.execute("""
            UPDATE waiting_list
            SET status = 'SCHEDULED'
            WHERE id = %s
        """, (candidate["id"],))

        return {
            "action": "WAITING_LIST_ALLOCATED",
            "schedule_id": schedule_id,
            "waiting_list_id": candidate["id"],
            "customer_id": candidate["customer_id"],
            "customer_name": candidate["name"],
            "technician_id": technician_id,
            "appliance": appliance,
            "scheduled_date": str(visit_date),
            "scheduled_slot": time_slot.strftime("%H:%M"),
            "priority": candidate["priority"],
            "reason": reason,
            "human_handoff": False
        }

    return None


def cancel_visit(cursor, visit_id):

    lock_scheduling_tables(cursor)

    cursor.execute("""
        SELECT *
        FROM visits
        WHERE id = %s
        FOR UPDATE
    """, (visit_id,))

    visit = cursor.fetchone()

    if not visit:
        raise ValueError("Visit not found")

    cursor.execute("""
        UPDATE visits
        SET status = 'CANCELLED'
        WHERE id = %s
    """, (visit_id,))

    cursor.execute("""
        DELETE FROM final_schedule
        WHERE visit_id = %s
    """, (visit_id,))

    allocation = None

    if visit["technician_id"]:

        allocation = allocate_waiting_list(
            cursor,
            visit["technician_id"],
            visit["visit_date"],
            visit["time_slot"]
        )

    return {
        "action": "CANCELLED",
        "visit_id": visit_id,
        "customer_id": visit["customer_id"],
        "technician_id": visit["technician_id"],
        "released_slot": visit["time_slot"].strftime("%H:%M"),
        "reason": "Customer cancelled the appointment.",
        "human_handoff": False,
        "waiting_list_allocation": allocation
    }
