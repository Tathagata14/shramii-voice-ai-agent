# Shramii Voice AI Agent - Integration Design

## 1. System Architecture

The system automates appliance repair appointment confirmation,
customer detail extraction, technician scheduling, waiting-list
allocation and human escalation.

```mermaid
flowchart TD
    A[Customer / Streamlit Simulator] --> B[LangGraph Workflow]
    B --> C[Calling Agent]
    C --> D[Detail Agent]
    C --> G[Decision Agent]
    D --> E[Gemini and LangChain]
    D --> F[RAG Knowledge Base]
    D --> G
    F --> G
    G --> H[PostgreSQL]
    G --> I[MongoDB]
    G --> J[Human Review]
    B --> K[LangSmith Tracing]
```

## 2. Proposed REST APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/visits | Retrieve appointments |
| POST | /api/calls/start | Initiate customer call |
| POST | /api/calls/response | Process keypad response |
| POST | /api/details/extract | Extract customer details |
| POST | /api/schedule/generate | Generate daily schedule |
| GET | /api/schedule | Retrieve technician schedule |
| GET | /api/waiting-list | Retrieve waiting customers |
| GET | /api/human-review | Retrieve escalation records |

The current prototype invokes Python functions through Streamlit.
REST endpoints are proposed production integration interfaces.

## 3. Proposed Webhooks

- POST /webhooks/call-status: Call completion or failure.
- POST /webhooks/keypad: Customer keypad response.
- POST /webhooks/transcript: Speech-to-text response.

Production webhooks should use signature verification,
unique event IDs, duplicate detection and bounded retries.
Customer consent and opt-out preferences must be respected.

## 4. Database Design

PostgreSQL stores transactional and relational records:

- customers
- technicians
- visits
- waiting_list
- call_responses
- final_schedule

Foreign keys maintain relationships. Transactions and unique
technician, date and time constraints prevent double booking.

MongoDB stores flexible conversational and audit records:

- call_transcripts
- extracted_details
- decision_logs

Visit IDs and customer IDs connect both databases.

## 5. Failure Handling

| Failure | Handling |
|---|---|
| Invalid keypad input | Request valid input |
| No answer | Record outcome and preserve booking |
| Conflicting response | Request clarification or escalate |
| Ambiguous time | Request exact time or escalate |
| Occupied slot | Preserve booking and suggest alternatives |
| Burning smell or smoke | Safety warning and human escalation |
| Unknown repair price | Avoid guessing and escalate |
| LLM or RAG failure | Preserve booking and escalate |
| Duplicate booking | Reject using database constraints |
| Customer opt-out | Prevent further automated calls |

Production improvements include transactional outbox processing,
idempotency keys, cross-database reconciliation and alerts.

## 6. Security and Observability

- Environment variables protect API credentials.
- LangSmith records successful and failed workflow traces.
- Only synthetic customer records are used.
- Customer opt-out preferences are persisted.

## 7. Implementation Scope

Implemented:
Text simulation, LangGraph routing, Gemini structured extraction,
RAG, scheduling, waiting-list allocation, database persistence,
recorded human handoffs and Streamlit dashboard.

Proposed:
Live telephony, REST API gateway, external webhooks,
real support notifications and distributed failure recovery.

Developed by Tathagata Mahapatra.
