import pandas as pd
import plotly.express as px
import streamlit as st

from services.risk_assessment_service import (
    get_latest_risk_assessments
)

from utils.ui_theme import (
    RISK_COLORS,
    confidence_column,
    facts,
    figures,
    page_header,
    risk_band,
    risk_guide,
    section,
    table,
)


RISK_ORDER = {
    "High": 1,
    "Medium": 2,
    "Low": 3,
}


def prepare_map_data():
    """
    Retrieve and validate the latest
    state-level risk assessments.
    """

    df = (
        get_latest_risk_assessments()
    )

    if df.empty:
        return df

    df = df.copy()

    required_columns = [
        "state",
        "latitude",
        "longitude",
        "assessment_week",
        "forecast_week",
        "risk_level",
        "confidence",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:

        raise ValueError(
            "Risk map data is missing "
            f"required columns: "
            f"{missing_columns}"
        )

    # Remove records without usable coordinates
    df = df.dropna(
        subset=[
            "latitude",
            "longitude"
        ]
    ).copy()

    # Ensure numeric coordinates
    df["latitude"] = (
        pd.to_numeric(
            df["latitude"],
            errors="coerce"
        )
    )

    df["longitude"] = (
        pd.to_numeric(
            df["longitude"],
            errors="coerce"
        )
    )

    df = df.dropna(
        subset=[
            "latitude",
            "longitude"
        ]
    )

    # Defensive duplicate handling
    df = (
        df.sort_values(
            [
                "state",
                "confidence"
            ],
            ascending=[
                True,
                False
            ]
        )
        .drop_duplicates(
            subset=[
                "state"
            ],
            keep="first"
        )
        .reset_index(
            drop=True
        )
    )

    return df


def show_risk_map():
    """
    Display the geographic security-risk
    assessment for Nigerian states/FCT.
    """

    page_header(
        "Nigeria Security Risk Map",
        "Geographic visualisation of the latest AI-assisted "
        "next-week security risk assessment.",
    )

    df = prepare_map_data()

    if df.empty:

        st.warning(
            "No stored risk assessments "
            "are available. Run the Risk "
            "Assessment page first."
        )

        return

    # -----------------------------------------
    # FORECAST INFORMATION
    # -----------------------------------------

    facts(
        [
            ("Assessment Week", df["assessment_week"].iloc[0]),
            ("Forecast Week", df["forecast_week"].iloc[0]),
        ]
    )

    # -----------------------------------------
    # SUMMARY CARDS
    # -----------------------------------------

    low_count, medium_count, high_count = (
        int(df["risk_level"].eq(level).sum())
        for level in ["Low", "Medium", "High"]
    )

    figures(
        [
            ("States/FCT Mapped", len(df)),
            ("Low Risk", low_count, "Low"),
            ("Medium Risk", medium_count, "Medium"),
            ("High Risk", high_count, "High"),
        ]
    )

    risk_band(low_count, medium_count, high_count)

    # -----------------------------------------
    # FILTERS
    # -----------------------------------------

    state_col, risk_col = st.columns(2)

    with state_col:

        selected_state = st.selectbox(
            "Highlight State/FCT",
            ["All States"]
            + sorted(df["state"].unique().tolist())
        )

    with risk_col:

        selected_risks = st.multiselect(
            "Display Risk Levels",
            options=["High", "Medium", "Low"],
            default=["High", "Medium", "Low"]
        )

    # -----------------------------------------
    # STATE SUMMARY
    # -----------------------------------------

    if selected_state != "All States":

        state_record = df[
            df["state"] == selected_state
        ].iloc[0]

        section(f"{selected_state} Risk Summary")

        figures(
            [
                (
                    "Predicted Risk",
                    state_record["risk_level"],
                    state_record["risk_level"],
                ),
                (
                    "Confidence",
                    f"{state_record['confidence'] * 100:.2f}%",
                ),
                (
                    "Forecast Week",
                    str(state_record["forecast_week"]),
                ),
            ]
        )

    filtered_df = df[
        df["risk_level"].isin(selected_risks)
    ].copy()

    # If a specific state is selected,
    # keep that state in focus.
    if selected_state != "All States":

        filtered_df = filtered_df[
            filtered_df["state"] == selected_state
        ].copy()

    if filtered_df.empty:

        st.warning(
            "No states match the selected "
            "map filters."
        )

        return

    # Convert confidence for display
    filtered_df["confidence_percent"] = (
        filtered_df["confidence"] * 100
    ).round(2)

    # -----------------------------------------
    # GEOGRAPHIC RISK MAP
    # -----------------------------------------

    figure = px.scatter_geo(
        filtered_df,
        lat="latitude",
        lon="longitude",
        color="risk_level",
        size="confidence",
        size_max=19,
        hover_name="state",
        hover_data={
            "risk_level": True,
            "confidence_percent": True,
            "latitude": False,
            "longitude": False,
            "confidence": False,
        },
        color_discrete_map=RISK_COLORS,
        category_orders={
            "risk_level": ["High", "Medium", "Low"]
        },
        labels={
            "risk_level": "Risk Level",
            "confidence_percent": "Confidence (%)",
        },
        title="Next-Week Security Risk by State/FCT",
    )

    figure.update_traces(
        marker={
            "opacity": 0.9,
            "line": {"width": 1.5, "color": "#FFFFFF"},
        }
    )

    figure.update_geos(
        visible=True,
        resolution=50,
        bgcolor="rgba(0,0,0,0)",
        showframe=False,
        showcountries=True,
        countrycolor="#8A97A3",
        showcoastlines=True,
        coastlinecolor="#8A97A3",
        showland=True,
        landcolor="#EDF1F3",
        showocean=True,
        oceancolor="#D3E2EC",
        showlakes=True,
        lakecolor="#D3E2EC",
        lataxis_range=[4, 14.5],
        lonaxis_range=[2, 15]
    )

    figure.update_layout(
        height=650,
        margin={"l": 0, "r": 0, "t": 60, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.0,
            "x": 0,
            "title_text": "",
        },
    )

    st.plotly_chart(
        figure,
        use_container_width=True
    )

    st.caption(
        "Markers represent state/FCT centroid "
        "coordinates from the ACLED dataset; "
        "they do not represent exact incident "
        "locations. Marker size represents "
        "model classification confidence."
    )

    # -----------------------------------------
    # RISK INTERPRETATION
    # -----------------------------------------

    section("Risk Interpretation")

    risk_guide(
        [
            (
                "Low",
                "comparatively lower predicted security "
                "threat level for the forecast week.",
            ),
            (
                "Medium",
                "elevated conditions requiring closer "
                "monitoring.",
            ),
            (
                "High",
                "comparatively higher predicted security "
                "threat requiring priority attention.",
            ),
        ]
    )

    # -----------------------------------------
    # PRIORITY RISK AREAS
    # -----------------------------------------

    section(
        "Priority Risk Areas",
        "All High and Medium risk states in the latest "
        "assessment, whatever the map filters show.",
    )

    priority_df = df[
        df["risk_level"].isin(["High", "Medium"])
    ].copy()

    if priority_df.empty:

        st.info(
            "No High or Medium risk states "
            "are present in the latest assessment."
        )

        return

    priority_df["_risk_rank"] = (
        priority_df["risk_level"].map(RISK_ORDER)
    )

    priority_df = priority_df.sort_values(
        ["_risk_rank", "confidence"],
        ascending=[True, False]
    )

    priority_df["confidence"] = (
        priority_df["confidence"] * 100
    ).round(2)

    priority_df = priority_df[
        [
            "state",
            "risk_level",
            "confidence",
            "forecast_week"
        ]
    ].rename(
        columns={
            "state": "State/FCT",
            "risk_level": "Risk Level",
            "confidence": "Confidence (%)",
            "forecast_week": "Forecast Week",
        }
    )

    table(
        priority_df,
        column_config={
            "Confidence (%)": confidence_column()
        },
    )
