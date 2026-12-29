from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Job Operations Intelligence",
    page_icon="📊",
    layout="wide"
)


# ============================================================
# 2. PROFESSIONAL COLOR PALETTE
# ============================================================

NAVY = "#101626"
PANEL = "#1C2D50"
TEXT = "#F4F7FC"
MUTED = "#ADBFDC"

TEAL = "#08C5AE"
BLUE = "#48A9ED"
GOLD = "#FFB52E"
PURPLE = "#B595EF"
RED = "#FF7979"

COLORS = [
    TEAL,
    BLUE,
    GOLD,
    PURPLE,
    RED,
    "#38BDF8",
    "#96DBAF"
]

STATUS = {
    "Completed": TEAL,
    "Pending": GOLD,
    "In Progress": BLUE,
    "Cancelled": RED,
    "Canceled": RED
}


# ============================================================
# 3. PROFESSIONAL DARK NAVY DASHBOARD CSS
# ============================================================

st.html("""
<style>

/* Main dashboard background */

.stApp,
[data-testid="stHeader"] {
    background: #101626;
    color: #F4F7FC;
}

/* Main container */

.block-container {
    padding: 4.5rem 2rem 2rem;
    max-width: 1700px;
}

/* Dashboard panels */

.hero,
.kpi,
[data-testid="stPlotlyChart"],
[data-testid="stDataFrame"] {
    background: #1C2D50;
    border: 1px solid #30446B;
    border-radius: 14px;
    overflow: hidden;
}

/* Dashboard header */

.hero {
    background: #192640;
    padding: 18px 22px;
    display: flex;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
}

.hero h1 {
    color: #F4F7FC;
    font-size: 1.55rem;
    padding: 0;
    margin: 0 0 4px;
}

.hero small,
.kpi small {
    color: #ADBFDC;
    font-size: 0.8rem;
}

/* Record count badge */

.badge {
    color: #58EAD4;
    border: 1px solid #287A79;
    border-radius: 20px;
    padding: 6px 12px;
    font-size: 0.8rem;
}

/* KPI cards */

.kpi {
    padding: 17px;
    min-height: 126px;
    border-top: 3px solid var(--accent);
}

.kpi span,
[data-testid="stWidgetLabel"] p {
    font-size: 0.76rem;
    color: #B8CBE8;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.055em;
}

.kpi strong {
    display: block;
    margin: 5px 0;
    color: #FFFFFF;
    font-size: clamp(1.1rem, 1.8vw, 1.9rem);
    line-height: 1.25;
    overflow-wrap: anywhere;
    font-variant-numeric: tabular-nums;
}

.kpi small::before {
    content: "● ";
    color: var(--accent);
}

/* Section headings */

.section {
    color: #F4F7FC;
    border-left: 4px solid #08C5AE;
    padding-left: 10px;
    margin-top: 10px;
    font-size: 1.05rem;
    font-weight: 650;
}

/* Captions */

[data-testid="stCaptionContainer"] p {
    color: #ADBFDC;
}

/* Download button */

[data-testid="stDownloadButton"] button {
    background: #08C5AE;
    color: #071C25;
    border: 0;
}

[data-testid="stDownloadButton"] button:hover {
    background: #58EAD4;
    color: #071C25;
}

/* Responsive design */

@media (max-width: 760px) {

    .block-container {
        padding: 4rem 0.8rem 1rem;
    }

    .kpi {
        min-height: 0;
    }
}

</style>
""")


# ============================================================
# 4. LOAD AND CLEAN DATASET
# ============================================================

