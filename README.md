# Shramii Voice AI Agent

An intelligent, multi-agent AI system for appliance repair
appointment confirmation, customer assistance, technician
scheduling and automated waiting-list management.

Developed by Tathagata Mahapatra as part of the Shramii
AI/ML Internship Assignment.

## Project Overview

The system simulates a home appliance repair service with:

- 10 scheduled customer visits
- 3 technicians
- 4 waiting-list customers
- English and Hindi customer conversations
- Automated appointment decisions
- Human escalation for uncertain or urgent cases

All customer records are synthetic. No real calls are made.

## Key Features

- Appointment confirmation, cancellation and rescheduling
- English and Hindi natural-language understanding
- Structured customer detail extraction using Gemini
- Multi-agent orchestration using LangGraph
- Retrieval-Augmented Generation for customer questions
- Technician availability and specialization checks
- Automatic waiting-list allocation
- Database-level double-booking prevention
- Urgent issue detection and human handoff
- Customer do-not-call preference management
- PostgreSQL and MongoDB persistence
- LangSmith workflow tracing
- Interactive Streamlit dashboard

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| Gemini AI | Natural-language understanding |
| LangChain | Prompt management and structured extraction |
| LangGraph | Stateful multi-agent orchestration |
| LangSmith | Workflow tracing and observability |
| Pydantic | Structured data validation |
| Scikit-learn | TF-IDF knowledge retrieval |
| PostgreSQL | Transactional appointment management |
| MongoDB | Conversation and decision records |
| Streamlit | Interactive user interface |

## System Architecture

```mermaid
flowchart TD
    A[Customer Input] --> B[Calling Agent]
    B -->|Confirmed or Reschedule| C[Detail Agent]
    B -->|Other Outcomes| E[Decision Agent]
    C -->|Customer Question| D[RAG Agent]
    C --> E
    D --> E
    E -->|Human Review Required| F[Human Handoff]
    E --> G[Final Response]
    F --> G
```

LangGraph maintains workflow state and conditionally routes
requests between agents.

See [Workflow Diagram](docs/flow_diagram.md) and
[Integration Design](docs/integration_design.md).

## Agent Responsibilities

### Calling Agent

Processes simulated keypad responses:

- Press 1: Confirm appointment
- Press 2: Cancel appointment
- Press 3: Reschedule appointment
- Invalid input: Request a valid option
- No answer: Record outcome and preserve appointment
- Opt-out: Prevent future automated calls

### Detail Agent

Uses Gemini and LangChain to extract:

- Appliance name
- Problem description
- Address landmark
- Preferred appointment time
- Customer language
- Urgency indicators
- Missing information
- Conflicting responses
- Customer questions
- Do-not-call requests

Pydantic and deterministic validation rules validate
the structured output.

### RAG Agent

Retrieves relevant information from a local FAQ and
fictional service price list using TF-IDF and cosine similarity.

Gemini generates answers grounded in retrieved information.
Unknown repair prices are escalated instead of invented.

### Decision Agent

Evaluates customer responses and determines whether to:

- Confirm or reschedule appointments
- Cancel appointments
- Allocate released slots to waiting customers
- Suggest alternative appointment times
- Preserve unresolved bookings
- Escalate cases for human review

Each decision includes a reason.

## Database Architecture

### PostgreSQL

PostgreSQL stores relational and transactional data.

| Table | Purpose |
|---|---|
| customers | Customer details and opt-out preferences |
| technicians | Technician availability and specialization |
| visits | Original appointments |
| waiting_list | Customers waiting for appointments |
| call_responses | Keypad responses and outcomes |
| final_schedule | Technician schedule and decision reasons |

Foreign keys maintain data integrity. Transactions and
unique constraints prevent duplicate technician bookings.

### MongoDB

MongoDB stores flexible conversational and audit data.

| Collection | Purpose |
|---|---|
| call_transcripts | Keypad and natural-language conversations |
| extracted_details | Structured customer information |
| decision_logs | Scheduling decisions and human handoffs |

MongoDB is suitable for evolving conversational documents,
while PostgreSQL provides transactional scheduling integrity.

## Installation and Setup

### Prerequisites

- Python 3.12
- PostgreSQL
- MongoDB
- Git
- Google Gemini API key
- LangSmith API key for tracing

### 1. Set up the Python environment

