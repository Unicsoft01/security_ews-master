import streamlit as st

from services.risk_assessment_service import (
    get_latest_risk_assessments,
    save_latest_risk_assessments,
)

from services.audit_service import (
    log_activity
)

from utils.ui_theme import (
    confidence_column,
    facts,
    figures,
    page_header,
    risk_bar_chart,
    section,
    table,
)


def show_risk_assessment():
    """
    Display current next-week risk assessments.
    """

    page_header(
        "Next-Week Security Risk Assessment",
        "AI-assisted state-level security risk classification "
        "based on the latest available historical ACLED data.",
    )

    # -----------------------------------------
    # GENERATE / REFRESH
    # -----------------------------------------

    if st.button(
        "Run Latest Risk Assessment",
        type="primary",
    ):

        with st.spinner(
            "Running selected machine-learning model..."
        ):

            result = save_latest_risk_assessments()

            log_activity(
                st.session_state["user_id"],
                "Generated latest security "
                "risk assessment."
            )

        if result["inserted"] > 0:

            st.success(
                f"{result['inserted']} "
                "state risk assessments generated."
            )

        else:

            st.info(
                "The latest risk assessments "
                "already exist."
            )

    # -----------------------------------------
    # LOAD CURRENT RESULTS
    # -----------------------------------------

    df = get_latest_risk_assessments()

    if df.empty:

        st.warning(
            "No risk assessment results "
            "are currently available."
        )

        return

    # -----------------------------------------
    # SUMMARY
    # -----------------------------------------

    facts([("Forecast Week", df["forecast_week"].iloc[0])])

    figures(
        [("States Assessed", len(df))]
        + [
            (
                f"{level} Risk",
                int(df["risk_level"].eq(level).sum()),
                level,
            )
            for level in ["Low", "Medium", "High"]
        ]
    )

    # -----------------------------------------
    # RISK DISTRIBUTION
    # -----------------------------------------

    risk_counts = (
        df["risk_level"]
        .value_counts()
        .reindex(["Low", "Medium", "High"], fill_value=0)
        .reset_index()
    )

    risk_counts.columns = ["Risk Level", "States"]

    st.plotly_chart(
        risk_bar_chart(
            risk_counts,
            "Predicted Security Risk Distribution",
        ),
        use_container_width=True
    )

    # -----------------------------------------
    # STATE TABLE
    # -----------------------------------------

    section(
        "State-Level Risk Assessment",
        "Highest risk first, then by model confidence.",
    )

    display_df = df[
        [
            "state",
            "assessment_week",
            "forecast_week",
            "risk_level",
            "confidence",
        ]
    ].copy()

    display_df["confidence"] = (
        display_df["confidence"] * 100
    ).round(2)

    display_df = display_df.rename(
        columns={
            "state": "State/FCT",
            "assessment_week": "Assessment Week",
            "forecast_week": "Forecast Week",
            "risk_level": "Predicted Risk",
            "confidence": "Confidence (%)",
        }
    )

    # High first
    display_df["_risk_rank"] = display_df["Predicted Risk"].map(
        {"High": 1, "Medium": 2, "Low": 3}
    )

    display_df = (
        display_df.sort_values(
            ["_risk_rank", "Confidence (%)"],
            ascending=[True, False]
        )
        .drop(columns=["_risk_rank"])
    )

    # -----------------------------------------
    # FILTERS
    # -----------------------------------------

    state_col, risk_col = st.columns(2)

    with state_col:

        selected_state = st.selectbox(
            "Filter by State/FCT",
            ["All"] + sorted(df["state"].unique().tolist())
        )

    with risk_col:

        selected_risk = st.selectbox(
            "Filter by Risk Level",
            ["All", "High", "Medium", "Low"]
        )

    if selected_state != "All":

        display_df = display_df[
            display_df["State/FCT"] == selected_state
        ]

    if selected_risk != "All":

        display_df = display_df[
            display_df["Predicted Risk"] == selected_risk
        ]

    # Audit entry kept exactly as in the original page: written when
    # both a state and a risk level have been chosen.
    if selected_state != "All" and selected_risk != "All":

        log_activity(
            st.session_state["user_id"],
            "Generated latest security "
            "risk assessment."
        )

    if display_df.empty:

        st.info(
            "No states match these filters. "
            "Set one of them back to All."
        )

    else:

        table(
            display_df,
            column_config={
                "Confidence (%)": confidence_column()
            },
        )