@st.cache_data
def load_data(path, modified_ns):

    df = pd.read_csv(
        path,
        encoding="utf-8-sig"
    )

    # Remove spaces from column names

    df.columns = df.columns.str.strip()

    # Required columns

    required = [
        "job_id",
        "date",
        "client",
        "site",
        "service",
        "area_sqm",
        "status",
        "cost_pkr"
    ]

    missing = [
        c for c in required
        if c not in df
    ]

    if missing:
        raise ValueError(
            "Missing columns: " + ", ".join(missing)
        )

    if df.columns.duplicated().any():
        raise ValueError(
            "Check the CSV for duplicate column names."
        )

    # Clean text columns

    for c in ["client", "site", "service", "status"]:

        text = (
            df[c]
            .astype("string")
            .str.strip()
            .str.replace(r"\s+", " ", regex=True)
        )

        df[c] = text.replace("", pd.NA)

    # Standardize job status

    df["status"] = (
        df["status"]
        .str.title()
        .replace({"Done": "Completed"})
    )

    # Convert dates

    df["date"] = pd.to_datetime(
        df["date"].astype("string"),
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    # Clean numeric columns

    for c in ["cost_pkr", "area_sqm"]:

        text = (
            df[c]
            .astype("string")
            .str.replace(
                r"(?i)Rs\.?\s*",
                "",
                regex=True
            )
        )

        text = (
            text
            .str.replace(",", "", regex=False)
            .str.strip()
        )

        df[c] = pd.to_numeric(
            text,
            errors="coerce"
        ).astype(float)

    # Remove duplicate jobs

    df = df.drop_duplicates(
        "job_id",
        keep="first"
    ).copy()

    # Prevent division by zero

    area = df["area_sqm"].where(
        df["area_sqm"] > 0
    )

    # Calculate cost per square metre

    df["cost_per_sqm"] = (
        df["cost_pkr"] / area
    )

    return df


# ============================================================
# 5. READ CSV FILE
# ============================================================

path = Path(__file__).resolve().with_name(
    "DUMMY_cleaned_data.csv"
)

try:

    df = load_data(
        path,
        path.stat().st_mtime_ns
    )

except (OSError, ValueError) as exc:

    st.error(
        f"Could not read {path.name}. {exc}"
    )

    st.stop()


# ============================================================
# 6. DASHBOARD HEADER PLACEHOLDER
# ============================================================

header = st.empty()


# ============================================================
# 7. HORIZONTAL DASHBOARD FILTERS
# ============================================================

fields = {
    "client": "Client",
    "service": "Service",
    "site": "Site",
    "status": "Job status"
}

mask = pd.Series(
    True,
    index=df.index
)


with st.container(border=True):

    # Create four horizontal filters

    for col, (field, label) in zip(
        st.columns(4),
        fields.items()
    ):

        options = sorted(
            df[field]
            .dropna()
            .unique()
            .tolist()
        )

        chosen = col.multiselect(
            label,
            options,
            default=options,
            key=field
        )

        mask &= df[field].isin(chosen)

    # Apply selected filters

    data = df.loc[mask].copy()

    # Date range filter

    dates = data["date"].dropna()

    if not dates.empty:

        first = dates.min().date()
        last = dates.max().date()

        period = st.columns([2, 3])[0].date_input(
            "Date range",
            value=(first, last),
            min_value=first,
            max_value=last
        )

        if period and len(period) == 2:

            data = data.loc[
                data["date"]
                .dt.date
                .between(*period)
            ]


# ============================================================
# 8. EXECUTIVE DASHBOARD HEADER
# ============================================================

header.html(
    '<div class="hero">'
    '<div>'
    '<h1>Job Operations Intelligence</h1>'
    '<small>Operational performance and financial analysis</small>'
    '</div>'
    f'<div class="badge">'
    f'Showing {len(data):,} of {len(df):,} records'
    '</div>'
    '</div>'
)


# ============================================================
# 9. NUMBER FORMATTING FUNCTION
# ============================================================

def compact(n):

    for scale, suffix in [
        (1e9, "B"),
        (1e6, "M"),
        (1e3, "K")
    ]:

        if abs(n) >= scale:

            return f"{n / scale:,.1f}{suffix}"

    return f"{n:,.0f}"


# ============================================================
# 10. CALCULATE BUSINESS KPIs
# ============================================================

jobs = data["job_id"].nunique()

cost = data["cost_pkr"].sum()

done = data["status"].eq("Completed").sum()

pending = data["status"].eq("Pending").sum()

avg = data["cost_per_sqm"].mean()

avg_label = (
    "N/A"
    if pd.isna(avg)
    else f"PKR {avg:,.2f}"
)


# ============================================================
# 11. PROFESSIONAL KPI CARDS
# ============================================================

cards = [

    (
        "Total jobs",
        f"{jobs:,}",
        "Unique job records",
        TEAL
    ),

    (
        "Total cost",
        f"PKR {compact(cost)}",
        f"PKR {cost:,.0f}",
        BLUE
    ),

    (
        "Completed jobs",
        f"{done:,}",
        "Work completed",
        PURPLE
    ),

    (
        "Pending jobs",
        f"{pending:,}",
        "Awaiting completion",
        GOLD
    ),

    (
        "Average cost / m²",
        avg_label,
        "Mean across valid jobs",
        RED
    )
]


# Render KPI cards directly as HTML

for col, (label, value, note, color) in zip(
    st.columns(5),
    cards
):

    col.html(
        f'<div class="kpi" style="--accent:{color}">'
        f'<span>{label}</span>'
        f'<strong>{value}</strong>'
        f'<small>{note}</small>'
        f'</div>'
    )


# ============================================================
# 12. SECTION HEADING FUNCTION
# ============================================================

def section(title):

    st.html(
        f'<div class="section">{title}</div>'
    )


# ============================================================
# 13. UNIVERSAL PROFESSIONAL CHART THEME
# ============================================================

def show(
    fig,
    title,
    height=380,
    legend=False
):

    fig.update_layout(

        template="plotly_dark",

        paper_bgcolor=PANEL,

        plot_bgcolor=PANEL,

        height=height,

        margin=dict(
            l=42,
            r=26,
            t=68,
            b=52
        ),

        title=dict(
            text=title,
            x=0.04,
            xanchor="left",
            font_size=17
        ),

        font=dict(
            family="Segoe UI, Arial",
            size=12,
            color=TEXT
        ),

        hoverlabel=dict(
            bgcolor=NAVY,
            bordercolor=TEAL,
            font_color=TEXT
        ),

        showlegend=legend,

        bargap=0.32,

        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=-0.07
        )
    )

    # X-axis styling

    fig.update_xaxes(
        automargin=True,
        tickfont_color=MUTED,
        zeroline=False
    )

    # Y-axis styling

    fig.update_yaxes(
        automargin=True,
        tickfont_color=MUTED,
        zeroline=False,
        gridcolor="#30446B"
    )

    # Display interactive chart

    st.plotly_chart(
        fig,
        theme=None,
        config={
            "displaylogo": False,
            "responsive": True
        }
    )


