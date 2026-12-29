import json

import streamlit as st

from workflow.graph import graph

from agents.calling_agent import get_call_prompt

from database.queries import (
    get_dashboard_stats,
    get_all_visits,
    get_waiting_list,
    get_call_responses,
    get_recent_logs
)

from database.daily_schedule import (
    generate_daily_schedule,
    get_daily_schedule
)

from database.mongodb import get_human_handoffs


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Shramii Voice AI Agent",
    page_icon="🎙️",
    layout="wide"
)


# ==========================================
# CUSTOM STYLING
# ==========================================

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

[data-testid="stMetric"] {
    border: 1px solid #64748b40;
    border-radius: 12px;
    padding: 18px;
}

.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def display_table(records):

    if not records:
        st.info("No records available.")
        return

    st.dataframe(
        records,
        use_container_width=True,
        hide_index=True
    )


def display_json(data):

    st.json(
        json.loads(
            json.dumps(
                data,
                ensure_ascii=False,
                default=str
            )
        )
    )


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("🎙️ Shramii AI")

    st.caption("Appliance Repair Assistant")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "Call Simulator",
            "Technician Schedule",
            "Waiting List",
            "Human Review",
            "Database Logs"
        ]
    )

    st.divider()

    st.subheader("Technology Stack")

    st.markdown("""
    - Gemini AI
    - LangChain
    - LangGraph
    - LangSmith
    - PostgreSQL
    - MongoDB
    - Streamlit
    """)

    st.divider()

    st.caption("Developed by Tathagata Mahapatra")

    st.caption("AI/ML Internship Assignment")

    st.info("Demo mode: synthetic customer data only.")


# ==========================================
# HEADER
# ==========================================

st.title("Shramii Voice AI Agent")

st.caption(
    "Intelligent appointment confirmation, "
    "customer assistance and technician scheduling"
)

st.divider()


# ==========================================
# DASHBOARD METRICS
# ==========================================

stats = get_dashboard_stats()

columns = st.columns(6)

columns[0].metric(
    "Customers",
    stats["customers"]
)

columns[1].metric(
    "Technicians",
    stats["technicians"]
)

columns[2].metric(
    "Visits",
    stats["visits"]
)

columns[3].metric(
    "Waiting List Records",
    stats["waiting_list"]
)

columns[4].metric(
    "Schedule Entries",
    stats["final_schedule"]
)

columns[5].metric(
    "Human Handoff Logs",
    stats["human_handoffs"]
)

st.divider()


# ==========================================
# OVERVIEW PAGE
# ==========================================

if page == "Overview":

    st.header("Operations Overview")

    visits = get_all_visits()

    confirmed = sum(
        visit["status"] == "CONFIRMED"
        for visit in visits
    )

    pending = sum(
        visit["status"] == "BOOKED"
        for visit in visits
    )

    cancelled = sum(
        visit["status"] == "CANCELLED"
        for visit in visits
    )

    review = sum(
        visit["status"] == "HUMAN_REVIEW"
        for visit in visits
    )

    a, b, c, d = st.columns(4)

    a.metric("Confirmed", confirmed)
    b.metric("Pending Confirmation", pending)
    c.metric("Cancelled", cancelled)
    d.metric("Human Review", review)

    st.subheader("Customer Appointments")

    display_table(visits)

    st.subheader("AI Workflow Architecture")

    st.graphviz_chart("""
        digraph {
            rankdir=TB;

            Start -> CallingAgent;

            CallingAgent -> DetailAgent
                [label="Confirm / Reschedule"];

            CallingAgent -> DecisionAgent
                [label="Other responses"];

            DetailAgent -> RAGAgent
                [label="Customer question"];

            DetailAgent -> DecisionAgent
                [label="Direct decision"];

            RAGAgent -> DecisionAgent;

            DecisionAgent -> HumanReview
                [label="Escalation"];

            DecisionAgent -> FinalResponse;

            HumanReview -> FinalResponse;

            FinalResponse -> End;
        }
    """)


