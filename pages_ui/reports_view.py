from pathlib import Path

import streamlit as st

from services.audit_service import (
    log_activity
)

from services.report_service import (
    build_latest_analysis,
    export_csv_report,
    export_excel_report,
    get_priority_risk_analysis,
    get_report_history,
    prepare_export_dataframe,
    save_report_record,
)

from utils.ui_theme import (
    facts,
    figures,
    page_header,
    risk_bar_chart,
    section,
    table,
)


def _record_report(report_type, file_path, activity, session_key):
    """Save the report record, audit entry and download path."""

    save_report_record(
        user_id=st.session_state["user_id"],
        report_type=report_type,
        file_path=file_path
    )

    log_activity(
        st.session_state["user_id"],
        activity
    )

    st.session_state[session_key] = str(file_path)


def _show_download(session_key, label, mime):
    """Offer the prepared file, if it still exists."""

    file_path = st.session_state.get(session_key)

    if not file_path:
        return

    report_file = Path(file_path)

    if report_file.exists():

        st.download_button(
            label=label,
            data=report_file.read_bytes(),
            file_name=report_file.name,
            mime=mime,
            type="primary",
            use_container_width=True
        )


def show_reports():
    """
    Display report analysis and
    export interface.
    """

    page_header(
        "Security Risk Analysis Reports",
        "Review and export the latest "
        "AI-assisted security risk assessment.",
    )

    try:

        summary, risk_df = build_latest_analysis()

    except ValueError as error:

        st.warning(str(error))

        return

    # -----------------------------------------
    # REPORT PERIOD
    # -----------------------------------------

    facts(
        [
            ("Assessment Week", summary["assessment_week"]),
            ("Forecast Week", summary["forecast_week"]),
        ]
    )

    # -----------------------------------------
    # SUMMARY CARDS
    # -----------------------------------------

    figures(
        [
            ("States/FCT", summary["states_assessed"]),
            ("Low Risk", summary["low_risk"], "Low"),
            ("Medium Risk", summary["medium_risk"], "Medium"),
            ("High Risk", summary["high_risk"], "High"),
            (
                "Average Model Confidence",
                f"{summary['average_confidence'] * 100:.2f}%",
            ),
        ]
    )

    # -----------------------------------------
    # RISK DISTRIBUTION
    # -----------------------------------------

    distribution = (
        risk_df["risk_level"]
        .value_counts()
        .reindex(["Low", "Medium", "High"], fill_value=0)
        .reset_index()
    )

    distribution.columns = ["Risk Level", "States"]

    st.plotly_chart(
        risk_bar_chart(
            distribution,
            "Latest Security Risk Distribution",
        ),
        use_container_width=True
    )

    # -----------------------------------------
    # PRIORITY RISK ANALYSIS
    # -----------------------------------------

    section(
        "Priority Risk Analysis",
        "States predicted as High or Medium risk.",
    )

    priority_df = get_priority_risk_analysis(risk_df)

    if priority_df.empty:

        st.info(
            "No High or Medium risk states "
            "were identified."
        )

    else:

        table(prepare_export_dataframe(priority_df))

    # -----------------------------------------
    # FULL STATE REPORT
    # -----------------------------------------

    section("State-Level Risk Assessment")

    table(prepare_export_dataframe(risk_df))

    # -----------------------------------------
    # EXPORT REPORTS
    # -----------------------------------------

    section(
        "Export Analysis",
        "Prepare a report first. Its download button "
        "then appears underneath.",
    )

    export_col1, export_col2 = st.columns(2)

    with export_col1:

        if st.button(
            "Prepare CSV Report",
            use_container_width=True
        ):

            _record_report(
                "CSV Risk Analysis",
                export_csv_report(risk_df),
                "Generated CSV security "
                "risk analysis report.",
                "csv_report_path",
            )

        _show_download(
            "csv_report_path",
            "Download CSV Report",
            "text/csv",
        )

    with export_col2:

        if st.button(
            "Prepare Excel Report",
            use_container_width=True
        ):

            _record_report(
                "Excel Risk Analysis",
                export_excel_report(summary, risk_df),
                "Generated Excel security "
                "risk analysis report.",
                "excel_report_path",
            )

        _show_download(
            "excel_report_path",
            "Download Excel Report",
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet",
        )

    # -----------------------------------------
    # REPORT HISTORY
    # -----------------------------------------

    section("Report History")

    history_df = get_report_history()

    if history_df.empty:

        st.info(
            "No reports have been generated yet."
        )

    else:

        table(
            history_df[
                [
                    "report_id",
                    "report_type",
                    "created_at",
                    "file_name",
                ]
            ].rename(
                columns={
                    "report_id": "Report ID",
                    "report_type": "Report Type",
                    "created_at": "Created",
                    "file_name": "File Name",
                }
            )
        )