# ============================================================
# 14. REUSABLE BAR CHART FUNCTION
# ============================================================

def bars(
    series,
    title,
    palette,
    money=False
):

    if series.empty:

        st.info(
            f"{title} — no valid records."
        )

        return

    fmt = (
        "PKR %{y:,.2f}"
        if money
        else "%{y:,.0f}"
    )

    fig = go.Figure(

        go.Bar(

            x=series.index.tolist(),

            y=series.tolist(),

            marker_color=[
                palette[i % len(palette)]
                for i in range(len(series))
            ],

            texttemplate=fmt,

            textposition="outside",

            cliponaxis=False,

            hovertemplate=(
                "<b>%{x}</b><br>"
                + fmt
                + "<extra></extra>"
            )
        )
    )

    fig.update_xaxes(
        type="category",
        showgrid=False
    )

    fig.update_yaxes(
        title_text="PKR / m²" if money else "Jobs",
        rangemode="tozero"
    )

    show(
        fig,
        title,
        430 if money else 380
    )


# ============================================================
# 15. HANDLE EMPTY FILTER RESULTS
# ============================================================

if data.empty:

    st.info(
        "No matching jobs. Check the date range "
        "and select an option in every filter."
    )


else:

    # ========================================================
    # 16. PERFORMANCE OVERVIEW
    # ========================================================

    section("Performance overview")

    left, right = st.columns([1.2, 1])


    # ========================================================
    # 17. MONTHLY JOB TREND
    # ========================================================

    with left:

        monthly = (

            data.groupby(
                data["date"].dt.to_period("M")
            )["job_id"]

            .nunique()
        )

        if monthly.empty:

            st.info(
                "No valid dates for the monthly trend."
            )

        else:

            fig = go.Figure(

                go.Scatter(

                    x=monthly.index.astype(str).tolist(),

                    y=monthly.tolist(),

                    name="Total jobs",

                    mode="lines+markers",

                    line=dict(
                        color=TEAL,
                        width=3,
                        shape="spline",
                        smoothing=0.8
                    ),

                    marker=dict(

                        size=7,

                        color=TEAL,

                        line=dict(
                            color=PANEL,
                            width=1
                        )
                    ),

                    fill="tozeroy",

                    fillcolor="rgba(8,197,174,0.12)",

                    hovertemplate=(
                        "%{x}<br>"
                        "%{y:,.0f} jobs"
                        "<extra></extra>"
                    )
                )
            )

            fig.update_xaxes(
                type="category",
                showgrid=False
            )

            fig.update_yaxes(
                title_text="Jobs",
                rangemode="tozero",
                tickformat=",.0f"
            )

            fig.update_layout(
                hovermode="x unified"
            )

            show(
                fig,
                "Monthly job trend"
            )


    # ========================================================
    # 18. JOB STATUS DONUT CHART
    # ========================================================

    with right:

        counts = (

            data.groupby("status")["job_id"]

            .nunique()
        )

        colors = [

            STATUS.get(s, PURPLE)

            for s in counts.index
        ]

        fig = go.Figure(

            go.Pie(

                labels=counts.index.tolist(),

                values=counts.tolist(),

                hole=0.66,

                marker=dict(

                    colors=colors,

                    line=dict(
                        color=PANEL,
                        width=3
                    )
                ),

                textinfo="percent",

                textposition="inside",

                textfont_color=NAVY,

                hovertemplate=(
                    "%{label}<br>"
                    "%{value:,} jobs · %{percent}"
                    "<extra></extra>"
                )
            )
        )

        # Total jobs in the centre

        fig.add_annotation(

            x=0.5,

            y=0.5,

            text=f"<b>{jobs:,}</b><br>jobs",

            showarrow=False,

            font_size=21
        )

        show(
            fig,
            "Job status distribution",
            legend=True
        )


    # ========================================================
    # 19. OPERATIONAL ANALYSIS
    # ========================================================

    section("Operational analysis")

    left, right = st.columns(2)


    # Jobs by service

    with left:

        bars(

            data.groupby("service")["job_id"].nunique(),

            "Jobs by service",

            COLORS
        )


    # Jobs by site

    with right:

        bars(

            data.groupby("site")["job_id"].nunique(),

            "Jobs by site",

            [
                BLUE,
                TEAL,
                PURPLE,
                GOLD,
                RED
            ]
        )


    # ========================================================
    # 20. FINANCIAL ANALYSIS
    # ========================================================

    section("Financial analysis")

    left, right = st.columns([1.2, 1])


    # ========================================================
    # 21. TOP 10 CLIENTS BY TOTAL COST
    # ========================================================

    with left:

        clients = (

            data.groupby("client")["cost_pkr"]

            .sum()

            .sort_values(ascending=False)

            .head(10)
        )

        fig = go.Figure(

            go.Bar(

                x=clients.tolist(),

                y=clients.index.tolist(),

                orientation="h",

                marker=dict(

                    color=clients.tolist(),

                    colorscale=[
                        "#286698",
                        TEAL
                    ],

                    showscale=False
                ),

                texttemplate="PKR %{x:,.0f}",

                textposition="auto",

                hovertemplate=(
                    "%{y}<br>"
                    "PKR %{x:,.0f}"
                    "<extra></extra>"
                )
            )
        )

        fig.update_yaxes(

            type="category",

            autorange="reversed",

            showgrid=False
        )

        fig.update_xaxes(

            title_text="Total cost (PKR)",

            showgrid=True,

            gridcolor="#30446B"
        )

        show(

            fig,

            "Top 10 clients by total cost",

            430
        )


    # ========================================================
    # 22. AVERAGE COST PER SQUARE METRE
    # ========================================================

    with right:

        rates = (

            data.groupby("service")["cost_per_sqm"]

            .mean()

            .dropna()
        )

        bars(

            rates,

            "Average cost per m² by service",

            [
                GOLD,
                TEAL,
                BLUE,
                PURPLE,
                RED
            ],

            True
        )