# ==========================================
# CALL SIMULATOR
# ==========================================

elif page == "Call Simulator":

    st.header("AI Call Simulator")

    st.caption(
        "Simulate an outbound appointment call "
        "without contacting real customers."
    )

    visits = get_all_visits()

    available_visits = [
        visit for visit in visits
        if visit["status"] != "CANCELLED"
        and not visit["do_not_call"]
    ]

    if not available_visits:

        st.warning("No eligible customers available.")

    else:

        selected_visit = st.selectbox(
            "Select customer appointment",
            available_visits,
            format_func=lambda visit: (
                f'{visit["customer"]} | '
                f'{visit["appliance"]} | '
                f'{visit["time_slot"].strftime("%H:%M")} | '
                f'{visit["status"]}'
            )
        )

        left, right = st.columns(2)

        with left:

            st.subheader("Customer Information")

            st.write(
                "**Customer:**",
                selected_visit["customer"]
            )

            st.write(
                "**Appliance:**",
                selected_visit["appliance"]
            )

            st.write(
                "**Problem:**",
                selected_visit["problem_description"]
            )

            st.write(
                "**Technician:**",
                selected_visit["technician"]
            )

            st.write(
                "**Address:**",
                selected_visit["address"]
            )

            st.write(
                "**Appointment:**",
                selected_visit["visit_date"],
                selected_visit["time_slot"]
            )

        with right:

            st.subheader("Calling Agent")

            prompt = get_call_prompt(
                selected_visit["customer"],
                selected_visit["language"]
            )

            st.info(prompt)

        st.divider()

        response_options = {
            "1 - Confirm appointment": "1",
            "2 - Cancel appointment": "2",
            "3 - Reschedule appointment": "3",
            "7 - Invalid keypad input": "7",
            "No answer": None,
            "Do not call me again": "Do not call me again"
        }

        selected_response = st.radio(
            "Customer keypad response",
            list(response_options.keys())
        )

        customer_input = response_options[
            selected_response
        ]

        customer_text = ""

        followup_text = ""

        if customer_input in ("1", "3"):

            st.subheader("Detail Agent")

            st.info(
                "Please describe the appliance problem, "
                "nearest address landmark and preferred time."
            )

            customer_text = st.text_area(
                "Customer response in Hindi or English",
                height=150,
                placeholder=(
                    "My AC is not cooling. "
                    "I live near the SBI ATM. "
                    "Please come at 9 AM."
                ),
                key=f'details_{selected_visit["visit_id"]}'
            )

            followup_text = st.text_area(
                "Additional clarification (optional)",
                height=80
            )

        if st.button(
            "Execute AI Workflow",
            type="primary",
            use_container_width=True
        ):

            initial_state = {
                "visit_id": selected_visit["visit_id"],
                "customer_input": customer_input,
                "customer_text": customer_text,
                "followup_text": followup_text,
                "workflow_status": "STARTED",
                "human_handoff": False,
                "errors": []
            }

            st.session_state.pop(
                "last_workflow_result",
                None
            )

            with st.spinner(
                "Executing LangGraph AI workflow..."
            ):

                try:

                    result = graph.invoke(
                        initial_state,
                        config={
                            "run_name": "shramii_streamlit_demo",
                            "tags": [
                                "shramii",
                                "streamlit",
                                "demo"
                            ]
                        }
                    )

                    st.session_state[
                        "last_workflow_result"
                    ] = result

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Workflow failed: "
                        f"{type(error).__name__}"
                    )

        result = st.session_state.get(
            "last_workflow_result"
        )

        if result:

            st.divider()

            st.header("Latest Workflow Result")

            st.caption(
                f'Visit ID: {result.get("visit_id")} | '
                f'Customer: {result.get("customer_name", "")}'
            )

            decision = result.get("decision", {})

            a, b, c = st.columns(3)

            a.metric(
                "Call Outcome",
                result.get("call_outcome", "N/A")
            )

            b.metric(
                "Decision",
                decision.get("action", "N/A")
            )

            c.metric(
                "Human Handoff",
                "Yes" if result.get("human_handoff")
                else "No"
            )

            response = result.get(
                "final_response",
                ""
            )

            if result.get("human_handoff"):

                st.warning(response)

            elif result.get("errors"):

                st.error(response)

            else:

                st.info(response)

            st.write(
                "**Decision reason:**",
                decision.get("reason")
            )

            with st.expander(
                "Calling Agent Output",
                expanded=True
            ):

                display_json(
                    result.get("call_result", {})
                )

            with st.expander(
                "Structured Customer Details",
                expanded=True
            ):

                display_json(
                    result.get("details", {})
                )

            if result.get("rag_result"):

                with st.expander(
                    "RAG Knowledge Base Response",
                    expanded=True
                ):

                    display_json(
                        result["rag_result"]
                    )

            with st.expander(
                "Decision Agent Output",
                expanded=True
            ):

                display_json(decision)

            with st.expander(
                "Complete LangGraph State"
            ):

                display_json(result)