From the project root:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-lock.txt
```

On Ubuntu, install python3-venv if virtual environment
creation fails.

### 2. Configure PostgreSQL

Start PostgreSQL:

```bash
sudo systemctl start postgresql
sudo -u postgres psql
```

Create a dedicated database and user:

```sql
CREATE USER shramii_user;
\password shramii_user
CREATE DATABASE shramii_voice_agent OWNER shramii_user;
\q
```

### 3. Configure MongoDB

With MongoDB Community Server installed:

```bash
sudo systemctl start mongod
```

The default configuration uses a local MongoDB instance.

### 4. Configure environment variables

```bash
cp .env.example .env
chmod 600 .env
```

Edit the .env file and provide:

- Google Gemini API key
- Available Gemini model name
- LangSmith API key and agent configuration
- PostgreSQL connection URL
- MongoDB connection URI

URL-encode special characters in the PostgreSQL password.

Never commit the actual .env file.

### 5. Initialize databases

```bash
python -m database.postgres
python -m database.mongodb
python -m database.seed
```

Expected seed data:

- 14 customers
- 3 technicians
- 10 booked visits
- 4 waiting-list customers

Appointments are seeded for tomorrow using the Asia/Kolkata
timezone.

### 6. Launch the application

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501 in your browser.

## Dashboard Features

The dashboard provides six sections:

1. Overview
2. Call Simulator
3. Technician Schedule
4. Waiting List
5. Human Review
6. Database Logs

The Call Simulator allows users to select a mock appointment,
provide keypad input and enter natural-language responses.

## Example Simulation

Customer keypad input:

    1

Customer response:

    My AC is not cooling.
    My house is near the SBI ATM.
    Please come at 9 AM.

For the seeded Rahul Sharma appointment, the expected
decision is SCHEDULED at 09:00, provided the slot remains
available.

## Generate Daily Schedule

```bash
python -m database.daily_schedule
```

Pending and human-review appointments remain reserved
rather than being treated as fully confirmed.

## Database Query Examples

### PostgreSQL: Tomorrow's technician schedule

```sql
SELECT
    t.name AS technician,
    c.name AS customer,
    fs.scheduled_date,
    fs.time_slot,
    fs.decision_reason
FROM final_schedule fs
JOIN technicians t ON t.id = fs.technician_id
JOIN customers c ON c.id = fs.customer_id
WHERE fs.scheduled_date =
    (CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Kolkata')::date + 1
ORDER BY t.name, fs.time_slot;
```

### MongoDB: Cases sent for human review

```javascript
use shramii_voice_agent

db.decision_logs.find(
    { human_handoff: true }
).sort({ created_at: -1 })
```

## Testing

The following eight mandatory assignment scenarios passed
during development.

| Scenario | Expected behavior | Result |
|---|---|---|
| Invalid keypad input | Request valid input | PASS |
| No answer | Preserve original booking | PASS |
| Conflicting confirmation | Clarification or human review | PASS |
| Ambiguous appointment time | Clarification or human review | PASS |
| Fully occupied slot | Preserve booking and check alternatives | PASS |
| Burning smell | Urgent human escalation | PASS |
| Unknown repair cost | Grounded refusal and escalation | PASS |
| Do not call again | Persist opt-out preference | PASS |

Detailed results:
[Assignment Test Results](docs/assignment_test_results.json).

### Run individual tests

Use a freshly seeded dedicated mock database before running
tests that depend on original appointment states.

```bash
python -m tests.test_calling_agent
python -m tests.test_detail_agent
python -m tests.test_decision_agent
python -m tests.test_scheduler
python -m tests.test_waiting_list
python -m tests.test_rag_agent
python -m tests.test_graph_routing
```

### Run mandatory assignment tests

```bash
python -m tests.test_assignment_cases
```

Some tests make live Gemini API requests and require valid
credentials, network access and available API quota.

Tests may modify mock database records.

## Reset Demo Data

WARNING: This command deletes existing records in the
configured dedicated mock databases and recreates seed data.
Never use it against a production database.

```bash
python -m database.reset --confirm
```

## LangSmith Observability

LangSmith captures workflow execution, model calls,
conditional routing, errors and execution timing.

Development verification includes:

- Successful appointment confirmation workflow
- Controlled failed workflow using an invalid visit ID
- Mandatory assignment test traces
- Structured extraction traces
- RAG retrieval and answer-generation traces

## Training Examples

The dataset is available at:

[data/training_examples.jsonl](data/training_examples.jsonl)

It contains 10 validated examples:

- 5 English examples
- 5 Hindi examples

These examples demonstrate structured extraction.
No model fine-tuning was performed.

## Project Structure

```text
shramii-voice-ai-agent/
├── agents/
│   ├── calling_agent.py
│   ├── detail_agent.py
│   ├── detail_validation.py
│   ├── decision_agent.py
│   ├── rag_agent.py
│   └── scheduler.py
├── database/
│   ├── postgres.py
│   ├── mongodb.py
│   ├── schema.sql
│   ├── seed.py
│   ├── reset.py
│   ├── queries.py
│   └── daily_schedule.py
├── workflow/
│   ├── state.py
│   ├── nodes.py
│   └── graph.py
├── rag/
│   ├── faq.txt
│   ├── price_list.txt
│   └── retriever.py
├── data/
│   └── training_examples.jsonl
├── tests/
├── docs/
│   ├── flow_diagram.md
│   ├── integration_design.md
│   └── assignment_test_results.json
├── app.py
├── requirements.txt
├── requirements-lock.txt
├── .env.example
├── .gitignore
└── README.md
```

## Current Limitations

- Calls are simulated using text input.
- Real telephony and speech-to-text are not implemented.
- Human handoffs are recorded locally rather than sent to
  a live support team.
- REST APIs and webhooks are proposed integration designs.
- Scheduling uses fixed appointment slots.
- Waiting-list allocation assumes customers accept their
  recorded preferred slots.
- PostgreSQL and MongoDB writes are not distributed
  atomic transactions.
- Production deployment would require authentication,
  monitoring, reconciliation and stronger recovery mechanisms.

## Future Improvements

- Real telephony integration
- Speech-to-text and text-to-speech
- REST API and webhook implementation
- Real-time support notifications
- Transactional outbox and retry mechanisms
- Advanced technician route optimization
- Production authentication and authorization

## Author

Tathagata Mahapatra

AI/ML Internship Assignment - Shramii
