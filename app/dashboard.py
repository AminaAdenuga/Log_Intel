
import sys
from pathlib import Path
from datetime import date
import html

import pandas as pd
import streamlit as st

# ---------------------------------------------------------
# PROJECT SETUP
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.retrieval import get_equipment_readings


# ---------------------------------------------------------
# PAGE CONFIGURATION
# ---------------------------------------------------------

st.set_page_config(
    page_title="LogIntel | Industrial Intelligence",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------
# CUSTOM DESIGN SYSTEM
# ---------------------------------------------------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

    :root {
        --navy: #101D2D;
        --navy-light: #1A2B40;
        --teal: #16A6A0;
        --teal-soft: #E5F5F3;
        --background: #F4F7FA;
        --surface: #FFFFFF;
        --text: #172638;
        --muted: #738195;
        --border: #E5EAF0;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    .stApp {
        background: var(--background);
        color: var(--text);
    }

    #MainMenu, footer, header {
        visibility: hidden;
    }

    [data-testid="stToolbar"],
    [data-testid="stDecoration"] {
        display: none;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    /* SIDEBAR */

    [data-testid="stSidebar"] {
        background: var(--navy);
        border-right: 1px solid #26374B;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding: 1.5rem 1rem;
    }

    [data-testid="stSidebar"] * {
        color: #E8EEF5;
    }

    .brand {
        font-family: 'Manrope', sans-serif;
        font-size: 1.55rem;
        font-weight: 800;
        letter-spacing: -1px;
        color: #FFFFFF;
        margin-bottom: 0;
    }

    .brand-accent {
        color: #35C4B8;
    }

    .brand-subtitle {
        color: #9AAABD;
        font-size: 0.72rem;
        letter-spacing: 1.8px;
        text-transform: uppercase;
        margin-top: 4px;
    }

    .sidebar-divider {
        border-top: 1px solid #2B3B4F;
        margin: 1.7rem 0;
    }

    .sidebar-section {
        color: #8294A9;
        font-size: 0.68rem;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin: 1.2rem 0 0.7rem 0;
    }

    .sidebar-item {
        padding: 0.7rem 0.8rem;
        border-radius: 7px;
        color: #BDCAD8;
        font-size: 0.88rem;
        margin-bottom: 0.35rem;
    }

    .sidebar-item.active {
        background: #20394B;
        color: #FFFFFF;
        border-left: 3px solid #35C4B8;
    }

    .sidebar-footer {
        color: #8294A9;
        font-size: 0.72rem;
        line-height: 1.7;
        margin-top: 3rem;
    }

    /* HEADER */

    .topline {
        color: var(--muted);
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 0.55rem;
    }

    .page-title {
        font-family: 'Manrope', sans-serif;
        font-size: 2rem;
        line-height: 1.2;
        font-weight: 800;
        letter-spacing: -1px;
        color: var(--text);
        margin: 0;
    }

    .page-description {
        color: var(--muted);
        font-size: 0.92rem;
        margin-top: 0.55rem;
    }

    .system-status {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: #E8F5EF;
        color: #23784D;
        padding: 8px 13px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 700;
    }

    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #2BA66A;
    }

    .section-heading {
        font-family: 'Manrope', sans-serif;
        font-size: 1.05rem;
        font-weight: 800;
        color: var(--text);
        margin-bottom: 0.25rem;
    }

    .section-description {
        color: var(--muted);
        font-size: 0.82rem;
        margin-bottom: 1rem;
    }

    /* CARDS */

    .metric-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.15rem 1.25rem;
        min-height: 125px;
        box-shadow: 0 2px 8px rgba(20, 40, 65, 0.025);
    }

    .metric-label {
        color: var(--muted);
        font-size: 0.76rem;
        font-weight: 600;
        margin-bottom: 0.8rem;
    }

    .metric-value {
        color: var(--text);
        font-family: 'Manrope', sans-serif;
        font-size: 1.65rem;
        font-weight: 800;
        letter-spacing: -0.8px;
    }

    .metric-caption {
        color: var(--muted);
        font-size: 0.73rem;
        margin-top: 0.25rem;
    }

    .workspace-card {
        background: #FFFFFF;
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.3rem;
    }

    .equipment-banner {
        background: var(--navy);
        border-radius: 12px;
        padding: 1.4rem 1.6rem;
        color: white;
        margin: 1.2rem 0 1.4rem 0;
    }

    .equipment-label {
        color: #A9B9CA;
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 1.3px;
        margin-bottom: 0.4rem;
    }

    .equipment-serial {
        font-family: 'Manrope', sans-serif;
        font-size: 1.45rem;
        font-weight: 800;
        color: white;
    }

    .equipment-detail {
        color: #C4D0DC;
        font-size: 0.82rem;
        margin-top: 0.35rem;
    }

    /* INPUTS AND BUTTONS */

    div[data-testid="stTextInput"] label,
    div[data-testid="stDateInput"] label {
        color: #526276;
        font-weight: 600;
        font-size: 0.82rem;
    }

    div[data-testid="stTextInput"] input,
    div[data-testid="stDateInput"] input {
        background: #FFFFFF;
        border: 1px solid #DCE4EC;
        border-radius: 7px;
        min-height: 42px;
    }

    div.stButton > button,
    div[data-testid="stFormSubmitButton"] button {
        background: var(--teal);
        color: white;
        border: none;
        border-radius: 7px;
        font-weight: 700;
        min-height: 42px;
        padding: 0.5rem 1.3rem;
    }

    div.stButton > button:hover,
    div[data-testid="stFormSubmitButton"] button:hover {
        background: #128C87;
        color: white;
        border: none;
    }

    /* DATA TABLE */

    [data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 9px;
        overflow: hidden;
    }

    .footer-note {
        color: #98A4B3;
        font-size: 0.72rem;
        text-align: center;
        padding-top: 2rem;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div class="brand">
            LOG<span class="brand-accent">INTEL</span>
        </div>
        <div class="brand-subtitle">
            Industrial intelligence
        </div>

        <div class="sidebar-divider"></div>

        <div class="sidebar-section">Workspace</div>

        <div class="sidebar-item active">
            ◈ &nbsp; Equipment records
        </div>

        <div class="sidebar-item">
            ▤ &nbsp; Document intelligence
        </div>

        <div class="sidebar-item">
            ◷ &nbsp; Review management
        </div>

        <div class="sidebar-item">
            ⌕ &nbsp; Search history
        </div>

        <div class="sidebar-divider"></div>

        <div class="sidebar-section">System</div>

        <div class="sidebar-item">
            ⚙ &nbsp; Configuration
        </div>

        <div class="sidebar-footer">
            LOGINTEL<br>
            Industrial record intelligence<br><br>
            Local development environment
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------
# MAIN HEADER
# ---------------------------------------------------------

header_left, header_right = st.columns([5, 1.5])

with header_left:
    st.markdown(
        """
        <div class="topline">Operations workspace / Equipment</div>
        <div class="page-title">Equipment records</div>
        <div class="page-description">
            Access and investigate historical equipment operating records.
        </div>
        """,
        unsafe_allow_html=True,
    )

with header_right:
    st.markdown(
        """
        <div style="text-align:right; padding-top:12px;">
            <span class="system-status">
                <span class="status-dot"></span>
                SYSTEM READY
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<br>", unsafe_allow_html=True)


# ---------------------------------------------------------
# EQUIPMENT SEARCH
# ---------------------------------------------------------

st.markdown(
    """
    <div class="section-heading">Record lookup</div>
    <div class="section-description">
        Select an equipment serial number and reporting date to retrieve its readings.
    </div>
    """,
    unsafe_allow_html=True,
)

with st.container(border=True):

    with st.form("equipment_search"):

        search_col, date_col, button_col = st.columns([2, 1.5, 1])

        with search_col:
            serial_number = st.text_input(
                "Equipment serial number",
                value="20JA0950",
                placeholder="e.g. 20JA0950",
            )

        with date_col:
            reading_date = st.date_input(
                "Record date",
                value=date(2024, 11, 21),
            )

        with button_col:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            submitted = st.form_submit_button(
                "Retrieve records",
                use_container_width=True,
            )


# ---------------------------------------------------------
# RETRIEVE AND DISPLAY RECORDS
# ---------------------------------------------------------

if submitted:

    if not serial_number.strip():
        st.warning("Enter an equipment serial number.")

    else:
        try:
            readings = get_equipment_readings(
                serial_number.strip(),
                reading_date,
            )

            if not readings:
                st.info(
                    "No equipment readings were found for the selected date."
                )

            else:

                first_reading = readings[0]

                equipment_serial = first_reading.get(
                    "equipment_serial_number",
                    serial_number,
                )

                equipment_model = first_reading.get(
                    "equipment_model", "Not specified"
                )

                equipment_location = first_reading.get(
                    "location",
                    "Location not available",
                )

                # EQUIPMENT BANNER

                st.markdown(
                    f"""
                    <div class="equipment-banner">
                        <div class="equipment-label">
                            Selected equipment
                        </div>
                        <div class="equipment-serial">
                            {html.escape(str(equipment_serial))}
                        </div>
                        <div class="equipment-detail">
                            Model: {html.escape(str(equipment_model))}
                            &nbsp; | &nbsp;
                            Date: {reading_date.strftime("%d %B %Y")}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # METRIC CARDS

                metric1, metric2, metric3 = st.columns(3)

                with metric1:
                    st.markdown(
                        f"""
                        <div class="metric-card">
                            <div class="metric-label">Readings retrieved</div>
                            <div class="metric-value">{len(readings)}</div>
                            <div class="metric-caption">For selected date</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                with metric2:
                    st.markdown(
                        f"""
                        <div class="metric-card">
                            <div class="metric-label">Parameters monitored</div>
                            <div class="metric-value">{len(readings)}</div>
                            <div class="metric-caption">Recorded measurements</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                with metric3:
                    st.markdown(
                        f"""
                        <div class="metric-card">
                            <div class="metric-label">Reporting date</div>
                            <div class="metric-value" style="font-size:1.2rem;">
                                {reading_date.strftime("%d %b %Y")}
                            </div>
                            <div class="metric-caption">Historical record</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                st.markdown("<br>", unsafe_allow_html=True)

                # READINGS TABLE

                st.markdown(
                    """
                    <div class="section-heading">Recorded measurements</div>
                    <div class="section-description">
                        Extracted readings alongside their original OCR transcriptions.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                table_rows = []

                for item in readings:

                    confidence = item.get("confidence")

                    if confidence is not None:
                        confidence_display = f"{float(confidence):.1%}"
                    else:
                        confidence_display = "Not available"

                    # retrieval.get_equipment_readings returns "value"
                    value = item.get("value")

                    table_rows.append(
                        {
                            "Parameter": item.get("parameter_code", ""),
                            "Description": item.get("parameter_name", ""),
                            "Recorded value": value,
                            "Unit": item.get("unit", ""),
                            "Original OCR": item.get("original_ocr", ""),
                            "OCR confidence": confidence_display,
                        }
                    )

                readings_df = pd.DataFrame(table_rows)

                st.dataframe(
                    readings_df,
                    use_container_width=True,
                    hide_index=True,
                    height=300,
                    column_config={
                        "Parameter": st.column_config.TextColumn(
                            "Parameter",
                            width="small",
                        ),
                        "Description": st.column_config.TextColumn(
                            "Measurement description",
                            width="large",
                        ),
                        "Recorded value": st.column_config.NumberColumn(
                            "Recorded value",
                            format="%.2f",
                        ),
                        "Unit": st.column_config.TextColumn(
                            "Unit",
                            width="small",
                        ),
                        "Original OCR": st.column_config.TextColumn(
                            "Original OCR transcription",
                        ),
                        "OCR confidence": st.column_config.TextColumn(
                            "OCR confidence",
                        ),
                    },
                )

                st.caption(
                    "Original OCR transcriptions are displayed separately "
                    "from the stored measurement values."
                )

        except ValueError as error:
            st.warning(str(error))

        except Exception as error:
            st.error(f"Unable to retrieve equipment records: {error}")


# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------

st.markdown(
    """
    <div class="footer-note">
        LOGINTEL · INDUSTRIAL OPERATIONS INTELLIGENCE
    </div>
    """,
    unsafe_allow_html=True,
)