# ==========================================
# TECHNICIAN SCHEDULE
# ==========================================

elif page == "Technician Schedule":

    st.header("Tomorrow's Technician Schedule")

    if st.button(
        "Generate Daily Schedule",
        type="primary"
    ):

        result = generate_daily_schedule()

        st.success(
            "Schedule generated. New entries: "
            + str(result["new_schedule_entries"])
        )

    schedule = get_daily_schedule()

    if not schedule:

        st.info(
            "Generate the schedule to view appointments."
        )

    else:

        technicians = sorted({
            booking["technician"]
            for booking in schedule
        })

        for technician in technicians:

            st.subheader(technician)

            records = [
                booking for booking in schedule
                if booking["technician"] == technician
            ]

            display_table(records)

        st.metric(
            "Total Reserved / Scheduled Visits",
            len(schedule)
        )

        st.caption(
            "Pending and human-review appointments "
            "remain reserved, not fully confirmed."
        )


# ==========================================
# WAITING LIST
# ==========================================

elif page == "Waiting List":

    st.header("Waiting List Management")

    waiting = get_waiting_list()

    a, b = st.columns(2)

    a.metric(
        "Waiting Customers",
        sum(
            item["status"] == "WAITING"
            for item in waiting
        )
    )

    b.metric(
        "Allocated Customers",
        sum(
            item["status"] == "SCHEDULED"
            for item in waiting
        )
    )

    display_table(waiting)

    st.info(
        "Released slots are allocated based on "
        "customer priority, preferred time and "
        "technician specialization."
    )


# ==========================================
# HUMAN REVIEW
# ==========================================

elif page == "Human Review":

    st.header("Human Handoff Queue")

    records = get_human_handoffs()

    st.metric(
        "Recorded Escalations",
        len(records)
    )

    if not records:

        st.success("No human handoffs recorded.")

    for record in records:

        with st.expander(
            f'Visit {record.get("visit_id", "N/A")} | '
            f'{record.get("action", "HUMAN_REVIEW")}'
        ):

            st.warning(
                record.get("reason", "Review required")
            )

            display_json(record)


# ==========================================
# DATABASE LOGS
# ==========================================

elif page == "Database Logs":

    st.header("Database Logs and Observability")

    sql_tab, transcript_tab, details_tab, decision_tab = (
        st.tabs([
            "PostgreSQL Responses",
            "MongoDB Transcripts",
            "Extracted Details",
            "Decision Logs"
        ])
    )

    with sql_tab:

        display_table(get_call_responses())

    with transcript_tab:

        display_json(
            get_recent_logs("call_transcripts")
        )

    with details_tab:

        display_json(
            get_recent_logs("extracted_details")
        )

    with decision_tab:

        display_json(
            get_recent_logs("decision_logs")
        )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Shramii Voice AI Agent | "
    "AI/ML Internship Assignment | "
    "Tathagata Mahapatra"
)
