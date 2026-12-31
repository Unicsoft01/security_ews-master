"""
Shared look and feel for every page in the application.

This module only draws things. It does not read the database, call any
service, or change login/session values. The single session key it uses
is "_ui_flash", which carries a confirmation message across st.rerun().

Change the colours below to re-theme the whole application.
"""

from html import escape
from inspect import signature

import pandas as pd
import streamlit as st


INK = "#16324F"
BRAND = "#2F6B9A"
FATALITY = "#7A4B6B"

RISK_COLORS = {
    "Low": "#2E8B57",
    "Medium": "#F4A261",
    "High": "#D62828",
}

RISK_LEVELS = ["Low", "Medium", "High"]

_FLASH_KEY = "_ui_flash"

_RISK_TINTS = {
    "Low": "rgba(46, 139, 87, 0.20)",
    "Medium": "rgba(244, 162, 97, 0.32)",
    "High": "rgba(214, 40, 40, 0.22)",
}

# Greys are translucent and text inherits its colour, so the pages work
# in both the light and dark Streamlit themes.
_CSS = """
.ew-head { margin: 0 0 1.1rem; }
.ew-head h1 {
    font-size: clamp(1.7rem, 3.2vw, 2.35rem); font-weight: 700;
    letter-spacing: -0.02em; line-height: 1.15; margin: 0; padding: 0;
}
.ew-head p {
    font-size: 1rem; line-height: 1.5; opacity: .74;
    max-width: 72ch; margin: .45rem 0 0;
}
.ew-scale { display: flex; gap: 3px; width: 108px; height: 5px; margin-top: .9rem; }
.ew-scale i { display: block; flex: 1; height: 100%; }
.ew-section { margin: 1.5rem 0 .2rem; }
.ew-section h2 {
    font-size: 1.28rem; font-weight: 650; letter-spacing: -0.01em;
    line-height: 1.3; margin: 0; padding: 0;
}
.ew-section p {
    font-size: .92rem; line-height: 1.5; opacity: .72;
    max-width: 78ch; margin: .25rem 0 .6rem;
}
[data-testid="stMarkdownContainer"] h4 { font-size: 1.05rem; }
.ew-figures {
    display: grid; gap: 1px; overflow: hidden;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    border: 1px solid rgba(128,128,128,.28); border-radius: 10px;
    margin: .3rem 0 .6rem;
}
.ew-figure {
    padding: .95rem 1.1rem 1rem; border-top: 4px solid transparent;
    box-shadow: 1px 0 0 rgba(128,128,128,.28), 0 1px 0 rgba(128,128,128,.28);
}
.ew-figure span { display: block; font-size: .88rem; opacity: .76; }
.ew-figure strong {
    display: block; font-size: 1.75rem; font-weight: 680; line-height: 1.2;
    letter-spacing: -0.02em; margin-top: .2rem; overflow-wrap: anywhere;
}
.ew-figure strong.ew-long { font-size: 1.15rem; line-height: 1.45; }
.ew-facts {
    display: flex; flex-wrap: wrap; gap: .5rem 2.2rem;
    padding: .75rem 1.1rem; margin: 0 0 .7rem; border-radius: 8px;
    background: rgba(47,107,154,.13);
}
.ew-facts div { font-size: .95rem; }
.ew-facts span { opacity: .76; margin-right: .45rem; }
.ew-facts b { font-weight: 650; }
.ew-band { display: flex; gap: 3px; height: 16px; margin: .5rem 0 .5rem; }
.ew-band i { display: block; min-width: 4px; border-radius: 3px; }
.ew-key {
    display: flex; flex-wrap: wrap; gap: .3rem 1.4rem;
    font-size: .92rem; margin-bottom: .5rem;
}
.ew-dot {
    display: inline-block; width: 11px; height: 11px; border-radius: 50%;
    margin-right: .45rem;
}
.ew-alert {
    display: flex; justify-content: space-between; gap: .8rem;
    border-left: 6px solid; padding: .1rem 0 .1rem .85rem;
    margin-bottom: .75rem;
}
.ew-alert h3 {
    font-size: 1.15rem; font-weight: 660; line-height: 1.3;
    margin: 0; padding: 0;
}
.ew-alert p { font-size: .92rem; margin: .2rem 0 0; }
.ew-status {
    align-self: flex-start; padding: .15rem .65rem; border-radius: 99px;
    font-size: .85rem; font-weight: 600; white-space: nowrap;
    border: 1px solid rgba(128,128,128,.5);
}
.ew-meta {
    display: flex; flex-wrap: wrap; gap: .25rem 1.5rem; font-size: .92rem;
    margin-bottom: .6rem;
}
.ew-meta span { opacity: .74; }
.ew-meta b { font-weight: 650; }
.ew-guide { display: grid; gap: .55rem; margin: .3rem 0 .6rem; }
.ew-guide div { font-size: .96rem; line-height: 1.5; }
.ew-steps {
    display: grid; gap: .5rem; margin: .5rem 0 .8rem; padding: 0;
    grid-template-columns: repeat(auto-fit, minmax(112px, 1fr));
    counter-reset: ew;
}
.ew-steps div {
    counter-increment: ew; padding: .7rem .8rem; border-radius: 6px;
    border-top: 3px solid #2F6B9A; background: rgba(47,107,154,.11);
    font-size: .92rem; font-weight: 600; line-height: 1.35;
}
.ew-steps div::before {
    content: counter(ew); display: block; font-size: 1.1rem;
    font-weight: 700; opacity: .62; margin-bottom: .25rem;
}
.ew-login { text-align: center; margin: 5vh auto 1.6rem; }
.ew-login h1 {
    font-size: clamp(1.75rem, 3.6vw, 2.6rem); font-weight: 700;
    letter-spacing: -0.025em; line-height: 1.15; margin: 0; padding: 0;
}
.ew-login p { font-size: 1.05rem; opacity: .76; margin: .6rem 0 0; }
.ew-login .ew-scale { width: 150px; margin: 1.3rem auto 0; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button,
[data-testid="stFormSubmitButton"] button {
    border-radius: 8px; font-weight: 600;
}
span[data-baseweb="tag"], .stMultiSelect span[data-tag] {
    background: #2F6B9A !important; color: #FFFFFF !important;
}
button[kind="primary"], button[kind="primaryFormSubmit"] {
    background: #2F6B9A !important; border-color: #2F6B9A !important;
    color: #FFFFFF !important;
}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {
    background: #16324F !important; border-color: #16324F !important;
}
button[kind="primary"]:focus-visible,
button[kind="primaryFormSubmit"]:focus-visible {
    outline: 3px solid rgba(47,107,154,.55) !important; outline-offset: 2px;
}
"""