# ============================================================
# 23. DETAILED JOB RECORDS
# ============================================================

section("Detailed job records")

st.caption(
    f"Showing {len(data):,} records after filtering."
)


# ============================================================
# 24. COMPATIBLE TABLE STYLING
# ============================================================

def status_colors(column):

    return [

        f"color: {STATUS.get(str(value), TEXT)}"

        for value in column
    ]


table = data

if not data.empty and data.size <= 200_000:

    try:

        table = (

            data.style

            .format({

                "cost_pkr": "PKR {:,.0f}",

                "area_sqm": "{:,.2f}",

                "cost_per_sqm": "PKR {:,.2f}"

            }, na_rep="N/A")

            .apply(
                status_colors,
                subset=["status"]
            )
        )

    except (ImportError, AttributeError):

        table = data


st.dataframe(

    table,

    hide_index=True,

    height=380
)


# ============================================================
# 25. DOWNLOAD FILTERED DATA
# ============================================================

st.download_button(

    "Download filtered data",

    data=data.to_csv(
        index=False
    ).encode("utf-8"),

    file_name="filtered_job_operations.csv",

    mime="text/csv"
)


# ============================================================
# 26. PROFESSIONAL FOOTER
# ============================================================

st.caption(
    "Job Operations Intelligence · "
    "Python · Streamlit · Pandas · Plotly"
)