
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) UNIQUE NOT NULL,
    address TEXT NOT NULL,
    language VARCHAR(10) DEFAULT 'en'
        CHECK (language IN ('en', 'hi')),
    do_not_call BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS technicians (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    is_available BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS visits (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL
        REFERENCES customers(id),
    technician_id INTEGER
        REFERENCES technicians(id),
    appliance VARCHAR(100) NOT NULL,
    problem_description TEXT,
    landmark TEXT,
    visit_date DATE NOT NULL,
    time_slot TIME NOT NULL,
    status VARCHAR(30) DEFAULT 'BOOKED'
        CHECK (status IN (
            'BOOKED',
            'CONFIRMED',
            'CANCELLED',
            'RESCHEDULE_REQUESTED',
            'NO_ANSWER',
            'HUMAN_REVIEW'
        )),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS waiting_list (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL
        REFERENCES customers(id),
    appliance VARCHAR(100) NOT NULL,
    problem_description TEXT,
    preferred_date DATE NOT NULL,
    preferred_slot TIME,
    priority INTEGER DEFAULT 1
        CHECK (priority BETWEEN 1 AND 5),
    status VARCHAR(20) DEFAULT 'WAITING'
        CHECK (status IN (
            'WAITING',
            'SCHEDULED',
            'HUMAN_REVIEW',
            'CANCELLED'
        )),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS call_responses (
    id SERIAL PRIMARY KEY,
    visit_id INTEGER NOT NULL
        REFERENCES visits(id),
    pressed_key VARCHAR(20),
    outcome VARCHAR(30) NOT NULL
        CHECK (outcome IN (
            'CONFIRMED',
            'CANCELLED',
            'RESCHEDULE_REQUESTED',
            'INVALID_INPUT',
            'NO_ANSWER',
            'DO_NOT_CALL',
            'HUMAN_REVIEW'
        )),
    response_text TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS final_schedule (
    id SERIAL PRIMARY KEY,
    technician_id INTEGER NOT NULL
        REFERENCES technicians(id),
    customer_id INTEGER NOT NULL
        REFERENCES customers(id),
    visit_id INTEGER UNIQUE
        REFERENCES visits(id),
    waiting_list_id INTEGER UNIQUE
        REFERENCES waiting_list(id),
    scheduled_date DATE NOT NULL,
    time_slot TIME NOT NULL,
    decision_reason TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT prevent_double_booking
        UNIQUE (technician_id, scheduled_date, time_slot),

    CONSTRAINT valid_booking_source
        CHECK (
            (visit_id IS NOT NULL AND waiting_list_id IS NULL)
            OR
            (visit_id IS NULL AND waiting_list_id IS NOT NULL)
        )
);

CREATE UNIQUE INDEX IF NOT EXISTS unique_active_visit_slot
ON visits (
    technician_id,
    visit_date,
    time_slot
)
WHERE status IN (
    'BOOKED',
    'CONFIRMED',
    'NO_ANSWER',
    'RESCHEDULE_REQUESTED',
    'HUMAN_REVIEW'
);

CREATE INDEX IF NOT EXISTS idx_visits_date
ON visits(visit_date);

CREATE INDEX IF NOT EXISTS idx_waiting_list_status
ON waiting_list(status, priority);

CREATE INDEX IF NOT EXISTS idx_call_responses_visit
ON call_responses(visit_id);