def _html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def _text(value) -> str:
    """Make any value safe to place inside HTML."""
    return " ".join(
        escape(str(value)).replace("$", "&#36;").split()
    )


def _style_tag() -> str:
    return "<style>" + " ".join(_CSS.split()) + "</style>"


def _scale() -> str:
    parts = "".join(
        f'<i style="background:{RISK_COLORS[level]}"></i>'
        for level in RISK_LEVELS
    )
    return f'<div class="ew-scale" aria-hidden="true">{parts}</div>'


# ------------------------------------------------------------
# PAGE STRUCTURE
# ------------------------------------------------------------


def page_header(title: str, description: str = "") -> None:
    """Page title. Also loads the styles and shows any saved message."""
    text = f"<p>{_text(description)}</p>" if description else ""

    _html(
        f'{_style_tag()}<div class="ew-head"><h1>{_text(title)}</h1>'
        f"{text}{_scale()}</div>"
    )

    message = st.session_state.pop(_FLASH_KEY, None)

    if message:
        kind, body = message
        (st.success if kind == "success" else st.info)(body)


def login_header(title: str, description: str) -> None:
    _html(
        f'{_style_tag()}<div class="ew-login"><h1>{_text(title)}</h1>'
        f"<p>{_text(description)}</p>{_scale()}</div>"
    )


def section(title: str, description: str = "") -> None:
    text = f"<p>{_text(description)}</p>" if description else ""
    _html(
        f'<div class="ew-section"><h2>{_text(title)}</h2>{text}</div>'
    )


def flash(message: str, kind: str = "success") -> None:
    """Show a message on the next run, so st.rerun() does not erase it."""
    st.session_state[_FLASH_KEY] = (kind, message)


# ------------------------------------------------------------
# FIGURES AND RISK DISPLAY
# ------------------------------------------------------------


def figures(items) -> None:
    """
    Row of headline numbers.

    items: (label, value) or (label, value, risk level) tuples.
    """
    cells = []

    for item in items:
        label, value = item[0], _text(item[1])
        level = item[2] if len(item) > 2 else None
        color = RISK_COLORS.get(level, "transparent")
        size = ' class="ew-long"' if len(value) > 12 else ""

        cells.append(
            f'<div class="ew-figure" style="border-top-color:{color}">'
            f"<span>{_text(label)}</span>"
            f"<strong{size}>{value}</strong></div>"
        )

    _html(f'<div class="ew-figures">{"".join(cells)}</div>')


def facts(items) -> None:
    """Tinted line of label/value pairs, such as the forecast week."""
    cells = "".join(
        f"<div><span>{_text(label)}</span><b>{_text(value)}</b></div>"
        for label, value in items
    )
    _html(f'<div class="ew-facts">{cells}</div>')


