import pandas as pd
import plotly.express as px
import streamlit as st

from services.dashboard_service import (
    get_dashboard_summary,
    get_events_by_state,
    get_fatalities_by_state,
    get_weekly_event_trend,
    get_dataset_date_range
)

from utils.ui_theme import (
    BRAND,
    FATALITY,
    figures,
    page_header,
    section,
    style_figure,
)


def _top_states_chart(df, value, label, title, color):
    """Horizontal bar chart of the ten highest states."""

    top = (
        df
        .sort_values(value, ascending=False)
        .head(10)
    )

    figure = px.bar(
        top,
        x=value,
        y="state",
        orientation="h",
        title=title,
        labels={value: label, "state": ""},
        text=value,
        color_discrete_sequence=[color],
    )

    figure.update_traces(
        texttemplate="%{x:,}",
        textposition="outside",
        cliponaxis=False,
    )

    style_figure(figure, height=440, horizontal=True)

    figure.update_layout(
        margin_r=56,
        yaxis={"categoryorder": "total ascending"},
    )

    st.plotly_chart(figure, use_container_width=True)


def show_dashboard():
    """
    Display main dashboard.
    """

    page_header(
        "Security Risk Dashboard",
        "Historical ACLED security incident overview for Nigeria",
    )

    summary = get_dashboard_summary()

    # -----------------------------------------
    # SUMMARY CARDS
    # -----------------------------------------

    figures(
        [
            (
                "Represented Events",
                f"{summary['represented_events']:,}",
            ),
            (
                "Recorded Fatalities",
                f"{summary['fatalities']:,}",
            ),
            (
                "States / FCT",
                f"{summary['locations']:,}",
            ),
            (
                "Active Alerts",
                f"{summary['active_alerts']:,}",
            ),
        ]
    )

    # -----------------------------------------
    # EVENTS AND FATALITIES BY STATE
    # -----------------------------------------

    events_df = pd.DataFrame(get_events_by_state())

    fatalities_df = pd.DataFrame(get_fatalities_by_state())

    if not events_df.empty or not fatalities_df.empty:

        section("Most Affected States")

        events_col, fatalities_col = st.columns(2)

        if not events_df.empty:

            with events_col:

                _top_states_chart(
                    events_df,
                    "events",
                    "Events",
                    "Top 10 States by Represented Events",
                    BRAND,
                )

        if not fatalities_df.empty:

            with fatalities_col:

                _top_states_chart(
                    fatalities_df,
                    "fatalities",
                    "Fatalities",
                    "Top 10 States by Recorded Fatalities",
                    FATALITY,
                )

    # -----------------------------------------
    # WEEKLY TREND
    # -----------------------------------------

    trend_df = pd.DataFrame(get_weekly_event_trend())

    if not trend_df.empty:

        section("Trend Over Time")

        trend_df["week"] = pd.to_datetime(trend_df["week"])

        trend_figure = px.line(
            trend_df,
            x="week",
            y="events",
            title="Weekly Security Event Trend",
            labels={"week": "Week", "events": "Events"},
            color_discrete_sequence=[BRAND],
        )

        trend_figure.update_traces(line_width=2)

        style_figure(trend_figure)

        trend_figure.update_layout(hovermode="x unified")

        st.plotly_chart(
            trend_figure,
            use_container_width=True
        )

    earliest, latest = get_dataset_date_range()

    if earliest and latest:

        st.caption(
            f"Dataset coverage: "
            f"{earliest} to {latest}"
        )
