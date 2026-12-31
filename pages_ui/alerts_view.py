import streamlit as st

from services.alert_service import (
    generate_latest_alerts,
    get_latest_alerts,
    update_alert_status,
)

from services.audit_service import (
    log_activity
)

from utils.ui_theme import (
    alert_heading,
    figures,
    flash,
    meta,
    page_header,
    section,
)


STATUSES = [
    "active",
    "reviewed",
    "resolved",
]


def _show_alert_card(row):
    """Display one alert with its status control."""

    alert_id = row["alert_id"]

    with st.container(border=True):

        alert_heading(
            row["state"],
            row["alert_level"],
            row["status"].title(),
        )

        st.write(row["message"])

        meta(
            [
                ("Confidence", f"{row['confidence'] * 100:.2f}%"),
                ("Forecast Week", row["forecast_week"]),
            ]
        )

        status_col, save_col = st.columns([1.5, 1])

        with status_col:

            new_status = st.selectbox(
                "Update Status",
                STATUSES,
                index=STATUSES.index(row["status"]),
                format_func=str.title,
                key=f"alert_status_{alert_id}",
                label_visibility="collapsed",
            )

        with save_col:

            save = st.button(
                "Save Status",
                key=f"save_alert_{alert_id}",
                use_container_width=True,
            )

        if save:

            success = update_alert_status(
                int(alert_id),
                new_status
            )

            if success:

                log_activity(
                    st.session_state["user_id"],
                    f"Updated alert "
                    f"{alert_id} "
                    f"to {new_status}."
                )

                flash("Alert status updated.")

                st.rerun()


def show_alerts():
    """
    Display generated early-warning alerts.
    """

    page_header(
        "Early Warning Alerts",
        "Warnings generated from the latest "
        "AI-assisted security risk assessments.",
    )

    # -----------------------------------------
    # GENERATE ALERTS
    # -----------------------------------------

    if st.button(
        "Generate Latest Alerts",
        type="primary",
    ):

        with st.spinner(
            "Generating warning messages..."
        ):

            result = generate_latest_alerts()

        log_activity(
            st.session_state["user_id"],
            "Generated latest early-warning alerts."
        )

        if result.get("created", 0) > 0:

            flash(
                f"{result['created']} "
                "new alerts generated."
            )

        else:

            flash(
                "No new alerts were generated. "
                "Existing alerts were retained.",
                kind="info",
            )

        st.rerun()

    # -----------------------------------------
    # LOAD ALERTS
    # -----------------------------------------

    df = get_latest_alerts()

    if df.empty:

        st.warning(
            "No alerts are currently available."
        )

        return

    # -----------------------------------------
    # SUMMARY CARDS
    # -----------------------------------------

    figures(
        [
            ("Total Alerts", len(df)),
            (
                "High Priority",
                int(df["alert_level"].eq("High").sum()),
                "High",
            ),
            (
                "Monitoring",
                int(df["alert_level"].eq("Medium").sum()),
                "Medium",
            ),
            (
                "Active",
                int(df["status"].eq("active").sum()),
            ),
        ]
    )

    # -----------------------------------------
    # FILTERS
    # -----------------------------------------

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:

        selected_level = st.selectbox(
            "Alert Level",
            ["All", "High", "Medium"]
        )

    with filter_col2:

        selected_status = st.selectbox(
            "Alert Status",
            ["All"] + STATUSES,
            format_func=str.title,
        )

    filtered_df = df.copy()

    if selected_level != "All":

        filtered_df = filtered_df[
            filtered_df["alert_level"] == selected_level
        ]

    if selected_status != "All":

        filtered_df = filtered_df[
            filtered_df["status"] == selected_status
        ]

    section(
        "Alerts",
        f"Showing {len(filtered_df)} of {len(df)}, "
        "highest risk first.",
    )

    if filtered_df.empty:

        st.info(
            "No alerts match these filters. "
            "Set one of them back to All."
        )

        return

    # -----------------------------------------
    # DISPLAY ALERT CARDS
    # -----------------------------------------

    filtered_df = filtered_df.assign(
        _risk_rank=filtered_df["alert_level"].map(
            {"High": 1, "Medium": 2}
        )
    ).sort_values(
        ["_risk_rank", "confidence"],
        ascending=[True, False]
    )

    rows = [row for _, row in filtered_df.iterrows()]

    # Two cards per line, so the order still reads left to right
    for start in range(0, len(rows), 2):

        for column, row in zip(
            st.columns(2),
            rows[start:start + 2]
        ):

            with column:

                _show_alert_card(row)