def risk_band(low: int, medium: int, high: int) -> None:
    """One bar showing how the states divide between risk levels."""
    counts = dict(zip(RISK_LEVELS, (int(low), int(medium), int(high))))
    total = sum(counts.values())

    if not total:
        return

    bar = "".join(
        f'<i style="flex:{count};background:{RISK_COLORS[level]}"></i>'
        for level, count in counts.items()
        if count
    )
    key = "".join(
        f'<div><span class="ew-dot" style="background:'
        f'{RISK_COLORS[level]}"></span>{level}: '
        f"{count / total:.0%}</div>"
        for level, count in counts.items()
    )

    _html(
        f'<div class="ew-band" aria-hidden="true">{bar}</div>'
        f'<div class="ew-key">{key}</div>'
    )


def risk_guide(items) -> None:
    """Explain each risk level. items: (level, meaning) tuples."""
    rows = "".join(
        f'<div><span class="ew-dot" style="background:'
        f'{RISK_COLORS[level]}"></span><b>{level}:</b> '
        f"{_text(meaning)}</div>"
        for level, meaning in items
    )
    _html(f'<div class="ew-guide">{rows}</div>')


def alert_heading(state, level, status) -> None:
    color = RISK_COLORS.get(level, "#808080")
    _html(
        f'<div class="ew-alert" style="border-color:{color}">'
        f"<div><h3>{_text(state)}</h3><p>{_text(level)} risk</p></div>"
        f'<span class="ew-status">{_text(status)}</span></div>'
    )


def meta(items) -> None:
    cells = "".join(
        f"<div><span>{_text(label)}</span> <b>{_text(value)}</b></div>"
        for label, value in items
    )
    _html(f'<div class="ew-meta">{cells}</div>')


def steps(names) -> None:
    """Numbered process steps."""
    cells = "".join(f"<div>{_text(name)}</div>" for name in names)
    _html(f'<div class="ew-steps">{cells}</div>')


# ------------------------------------------------------------
# TABLES AND CHARTS
# ------------------------------------------------------------


def _risk_cells(column: pd.Series) -> list[str]:
    return [
        f"background-color: {_RISK_TINTS[value]}; font-weight: 600"
        if isinstance(value, str) and value in _RISK_TINTS
        else ""
        for value in column
    ]


def _number(value) -> str:
    """Up to four decimals, without trailing zeros."""
    if pd.isna(value):
        return ""

    return f"{value:.4f}".rstrip("0").rstrip(".")


def table(df: pd.DataFrame, **options) -> None:
    """
    Full-width table. Any column holding only Low/Medium/High values
    is tinted by risk level. The data itself is not changed.
    """
    data = df.reset_index(drop=True)

    risk_columns = [
        name
        for name in data.columns
        if (values := set(data[name].dropna().astype(str).unique()))
        and values <= set(RISK_LEVELS)
    ] if data.columns.is_unique else []

    shown = (
        data.style
        .apply(_risk_cells, subset=risk_columns)
        .format(
            _number,
            subset=data.select_dtypes("float").columns,
        )
        if risk_columns
        else data
    )

    st.dataframe(
        shown,
        use_container_width=True,
        hide_index=True,
        **options,
    )


def confidence_column():
    """
    Show a 0-100 confidence value as a bar with its percentage.

    Older Streamlit versions can only draw the bar in the theme colour
    (red by default), which would read as "high risk". Those versions
    get the plain percentage instead.
    """
    progress = st.column_config.ProgressColumn

    if "color" in signature(progress).parameters:
        return progress(
            "Confidence (%)",
            format="%.2f%%",
            min_value=0,
            max_value=100,
            color=BRAND,
        )

    return st.column_config.NumberColumn(
        "Confidence (%)",
        format="%.2f%%",
    )


def style_figure(figure, height: int = 380, horizontal: bool = False):
    """Common Plotly styling."""
    figure.update_layout(
        height=height,
        margin={"l": 8, "r": 28, "t": 56, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        bargap=0.32,
    )
    grid = {"gridcolor": "rgba(128,128,128,0.22)", "zeroline": False}

    if horizontal:
        figure.update_xaxes(**grid)
        figure.update_yaxes(showgrid=False, automargin=True)
    else:
        figure.update_yaxes(**grid)
        figure.update_xaxes(showgrid=False)

    return figure


def risk_bar_chart(distribution: pd.DataFrame, title: str):
    """Bar chart for a table with 'Risk Level' and 'States' columns."""
    import plotly.express as px

    figure = px.bar(
        distribution,
        x="Risk Level",
        y="States",
        color="Risk Level",
        color_discrete_map=RISK_COLORS,
        category_orders={"Risk Level": RISK_LEVELS},
        text="States",
        title=title,
    )
    figure.update_traces(textposition="outside", cliponaxis=False)
    figure.update_layout(showlegend=False)

    return style_figure(figure, height=360)
