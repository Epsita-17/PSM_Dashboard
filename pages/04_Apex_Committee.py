import io
import re
import base64
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from openpyxl import load_workbook
import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="PSM Dashboard - All Departments",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# GOOGLE SHEET
# ============================================================
SPREADSHEET_ID = "1--X0TT5Ts92EKAxrhV-fQgqeTHBX3rDVc1Egg74MewM"

# IMPORTANT:
# These are the GIDs used for the All Departments dashboard.
# PT and the other modules are NOT read by row count from the
# whole workbook. Each module is loaded from its own tab/GID.
SHEETS = {
    "PT": "1997330551",
    "PHA": "1151637695",
    "PHA Recommendation": "1114420199",
    "MOC": "1493447251",
    "PSSR": "1914804736",
    "PS Incident": "354502422",  # corrected: Incident
    "Training": "1071736559",  # corrected: Training
    "SOC-SOL": "510439154",
    "Interlock ": 1552637895,
    "PSM CE ": 1552637895,
    "Failure Data": 1071263265,
    "Barrier Audit": "1741048982",
    "Audit Compliance": "1790395364",
}

# =========================================================
# HIDE STREAMLIT DEFAULT UI
# =========================================================

st.markdown("""
<style>

/* Hide Streamlit default menu */
#MainMenu {
    visibility: hidden !important;
    display: none !important;
}

/* Hide Streamlit footer */
footer {
    visibility: hidden !important;
    display: none !important;
}


/* Show Streamlit toolbar */
[data-testid="stToolbar"] {
    visibility: visible !important;
    display: flex !important;
}

/* Show Deploy button */
[data-testid="stAppDeployButton"] {
    visibility: visible !important;
    display: flex !important;
    opacity: 1 !important;
}


/* Hide Streamlit decoration */
[data-testid="stDecoration"] {
    visibility: hidden !important;
    display: none !important;
}

/* Hide status widget */
[data-testid="stStatusWidget"] {
    visibility: hidden !important;
    display: none !important;
}

</style>
""", unsafe_allow_html=True)
# ============================================================
# STYLE
# ============================================================
st.markdown(
    """
    <style>

    .stApp {
        background:#f3f8fc;
    }

    #MainMenu, footer {
        visibility:hidden;
    }



.block-container {
    padding:0rem 0.35rem 0rem 0.35rem !important;
    margin-top:-50px !important;
    margin-bottom:0px !important;
    max-width:100%;
}

/* REMOVE BOTTOM SPACE */
[data-testid="stAppViewContainer"] {
    padding-bottom:0px !important;
}

[data-testid="stMainBlockContainer"] {
    padding-bottom:0px !important;
    margin-bottom:0px !important;
}

section.main {
    padding-bottom:0px !important;
    margin-bottom:0px !important;
}

   div[data-testid="stMetric"] {
    background:#ffffff;
    border:1px solid #cbddea;
    border-radius:7px;
    padding:6px 6px !important;
    min-height:72px;
    overflow:visible !important;
}

    div[data-testid="stMetricLabel"] {
    font-size:9px !important;
    font-weight:800 !important;
    color:#20384f !important;
    white-space:nowrap !important;
    overflow:visible !important;
    text-overflow:clip !important;
    line-height:1.1 !important;
}
div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] > div,
div[data-testid="stMetricLabel"] p {
    overflow:visible !important;
    text-overflow:clip !important;
    white-space:nowrap !important;
    max-width:none !important;
}

div[data-testid="stMetricLabel"] p {
    margin:0 !important;
    padding:0 !important;
    font-size:8px !important;
    line-height:1.1 !important;
}
    div[data-testid="stMetricValue"] {
        color:#123f77 !important;
        font-size:24px !important;
        font-weight:900 !important;
    }

    .module-card {
        background:#ffffff;
        border:1px solid #d3e0ea;
        border-radius:7px;
        padding:7px;
        margin-bottom:8px;
        box-shadow:0 1px 4px rgba(20,65,95,.06);
    }

    .module-title {
        color:#073f78;
        font-size:12px;
        font-weight:900;
        margin-bottom:6px;
    }

    .section-bar {
        background:#07518b;
        color:#ffffff;
        border-radius:4px;
        padding:6px 8px;
        font-size:10px;
        font-weight:900;
        margin:4px 0 6px 0;
    }

    .live-bar {
        background:#ffffff;
        border:1px solid #cbddea;
        border-radius:4px;
        padding:5px 8px;
        color:#4f6678;
        font-size:10px;
        margin-bottom:6px;
    }

    .footer {
        text-align:center;
        color:#627689;
        background:#edf4f8;
        border-top:1px solid #cbdce7;
        padding:7px;
        font-size:10px;
        font-weight:800;
        margin-top:8px;
    }

    .small-note {
        font-size:9px;
        color:#6c7f8f;
    }

    .stDataFrame {
        border:1px solid #d5e0e8;
    }

    /* ============================================================
       AUDIT REGISTER - COMPACT LOOK
       ============================================================ */
    .audit-register-wrap {
        width:100%;
        max-height:180px;
        overflow-y:auto;
        overflow-x:hidden;
        border:1px solid #d5e0e8;
        border-radius:4px;
        background:#ffffff;
    }

    .audit-register-table {
        width:100%;
        border-collapse:collapse;
        table-layout:fixed;
        font-size:10px;
        color:#173f70;
    }

    .audit-register-table th {
        position:sticky;
        top:0;
        z-index:2;
        background:#f3f7fa;
        color:#627689;
        font-weight:800;
        text-align:left;
        padding:7px 8px;
        border-bottom:1px solid #d5e0e8;
    }

    .audit-register-table td {
        padding:7px 8px;
        border-bottom:1px solid #e1e8ee;
        white-space:nowrap;
        overflow:hidden;
        text-overflow:ellipsis;
    }

    .audit-register-table th:nth-child(1), .audit-register-table td:nth-child(1) { width:8%; }
    .audit-register-table th:nth-child(2), .audit-register-table td:nth-child(2) { width:24%; }
    .audit-register-table th:nth-child(3), .audit-register-table td:nth-child(3) { width:18%; }
    .audit-register-table th:nth-child(4), .audit-register-table td:nth-child(4) { width:17%; }
    .audit-register-table th:nth-child(5), .audit-register-table td:nth-child(5) { width:33%; }

    .audit-register-table a {
        color:#0067c5 !important;
        font-weight:700;
        text-decoration:none;
    }

    .audit-register-table a:hover {
        text-decoration:underline;
    }


    /* ========================================================
       REDUCE SPACE BETWEEN HEADER AND REFRESH BUTTON
       ======================================================== */

    div[data-testid="stButton"] {
        margin-top:-35px !important;
        margin-bottom:0px !important;
    }


/* ============================================================
   MATCH CLICKABLE MODULE HEADINGS WITH NORMAL MODULE HEADING
   ============================================================ */
[data-testid="stPageLink"] {
    margin-bottom:6px !important;
}

[data-testid="stPageLink"],
[data-testid="stPageLink"] a,
[data-testid="stPageLink"] a *,
[data-testid="stPageLink"] p,
[data-testid="stPageLink"] span,
[data-testid="stPageLink"] div {
    color:#073f78 !important;
    font-size:12px !important;
    font-weight:900 !important;
    text-decoration:none !important;
}

[data-testid="stPageLink"] a:hover,
[data-testid="stPageLink"] a:hover * {
    color:#073f78 !important;
    text-decoration:none !important;
}

</style>
    """,
    unsafe_allow_html=True,
)

# BASE DIRECTORY
# ============================================================

BASE_DIR = Path(__file__).resolve().parent


# ============================================================
# IMAGE TO BASE64
# ============================================================

def image_to_base64(file_path):
    file_path = Path(file_path)

    if not file_path.exists():
        return ""

    try:

        with open(file_path, "rb") as file:

            return base64.b64encode(
                file.read()
            ).decode("utf-8")

    except Exception:

        return ""

    # ============================================================


# COMPANY LOGO
# ============================================================

logo_path = BASE_DIR / "jsw_jfe_logo.jpg"

logo_base64 = image_to_base64(logo_path)

# ============================================================
# FILE CHECK
# ============================================================

if not logo_base64:
    st.error(
        "jsw_jfe_logo.jpg not found. "
        "Keep jsw_jfe_logo.jpg in the same folder as this Python file."
    )

# ============================================================
# DATE AND TIME
# ============================================================

now = datetime.now(ZoneInfo("Asia/Kolkata"))

current_date = now.strftime(
    "%d %b %Y"
).upper()

current_time = now.strftime(
    "%I:%M %p"
)

# ============================================================
# HEADER HTML
# ============================================================

header_html = """ 

<!DOCTYPE html> 

<html> 

<head> 

<meta charset="UTF-8"> 

<style> 


/* ============================================================ 
   MAIN HEADER 
   ============================================================ */ 

.psm-header {
    position: relative;
    width: calc(100% + 20px);
    margin-left: -10px;
    margin-right: -10px;
    height: 90px; 

    overflow: hidden; 

    background: 
        linear-gradient( 
            90deg, 
            #031d34 0%, 
            #052b49 42%, 
            #07385c 74%, 
            #052b49 100% 
        ); 

    border-radius: 7px; 

    box-shadow: 
        0 3px 9px 
        rgba(0,0,0,0.18); 

} 


/* ============================================================ 
   LEFT LOGO AREA 
   ============================================================ */ 

.psm-left { 

    position: absolute; 

    left: 0; 

    top: 0; 

    width: 100%; 

    height: 95px; 

    display: flex; 

    align-items: center; 

    padding-left: 4px; 

    box-sizing: border-box; 

    z-index: 20; 

    pointer-events: none; 

} 


/* ============================================================ 
   LOGO PANEL 
   ONLY VERTICAL POSITION CHANGED 
   ============================================================ */ 

.logo-panel { 

    width: 195px; 

    height: 68px; 

    background: #ffffff; 

    border-radius: 5px; 

    padding: 4px; 

    display: flex; 

    align-items: center; 

    justify-content: center; 

    flex-shrink: 0; 

    box-sizing: border-box; 

    box-shadow: 
        0 3px 9px 
        rgba(0,0,0,0.20); 

    position: relative; 

    top: -6px; 

    left: 6px; 

} 


/* ============================================================ 
   COMPANY LOGO 
   ============================================================ */ 

.company-logo { 

    width: 100%; 

    height: 100%; 

    object-fit: contain; 

    object-position: center; 

    display: block; 

} 


/* ============================================================ 
   LEFT VERTICAL DIVIDER 
   ============================================================ */ 

.vertical-line { 

    width: 2px; 

    height: 83px; 

    background: 
        rgba(255,255,255,0.65); 

    margin-left: 18px; 

    margin-right: 20px; 

    flex-shrink: 0; 

} 


/* ============================================================ 
   CENTER TITLE AREA 
   ============================================================ */ 

.title-area { 

    position: absolute; 

    left: 50%; 

    top: 0; 

    height: 95px; 

    display: flex; 

    flex-direction: column; 

    justify-content: center; 

    align-items: center; 

    text-align: center; 

    min-width: max-content; 

    box-sizing: border-box; 

    transform: translateX(-50%); 

} 


/* ============================================================ 
   MAIN TITLE 
   ============================================================ */ 

.main-title { 

    color: #ffffff; 

    font-family: 
        "Arial Narrow", 
        "Roboto Condensed", 
        Arial, 
        sans-serif; 

    font-size: 27px; 

    font-weight: 900; 

    line-height: 1; 

    letter-spacing: 0.3px; 

    white-space: nowrap; 

    margin: 0; 

    padding: 0; 

} 


/* ============================================================ 
   ORANGE TITLE PART 
   ============================================================ */ 

.main-title-orange { 

    color: #f28c00; 

} 


/* ============================================================ 
   SUBTITLE 
   ============================================================ */ 

.subtitle { 

    color: #ffffff; 

    font-family: 
        Arial, 
        sans-serif; 

    font-size: 12px; 

    font-weight: 400; 

    letter-spacing: 3.6px; 

    margin-top: 8px; 

    line-height: 1; 

    white-space: nowrap; 

} 

/* ============================================================ 
   SUB-SUBTITLE / TAGLINE 
   ============================================================ */ 

.tagline { 

    color: 
        rgba(255,255,255,0.82); 

    font-family: 
        Arial, 
        sans-serif; 

    font-size: 7px; 

    font-weight: 500; 

    letter-spacing: 2.2px; 

    margin-top: 6px; 

    line-height: 1; 

    white-space: nowrap; 

} 


/* ============================================================ 
   RIGHT DATE / TIME AREA 
   ============================================================ */ 

.psm-right { 

    position: absolute; 

    right: 16px; 

    top: 6px; 

    width: 15%; 

    height: 95px; 

    display: flex; 

    flex-direction: column; 

    justify-content: center; 

    align-items: flex-end; 

    text-align: right; 

    color: #ffffff; 

    z-index: 30; 

    padding-left: 18px; 

    box-sizing: border-box; 

} 


/* ============================================================ 
   RIGHT VERTICAL DIVIDER 
   ============================================================ */ 

.psm-right::before { 

    content: ""; 

    position: absolute; 

    left: 0; 

    top: 6px; 

    width: 2px; 

    height: 83px; 

    background: 
        rgba(255,255,255,0.65); 

} 


/* ============================================================ 
   DATE 
   ============================================================ */ 

.date { 

    color: 
        rgba(255,255,255,0.95); 

    font-family: 
        Arial, 
        sans-serif; 

    font-size: 11px; 

    font-weight: 400; 

    letter-spacing: 0.7px; 

    line-height: 1; 

    margin: 0; 

    padding: 0; 

} 


/* ============================================================ 
   TIME 
   ============================================================ */ 

.time { 

    color: #ffffff; 

    font-family: 
        "Arial Narrow", 
        "Roboto Condensed", 
        Arial, 
        sans-serif; 

    font-size: 22px; 

    font-weight: 800; 

    margin-top: 4px; 

    line-height: 1; 

    padding: 0; 

} 


/* ============================================================ 
   RIGHT HORIZONTAL LINE 
   ============================================================ */ 

.right-line { 

    width: 80px; 

    height: 2px; 

    background: 
        rgba(255,255,255,0.75); 

    margin-top: 7px; 

    flex-shrink: 0; 

} 


/* ============================================================ 
   ORANGE BOTTOM BAR 
   ============================================================ */ 

.orange-bar { 

    position: absolute; 

    left: 0; 

    bottom: 0; 

    width: 100%; 

    height: 4px; 

    background: #f28c00; 

    z-index: 50; 

} 


</style> 

</head> 


<body> 


<!-- ============================================================ 
     MAIN HEADER 
     ============================================================ --> 

<div class="psm-header"> 


    <!-- ======================================================== 
         LEFT LOGO AREA 
         ======================================================== --> 

    <div class="psm-left"> 


        <!-- ==================================================== 
             LOGO 
             ==================================================== --> 

        <div class="logo-panel"> 

            <img 
                class="company-logo" 
                src="data:image/jpeg;base64,LOGO_IMAGE_BASE64" 
                alt="JSW JFE Steel Limited" 
            > 

        </div> 


        <!-- ==================================================== 
             LEFT VERTICAL LINE 
             ==================================================== --> 

        <div class="vertical-line"></div> 


        <!-- ==================================================== 
             CENTER TITLE GROUP 
             ==================================================== --> 

        <div class="title-area"> 


            <!-- MAIN TITLE --> 

            <div class="main-title"> 

                APEX COMMITTEE

                <span class="main-title-orange"></span> 

            </div> 


            <!-- SUBTITLE --> 

            <div class="subtitle"> 

                PSM DIGITAL DASHBOARD 

            </div> 


            <!-- SUB-SUBTITLE --> 

            <div class="tagline"> 

                PEOPLE 
                &nbsp; | &nbsp; 
                PROCESS 
                &nbsp; | &nbsp; 
                RISK 
                &nbsp; | &nbsp; 
                COMPLIANCE 

            </div> 


        </div> 


    </div> 


    <!-- ======================================================== 
         RIGHT DATE / TIME 
         ======================================================== --> 

    <div class="psm-right"> 


        <div class="date"> 

            CURRENT_DATE_VALUE 

        </div> 


        <div class="time"> 

            CURRENT_TIME_VALUE 

        </div> 


        <div class="right-line"></div> 


    </div> 


    <!-- ======================================================== 
         ORANGE BOTTOM BAR 
         ======================================================== --> 

    <div class="orange-bar"></div> 


</div> 


</body> 

</html> 

"""

# ============================================================
# INSERT LOGO
# ============================================================

header_html = header_html.replace(
    "LOGO_IMAGE_BASE64",
    logo_base64
)

# ============================================================
# INSERT DATE
# ============================================================

header_html = header_html.replace(
    "CURRENT_DATE_VALUE",
    current_date
)

# ============================================================
# INSERT TIME
# ============================================================

header_html = header_html.replace(
    "CURRENT_TIME_VALUE",
    current_time
)

# ============================================================
# DISPLAY HEADER
# ============================================================

components.html(
    header_html,
    height=114,
    scrolling=False
)

st.markdown(
    "<div style='height:3px;'></div>",
    unsafe_allow_html=True
)
# ============================================================
# MOVE DEPARTMENT SECTION UP
# ============================================================

st.markdown("""
<style>

/* Move ONLY the department selector upward.
   Do NOT move or resize the header. */
div[data-testid="stSelectbox"] {
    margin-top: -10px !important;
    position: relative;
    top: -10px !important;
    margin-bottom: 0px !important;
}

/* Keep department label close to selector */
div[data-testid="stSelectbox"] label {
    margin-top: 0px !important;
    padding-top: 0px !important;
}

/* Remove extra spacing inside selector */
div[data-testid="stSelectbox"] > div {
    margin-top: 0px !important;
}

</style>
""", unsafe_allow_html=True)
# HELPERS
# ============================================================
def norm(value):
    """Normalize text for safe column/department matching."""
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def find_col(df, candidates):
    """Find a column using exact normalized match, then partial match."""
    if df is None or df.empty:
        return None

    normalized = {norm(c): c for c in df.columns}

    for candidate in candidates:
        key = norm(candidate)
        if key in normalized:
            return normalized[key]

    for column in df.columns:
        ckey = norm(column)
        for candidate in candidates:
            nkey = norm(candidate)
            if nkey in ckey or ckey in nkey:
                return column

    return None


def clean_dataframe(df):
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    out.columns = [
        str(c).strip().replace("\n", " ").replace("\r", " ")
        for c in out.columns
    ]

    out = out.dropna(how="all").copy()

    for c in out.columns:
        if out[c].dtype == "object":
            out[c] = out[c].astype(str).str.strip()

    return out


# ============================================================
# GLOBAL DEPARTMENT FILTER
# ============================================================

def filter_selected_department(df, selected_department):
    df = clean_dataframe(df)

    if df.empty:
        return df

    # ALL DEPARTMENTS = no filtering
    if selected_department == "All Departments":
        return df.copy()

    department_col = find_col(
        df,
        [
            "Department",
            "Departments",
            "Dept",
            "Department Name",
            "Department_Name",
            "Dept Name",
            "Dept_Name",
        ],
    )

    # If department column does not exist,
    # return empty for an individual department.
    if department_col is None:
        return pd.DataFrame(columns=df.columns)

    department_values = (
        df[department_col]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Normalize both sides
    selected_norm = norm(selected_department)

    data_norm = department_values.map(norm)

    # Normal exact match
    mask = data_norm == selected_norm

    # Additional handling for common department names
    if selected_norm == "blastfurnace":
        mask = department_values.str.contains(
            r"blast\s*[-_/ ]*\s*furnace",
            case=False,
            regex=True,
            na=False,
        )

    elif selected_norm == "cokeoven":
        mask = department_values.str.contains(
            r"coke\s*[-_/ ]*oven",
            case=False,
            regex=True,
            na=False,
        )


    elif selected_norm == "sms1":
        mask = department_values.str.contains(
            r"sms\s*[-_/ ]*1",
            case=False,
            regex=True,
            na=False,
        )

    elif selected_norm == "sms2":
        mask = department_values.str.contains(
            r"sms\s*[-_/ ]*2",
            case=False,
            regex=True,
            na=False,
        )

    elif selected_norm == "centralutility":
        mask = department_values.str.contains(
            r"central\s*[-_/ ]*utility",
            case=False,
            regex=True,
            na=False,
        )

    elif selected_norm == "tubeMill".lower():
        mask = department_values.str.contains(
            r"tube\s*[-_/ ]*mill",
            case=False,
            regex=True,
            na=False,
        )

    elif selected_norm == "pelletbeneficiation":
        mask = department_values.str.contains(
            r"pellet.*beneficiation|beneficiation.*pellet",
            case=False,
            regex=True,
            na=False,
        )

    return df.loc[mask].copy()


def load_csv_from_url(url):
    response = requests.get(
        url,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    response.raise_for_status()

    # Google export is normally UTF-8 CSV.
    # Use StringIO so pandas gets a text stream.
    return pd.read_csv(io.StringIO(response.content.decode("utf-8-sig")))


@st.cache_data(ttl=300, show_spinner=False)
def load_google_sheet(gid):
    """
    Load ONE exact Google Sheet tab by GID.

    This avoids the previous problem where the code used sheet
    names and could end up reading the wrong tab.
    """
    if not gid:
        return pd.DataFrame()

    export_url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{SPREADSHEET_ID}/export?format=csv&gid={gid}"
    )

    try:
        df = load_csv_from_url(export_url)
        return clean_dataframe(df)
    except Exception:
        # Fallback to Google visualization endpoint.
        gviz_url = (
            f"https://docs.google.com/spreadsheets/d/"
            f"{SPREADSHEET_ID}/gviz/tq?"
            f"tqx=out:csv&gid={gid}"
        )

        try:
            df = load_csv_from_url(gviz_url)
            return clean_dataframe(df)
        except Exception:
            return pd.DataFrame()


@st.cache_data(ttl=300, show_spinner=False)
def load_interlock_sheet():
    """
    Find and load the real Interlock tab from the Google workbook.

    The Interlock tab is identified by its actual register headers rather
    than a hard-coded GID. This prevents the dashboard from accidentally
    reading another tab when the GID is incorrect.
    """
    xlsx_url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{SPREADSHEET_ID}/export?format=xlsx"
    )

    try:
        response = requests.get(
            xlsx_url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()

        workbook = load_workbook(
            filename=io.BytesIO(response.content),
            data_only=True,
            read_only=True,
        )

        required_headers = {
            "sno",
            "department",
            "interlockdescription",
            "datebypassed",
            "presentstatusactionrequired",
        }

        for worksheet in workbook.worksheets:
            rows = worksheet.iter_rows(values_only=True)

            # Look through the first 10 rows for the register header.
            header_found = None
            buffered = []
            for row_number, row in enumerate(rows):
                buffered.append(row)
                if row_number >= 9:
                    break

                normalized_headers = {
                    re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())
                    for value in row
                    if value is not None
                }

                if required_headers.issubset(normalized_headers):
                    header_found = row_number
                    break

            if header_found is None:
                continue

            all_rows = list(buffered)
            all_rows.extend(list(rows))

            headers = list(all_rows[header_found])
            data_rows = all_rows[header_found + 1:]

            # Remove completely blank columns from the header.
            valid_columns = [
                i for i, value in enumerate(headers)
                if value is not None and str(value).strip() != ""
            ]

            if not valid_columns:
                continue

            clean_headers = [str(headers[i]).strip() for i in valid_columns]
            records = []

            for row in data_rows:
                values = [
                    row[i] if i < len(row) else None
                    for i in valid_columns
                ]
                if any(
                    value is not None and str(value).strip() != ""
                    for value in values
                ):
                    records.append(values)

            return clean_dataframe(
                pd.DataFrame(records, columns=clean_headers)
            )

    except Exception:
        return pd.DataFrame()

    return pd.DataFrame()


class _AuditLinkParser(HTMLParser):
    """Extract cell text and real hyperlinks from Google Sheets GViz HTML."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self._row = None
        self._cell_open = False
        self._cell_href = ""
        self._cell_text = []
        self._in_table = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        tag = tag.lower()

        if tag == "table":
            self._in_table = True
        elif self._in_table and tag == "tr":
            self._row = []
        elif self._in_table and tag in ("td", "th") and self._row is not None:
            self._cell_open = True
            self._cell_href = ""
            self._cell_text = []
        elif self._in_table and tag == "a" and self._cell_open:
            self._cell_href = attrs.get("href", "") or ""

    def handle_data(self, data):
        if self._cell_open:
            self._cell_text.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()

        if tag in ("td", "th") and self._cell_open:
            self._row.append({
                "text": " ".join(self._cell_text).strip(),
                "href": self._cell_href.strip(),
            })
            self._cell_open = False
            self._cell_href = ""
            self._cell_text = []
        elif tag == "tr" and self._row is not None:
            self.rows.append(self._row)
            self._row = None
        elif tag == "table":
            self._in_table = False


def load_audit_with_links(gid):
    """Load Audit tab and recover the live Audit Report hyperlinks.

    The Google Sheet uses rich-text hyperlinks in the Audit Report column.
    We first try XLSX hyperlinks, then GViz HTML, and finally create a
    row-specific Google Sheet link so a report is never incorrectly shown
    as 'Not attached' when the report name exists.
    """
    df = load_google_sheet(gid)
    if df.empty or not gid:
        return df

    df = clean_dataframe(df).copy()
    url_values = [""] * len(df)

    # Identify the actual Audit Report column from the loaded sheet.
    audit_report_col = find_col(
        df,
        ["Audit Report", "Audit Report Link", "Compliance Report", "Report"],
    )

    # ------------------------------------------------------------
    # METHOD 1: XLSX cell hyperlinks
    # ------------------------------------------------------------
    xlsx_url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{SPREADSHEET_ID}/export?format=xlsx&gid={gid}"
    )

    try:
        response = requests.get(
            xlsx_url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()

        workbook = load_workbook(
            filename=io.BytesIO(response.content),
            data_only=False,
            read_only=False,
        )
        ws = workbook.active

        header_row = None
        report_col_num = None

        for row in ws.iter_rows():
            for cell in row:
                value = norm(cell.value)
                if value in {
                    "auditreport",
                    "auditreportlink",
                    "compliancereport",
                    "compliancereportlink",
                    "report",
                }:
                    header_row = cell.row
                    report_col_num = cell.column
                    break
            if report_col_num is not None:
                break

        if report_col_num is not None:
            for row_no in range((header_row or 1) + 1, ws.max_row + 1):
                cell = ws.cell(row=row_no, column=report_col_num)
                url = ""

                if cell.hyperlink:
                    try:
                        url = str(cell.hyperlink.target or "").strip()
                    except Exception:
                        url = ""

                if not url and isinstance(cell.value, str):
                    match = re.search(
                        r'HYPERLINK\s*\(\s*["\'](https?://[^"\']+)["\']',
                        cell.value,
                        flags=re.IGNORECASE,
                    )
                    if match:
                        url = match.group(1).strip()

                idx = row_no - (header_row or 1) - 1
                if 0 <= idx < len(url_values) and url:
                    url_values[idx] = url

        workbook.close()
    except Exception:
        pass

    # ------------------------------------------------------------
    # METHOD 2: GViz HTML - preserves rich-text hyperlinks
    # ------------------------------------------------------------
    try:
        gviz_html_url = (
            f"https://docs.google.com/spreadsheets/d/"
            f"{SPREADSHEET_ID}/gviz/tq?"
            f"tqx=out:html&gid={gid}"
        )

        gviz_response = requests.get(
            gviz_html_url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        gviz_response.raise_for_status()

        parser = _AuditLinkParser()
        parser.feed(gviz_response.text)

        if parser.rows and audit_report_col:
            report_index = list(df.columns).index(audit_report_col)
            source_rows = parser.rows[1:]  # first row is the header

            for i, parsed_row in enumerate(source_rows):
                if i >= len(url_values) or url_values[i]:
                    continue

                if report_index < len(parsed_row):
                    href = parsed_row[report_index].get("href", "").strip()
                    if href:
                        url_values[i] = href
    except Exception:
        pass

    # ------------------------------------------------------------
    # METHOD 3: if the rich-text URL cannot be exposed by Google,
    # link directly to the corresponding Audit Report cell.
    # This keeps the report accessible instead of showing Not attached.
    # ------------------------------------------------------------
    if audit_report_col:
        for i in range(len(df)):
            if url_values[i]:
                continue

            report_name = str(df.iloc[i][audit_report_col]).strip()
            if report_name and report_name.lower() not in {"nan", "none"}:
                sheet_row = i + 2  # header is row 1
                url_values[i] = (
                    f"https://docs.google.com/spreadsheets/d/"
                    f"{SPREADSHEET_ID}/edit?gid={gid}"
                    f"&range=E{sheet_row}"
                )

    df["__COMPLIANCE_REPORT_URL"] = url_values
    return df



@st.cache_data(ttl=300, show_spinner=False)
def load_psm_ce_sheet():
    """
    Find and load the real PSM CE tab from the Google workbook.

    The PSM CE tab is identified from its actual headers so it does not
    depend on a possibly incorrect/hard-coded GID.
    """
    xlsx_url = (
        f"https://docs.google.com/spreadsheets/d/"
        f"{SPREADSHEET_ID}/export?format=xlsx"
    )

    try:
        response = requests.get(
            xlsx_url,
            timeout=30,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()

        workbook = load_workbook(
            filename=io.BytesIO(response.content),
            data_only=True,
            read_only=True,
        )

        required_headers = {
            "slno",
            "month",
            "department",
            "noofpsmcefailedbreakdown",
            "complianceofpsmcemo–mechanical–generated",
            "complianceofpsmcemo–mechanical–completed",
            "complianceofpsmcemo–e&i–generated",
            "complianceofpsmcemo–e&i–completed",
        }

        def normalized_header(value):
            text = str(value).strip().lower()
            text = text.replace("–", "-").replace("—", "-")
            text = text.replace("&", "and")
            return re.sub(r"[^a-z0-9]+", "", text)

        for worksheet in workbook.worksheets:
            rows = worksheet.iter_rows(values_only=True)
            buffered = []
            header_found = None

            for row_number, row in enumerate(rows):
                buffered.append(row)
                if row_number >= 9:
                    break

                normalized_headers = {
                    normalized_header(value)
                    for value in row
                    if value is not None
                }

                # Use the distinctive PSM CE headers.  The exact wording
                # can vary slightly in punctuation, so use key fragments.
                has_slno = "slno" in normalized_headers
                has_month = "month" in normalized_headers
                has_department = "department" in normalized_headers
                has_failed = any(
                    "noofpsmcefailedbreakdown" in h
                    for h in normalized_headers
                )
                has_mech_generated = any(
                    "complianceofpsmcemo" in h
                    and "mechanical" in h
                    and "generated" in h
                    for h in normalized_headers
                )
                has_mech_completed = any(
                    "complianceofpsmcemo" in h
                    and "mechanical" in h
                    and "completed" in h
                    for h in normalized_headers
                )
                has_ei_generated = any(
                    "complianceofpsmcemo" in h
                    and ("ei" in h or "eandl" in h or "eandi" in h)
                    and "generated" in h
                    for h in normalized_headers
                )
                has_ei_completed = any(
                    "complianceofpsmcemo" in h
                    and ("ei" in h or "eandl" in h or "eandi" in h)
                    and "completed" in h
                    for h in normalized_headers
                )

                if (
                    has_slno
                    and has_month
                    and has_department
                    and has_failed
                    and has_mech_generated
                    and has_mech_completed
                    and has_ei_generated
                    and has_ei_completed
                ):
                    header_found = row_number
                    break

            if header_found is None:
                continue

            all_rows = list(buffered)
            all_rows.extend(list(rows))

            headers = list(all_rows[header_found])
            valid_columns = [
                i for i, value in enumerate(headers)
                if value is not None and str(value).strip() != ""
            ]

            if not valid_columns:
                continue

            clean_headers = [
                str(headers[i]).strip()
                for i in valid_columns
            ]
            records = []

            for row in all_rows[header_found + 1:]:
                values = [
                    row[i] if i < len(row) else None
                    for i in valid_columns
                ]
                if any(
                    value is not None and str(value).strip() != ""
                    for value in values
                ):
                    records.append(values)

            return clean_dataframe(
                pd.DataFrame(records, columns=clean_headers)
            )

    except Exception:
        return pd.DataFrame()

    return pd.DataFrame()

def load_module(name):
    """Load the complete module data for all departments."""
    return load_google_sheet(SHEETS.get(name))


def status_counts(df, status_candidates=None):
    result = {
        "total": 0,
        "completed": 0,
        "ongoing": 0,
        "pending": 0,
        "overdue": 0,
        "open": 0,
        "closed": 0,
    }

    if df is None or df.empty:
        return result

    result["total"] = len(df)

    if status_candidates is None:
        status_candidates = [
            "Status",
            "Current Status",
            "Action Status",
            "Completion Status",
            "Investigation Status",
            "Recommendation Status",
        ]

    status_col = find_col(df, status_candidates)

    if status_col is None:
        return result

    s = (
        df[status_col]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    result["completed"] = int(
        s.str.contains(r"\bcompleted?\b|\bcomplete\b", regex=True).sum()
    )

    result["ongoing"] = int(
        s.str.contains(r"ongoing|in progress|in-progress", regex=True).sum()
    )

    result["pending"] = int(
        s.str.contains(r"pending", regex=True).sum()
    )

    result["overdue"] = int(
        s.str.contains(r"overdue", regex=True).sum()
    )

    result["open"] = int(
        s.str.fullmatch(r"open", case=False, na=False).sum()
    )

    result["closed"] = int(
        s.str.fullmatch(r"closed", case=False, na=False).sum()
    )

    return result


def make_register(df, id_names, description_names, status_names):
    if df is None or df.empty:
        return pd.DataFrame()

    id_col = find_col(df, id_names)
    desc_col = find_col(df, description_names)
    status_col = find_col(df, status_names)

    result = pd.DataFrame(index=df.index)

    # -----------------------------
    # ID / NUMBER
    # -----------------------------
    if id_col:
        result["No."] = (
            df[id_col]
            .fillna("")
            .astype(str)
            .str.strip()
        )
    else:
        result["No."] = [
            f"{i + 1:03d}" for i in range(len(df))
        ]

    # -----------------------------
    # DESCRIPTION
    # -----------------------------
    if desc_col:
        result["Description"] = (
            df[desc_col]
            .fillna("-")
            .astype(str)
            .str.strip()
        )
    else:
        result["Description"] = "-"

    # -----------------------------
    # STATUS
    # -----------------------------
    if status_col:
        result["Status"] = (
            df[status_col]
            .fillna("-")
            .astype(str)
            .str.strip()
        )
    else:
        result["Status"] = "-"

    return result.reset_index(drop=True)


# ============================================================
# STATUS COLOUR
# ============================================================

def status_style(value):
    value = str(value).strip().lower()

    if value in ["completed", "complete", "closed"]:
        return "color: #008000; font-weight: 800;"

    elif value in ["ongoing", "in progress", "in-progress", "pending"]:
        return "color: #e67e00; font-weight: 800;"

    elif value in ["overdue", "open"]:
        return "color: #d71920; font-weight: 800;"

    else:
        return "color: #333333;"


# ============================================================
# REGISTER DISPLAY
# ============================================================

def show_register(title, df, id_names, description_names, status_names):
    st.markdown(
        f'<div class="section-bar">{title}</div>',
        unsafe_allow_html=True,
    )

    register_df = make_register(
        df,
        id_names,
        description_names,
        status_names,
    )

    if register_df.empty:

        st.info("No records found.")

    else:

        # Apply colour ONLY to Status column
        styled_df = (
            register_df.style
            .map(
                status_style,
                subset=["Status"]
            )
        )

        st.dataframe(
            styled_df,
            use_container_width=True,
            hide_index=True,
            height=260,
        )


def make_moc_register(df):
    """Build the compact MOC register: MOC No., Description, Type, Status, Remarks."""
    if df is None or df.empty:
        return pd.DataFrame()

    moc_no_col = find_col(
        df,
        [
            "MOC No",
            "MOC No.",
            "MOC Number",
            "MOC ID",
            "Request No",
            "Request ID",
            "Sr No",
            "Sr. No",
            "Serial No",
            "ID",
        ],
    )

    desc_col = find_col(
        df,
        [
            "Description of Change",
            "Description of the Change",
            "MOC Description",
            "Change Description",
            "Description",
        ],
    )

    type_col = find_col(
        df,
        [
            "Change Type (Permanent/Temporary/Emergency)",
            "Change Type (Permanent / Temporary / Emergency)",
            "Change Type",
            "MOC Change Type",
            "Type of Change",
            "Type",
        ],
    )

    status_col = find_col(
        df,
        [
            "Status (Open/Close)",
            "Status (Open / Close)",
            "Status",
            "Current Status",
            "MOC Status",
        ],
    )

    remarks_col = find_col(
        df,
        [
            "Remarks",
            "Remark",
            "Comments",
            "Comment",
        ],
    )

    result = pd.DataFrame(index=df.index)

    if moc_no_col:
        result["MOC No."] = (
            df[moc_no_col].fillna("").astype(str).str.strip()
        )
    else:
        result["MOC No."] = [
            f"{i + 1:03d}" for i in range(len(df))
        ]

    result["Description"] = (
        df[desc_col].fillna("-").astype(str).str.strip()
        if desc_col else "-"
    )

    result["Type"] = (
        df[type_col].fillna("-").astype(str).str.strip()
        if type_col else "-"
    )

    result["Status"] = (
        df[status_col].fillna("-").astype(str).str.strip()
        if status_col else "-"
    )

    result["Remarks"] = (
        df[remarks_col].fillna("-").astype(str).str.strip()
        if remarks_col else "-"
    )

    return result.reset_index(drop=True)


def show_moc_register(df):
    st.markdown(
        '<div class="section-bar">MOC REGISTER</div>',
        unsafe_allow_html=True,
    )

    register_df = make_moc_register(df)

    if register_df.empty:
        st.info("No MOC records found.")
        return

    styled_df = (
        register_df.style
        .map(
            status_style,
            subset=["Status"]
        )
    )

    st.dataframe(
        styled_df,
        use_container_width=True,
        hide_index=True,
        height=120,
        column_config={
            "MOC No.": st.column_config.TextColumn("MOC No.", width="small"),
            "Description": st.column_config.TextColumn("Description", width="small"),
            "Type": st.column_config.TextColumn("Type", width="small"),
            "Status": st.column_config.TextColumn("Status", width="small"),
            "Remarks": st.column_config.TextColumn("Remarks", width="small"),
        },
    )


import re
import io
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st

# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="APEX",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

SHEET_ID = "1--X0TT5Ts92EKAxrhV-fQgqeTHBX3rDVc1Egg74MewM"

CARD_HEIGHT = 88
CARD_GAP = 14
OUTER_PADDING = 14


# ============================================================
# 2. GOOGLE SHEETS CONNECTION
# ============================================================

@st.cache_data(ttl=10, show_spinner=False)
def load_sheet(sheet_name, header=0):
    url = (
        f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
        f"/gviz/tq?tqx=out:csv&sheet={quote(sheet_name)}"
    )

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    content = response.text.lstrip().lower()

    if content.startswith("<!doctype html") or content.startswith("<html"):
        raise ValueError(
            f"Google Sheets access error: {sheet_name}"
        )

    df = pd.read_csv(
        io.StringIO(response.text),
        header=header
    )

    return df.dropna(how="all").dropna(axis=1, how="all")


# ============================================================
# 3. COMMON DATA HELPERS
# ============================================================

def normalize(value):
    if pd.isna(value):
        return ""

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(value).strip().lower()
    ).strip()


def parse_number(value):
    if pd.isna(value):
        return None

    match = re.search(
        r"-?\d+(?:\.\d+)?",
        str(value).replace(",", "")
    )

    return float(match.group()) if match else None


def find_column(frame, aliases):
    normalized_columns = {
        column: normalize(column)
        for column in frame.columns
    }

    for alias in aliases:

        wanted = normalize(alias)

        for column, actual in normalized_columns.items():

            if actual == wanted:
                return column

    for alias in aliases:

        wanted = normalize(alias)

        for column, actual in normalized_columns.items():

            if wanted and wanted in actual:
                return column

    return None


# ============================================================
# 4. DYNAMIC LATEST JSAP AUDIT DATE AND SCORE EXTRACTION
# ============================================================

def parse_audit_date(value):
    """
    Supports:
    9-12th Feb 2026
    21-25th Sep 2026
    21 Sep 2026
    21/09/2026

    For date ranges, the ending date is used.
    """

    if pd.isna(value):
        return pd.NaT

    text = str(value).strip()

    if not text:
        return pd.NaT

        # Remove ordinal suffixes.
    text = re.sub(
        r"(\d+)(st|nd|rd|th)\b",
        r"\1",
        text,
        flags=re.IGNORECASE
    )

    # Identify date range.
    range_match = re.search(
        r"(\d{1,2})\s*[-–—](\d{1,2})"
        r"\s+([A-Za-z]+)\s+(\d{4})",
        text
    )

    if range_match:
        ending_day = range_match.group(2)
        month = range_match.group(3)
        year = range_match.group(4)

        return pd.to_datetime(
            f"{ending_day} {month} {year}",
            dayfirst=True,
            errors="coerce"
        )

        # Handle individual dates.
    return pd.to_datetime(
        text,
        dayfirst=True,
        errors="coerce"
    )


def extract_latest_jsap_scores(frame):
    empty_result = {
        "overall": None,
        "process_safety": None,
        "moc_score": None,
        "audit_date": None
    }

    if frame.empty:
        return empty_result

        # --------------------------------------------------------
    # IDENTIFY HEADER ROW AND COLUMN POSITIONS
    # --------------------------------------------------------

    required_headers = {
        "audit_date": "audit date",
        "overall": "unit overall score",
        "process_safety": "unit process safety score",
        "moc_score": "unit moc score"
    }

    header_row = None
    column_positions = {}

    for r in range(len(frame)):

        row_values = {
            c: normalize(frame.iat[r, c])
            for c in range(len(frame.columns))
        }

        positions = {}

        for key, expected_header in required_headers.items():

            for c, actual_header in row_values.items():

                if actual_header == expected_header:
                    positions[key] = c
                    break

        if len(positions) == len(required_headers):
            header_row = r
            column_positions = positions
            break

    if header_row is None:
        return empty_result

        # --------------------------------------------------------
    # FIND ALL VALID AUDIT RECORDS
    # --------------------------------------------------------

    audit_records = []

    for r in range(header_row + 1, len(frame)):

        raw_date = frame.iat[
            r,
            column_positions["audit_date"]
        ]

        parsed_date = parse_audit_date(raw_date)

        if pd.notna(parsed_date):
            audit_records.append({
                "date": parsed_date,
                "row": r,
                "original_date": str(raw_date)
            })

    if not audit_records:
        return empty_result

        # --------------------------------------------------------
    # SELECT THE LATEST AUDIT DATE
    # --------------------------------------------------------

    latest_record = max(
        audit_records,
        key=lambda record: (record["date"], record["row"])
    )

    latest_row = latest_record["row"]

    latest_date = latest_record["original_date"]

    # --------------------------------------------------------
    # EXTRACT ALL THREE SCORES FROM THE SAME ROW
    # --------------------------------------------------------

    overall = parse_number(
        frame.iat[
            latest_row,
            column_positions["overall"]
        ]
    )

    process_safety = parse_number(
        frame.iat[
            latest_row,
            column_positions["process_safety"]
        ]
    )

    moc_score = parse_number(
        frame.iat[
            latest_row,
            column_positions["moc_score"]
        ]
    )

    return {
        "overall": overall,
        "process_safety": process_safety,
        "moc_score": moc_score,
        "audit_date": latest_date
    }


# ============================================================
# 5. STATUS-BASED KPI CALCULATION
# ============================================================

def calculate_status(
        frame,
        status_aliases,
        completed_statuses,
        allowed_statuses=None
):
    if frame.empty:
        return None, 0, 0

    status_column = find_column(
        frame,
        status_aliases
    )

    if status_column is None:
        return None, 0, 0

    values = (
        frame[status_column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[values != ""].map(normalize)

    if allowed_statuses:
        allowed = [
            normalize(item)
            for item in allowed_statuses
        ]

        values = values[values.isin(allowed)]

    total = len(values)

    completed = int(
        values.isin(
            [normalize(item) for item in completed_statuses]
        ).sum()
    )

    if total == 0:
        return None, completed, total

    return completed / total * 100, completed, total


# ============================================================
# 6. JSAP AUDIT COMPLIANCE
# ============================================================

def calculate_jsap_audit(frame):
    if frame.empty:
        return None, 0, 0

    compliance_column = find_column(
        frame,
        [
            "Compliance",
            "Compliance Status",
            "Compliant",
            "Observation Compliance",
            "Compliance Result",
            "Compliance Check",
            "Is Compliant"
        ]
    )

    if compliance_column is None:

        for column in frame.columns:

            if "compliance" in normalize(column):
                compliance_column = column
                break

    if compliance_column is None:

        for column in frame.columns:

            values = (
                frame[column]
                .dropna()
                .astype(str)
                .map(normalize)
            )

            matches = values.isin(
                ["true", "false", "yes", "no", "1", "0"]
            )

            if int(matches.sum()) > 0:
                compliance_column = column
                break

    if compliance_column is None:
        return None, 0, 0

    values = (
        frame[compliance_column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[values != ""].map(normalize)

    true_values = {
        "true",
        "yes",
        "1",
        "compliant"
    }

    valid_values = {
        "true",
        "false",
        "yes",
        "no",
        "1",
        "0",
        "compliant",
        "non compliant"
    }

    valid = values[values.isin(valid_values)]

    total = len(valid)

    compliant = int(
        valid.isin(true_values).sum()
    )

    if total == 0:
        return None, 0, 0

    return compliant / total * 100, compliant, total


# ============================================================
# 7. INTERNAL AUDIT COMPLIANCE
# ============================================================

def calculate_internal_audit(frame):
    if frame.empty:
        return None, 0, 0

    audit_date_column = find_column(
        frame,
        ["Audit Date"]
    )

    compliance_report_column = find_column(
        frame,
        ["Compliance Report"]
    )

    if audit_date_column is None or compliance_report_column is None:
        return None, 0, 0

    audit_dates = (
        frame[audit_date_column]
        .astype(str)
        .str.strip()
    )

    audited_mask = (
            frame[audit_date_column].notna()
            & audit_dates.ne("")
            & ~audit_dates.str.lower().isin(
        ["nan", "none", "n/a"]
    )
    )

    audited_rows = frame[audited_mask]

    total_audited = len(audited_rows)

    reports = (
        audited_rows[compliance_report_column]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    submitted_mask = (
            reports.ne("")
            & ~reports.str.lower().isin(
        ["nan", "none", "n/a"]
    )
    )

    total_submitted = int(submitted_mask.sum())

    if total_audited == 0:
        return None, total_submitted, 0

    percentage = (
                         total_submitted / total_audited
                 ) * 100

    return percentage, total_submitted, total_audited


# ============================================================
# 8. PROCESS SAFETY INCIDENT COUNT
# ============================================================

def calculate_incidents(frame):
    if frame.empty:
        return None

    incident_column = find_column(
        frame,
        [
            "Incident ID",
            "Incident No",
            "Incident Number",
            "PSI ID",
            "Near Miss ID"
        ]
    )

    if incident_column is not None:
        values = (
            frame[incident_column]
            .dropna()
            .astype(str)
            .str.strip()
        )

        return int(
            values[values != ""].shape[0]
        )

    return int(len(frame.dropna(how="all")))


# ============================================================
# 9. LOAD DATA AND CALCULATE ALL TEN KPIs
# ============================================================

@st.cache_data(ttl=300, show_spinner=False)
def calculate_kpis():
    tab_names = [
        "JSAP",
        "JSAP Audit Compliance",
        "PT",
        "PHA",
        "MOC",
        "PSSR",
        "PSI",
        "Audit"
    ]

    sheets = {}

    for tab in tab_names:

        try:

            sheets[tab] = load_sheet(
                tab,
                header=None if tab == "JSAP" else 0
            )

        except Exception:

            sheets[tab] = pd.DataFrame()

            # --------------------------------------------------------
    # DYNAMIC LATEST JSAP AUDIT SCORES
    # --------------------------------------------------------

    latest_jsap = extract_latest_jsap_scores(
        sheets["JSAP"]
    )

    overall = latest_jsap["overall"]

    process_safety = latest_jsap["process_safety"]

    moc_score = latest_jsap["moc_score"]

    latest_audit_date = latest_jsap["audit_date"]

    # --------------------------------------------------------
    # JSAP AUDIT COMPLIANCE
    # --------------------------------------------------------

    jsap_audit = calculate_jsap_audit(
        sheets["JSAP Audit Compliance"]
    )

    # --------------------------------------------------------
    # PT COMPLETED
    # --------------------------------------------------------

    pt = calculate_status(
        sheets["PT"],
        ["Status", "Status (Ongoing/Completed)"],
        ["Completed"],
        ["Ongoing", "Completed"]
    )

    # --------------------------------------------------------
    # PHA COMPLETED
    # --------------------------------------------------------

    pha = calculate_status(
        sheets["PHA"],
        ["Status", "Status (Ongoing/Completed)"],
        ["Completed"],
        ["Ongoing", "Completed"]
    )

    # --------------------------------------------------------
    # MOC CLOSURE
    # --------------------------------------------------------

    moc = calculate_status(
        sheets["MOC"],
        ["Status"],
        ["Closed"]
    )

    # --------------------------------------------------------
    # PSSR COMPLETED
    # --------------------------------------------------------

    pssr = calculate_status(
        sheets["PSSR"],
        [
            "Overdue/Pending/Completed",
            "Status",
            "PSSR Status"
        ],
        ["Completed"]
    )

    # --------------------------------------------------------
    # PROCESS SAFETY INCIDENTS
    # --------------------------------------------------------

    psi = calculate_incidents(
        sheets["PSI"]
    )

    # --------------------------------------------------------
    # INTERNAL AUDIT COMPLIANCE
    # --------------------------------------------------------

    internal_audit = calculate_internal_audit(
        sheets["Audit"]
    )

    return {
        "overall": overall,
        "process_safety": process_safety,
        "moc_score": moc_score,
        "latest_audit_date": latest_audit_date,
        "jsap_audit": jsap_audit,
        "pt": pt,
        "pha": pha,
        "moc": moc,
        "pssr": pssr,
        "psi": psi,
        "internal_audit": internal_audit
    }


# ============================================================
# 10. DASHBOARD CSS
# ============================================================

css_rules = [

    ".stApp {background:#ffffff;color:#071b55;}",

    "[data-testid='stHeader'] {visibility:hidden;height:0;}",

    "[data-testid='stToolbar'] {visibility:hidden;height:0;}",

    "[data-testid='stDecoration'] {display:none;}",

    "[data-testid='stStatusWidget'] {visibility:hidden;}",

    "#MainMenu {visibility:hidden;}",

    "footer {visibility:hidden;}",

    ".block-container {"
    "max-width:1800px;"
    "padding-top:1rem;"
    "padding-bottom:1rem;"
    "}",

    # OUTER BORDER PADDING

    "[data-testid='stVerticalBlockBorderWrapper'] {"
    "padding:14px !important;"
    "box-sizing:border-box;"
    "}",

    # SECTION HEADING

    ".section-heading {"
    "background:linear-gradient(90deg,#c9e7ff,#a8d7fa);"
    "color:#071b55;"
    "font-size:21px;"
    "font-weight:900;"
    "padding:7px 14px;"
    "border-radius:7px;"
    "line-height:1.2;"
    "margin:0 0 14px 0;"
    "}",

    # KPI CARD DIMENSIONS

    ".kpi-card {"
    "width:100%;"
    "height:88px;"
    "min-height:88px;"
    "max-height:88px;"
    "box-sizing:border-box;"
    "border:1px solid #aab8ca;"
    "border-left:6px solid var(--accent);"
    "border-radius:11px;"
    "background:#ffffff;"
    "padding:10px 10px 8px 12px;"
    "margin:0;"
    "overflow:hidden;"
    "display:flex;"
    "flex-direction:column;"
    "justify-content:center;"
    "box-shadow:0 1px 2px rgba(0,0,0,.04);"
    "}",

    ".kpi-title {"
    "color:#071b55;"
    "font-size:13px;"
    "font-weight:850;"
    "line-height:1.15;"
    "white-space:normal;"
    "}",

    ".kpi-value {"
    "color:var(--accent);"
    "font-size:25px;"
    "font-weight:950;"
    "line-height:1.12;"
    "margin-top:2px;"
    "}",

    ".kpi-subtitle {"
    "color:#111827;"
    "font-size:10.5px;"
    "font-weight:600;"
    "line-height:1.15;"
    "white-space:normal;"
    "margin-top:2px;"
    "}",

    # HORIZONTAL GAP

    "div[data-testid='stHorizontalBlock'] {"
    "gap:14px !important;"
    "align-items:stretch;"
    "}",

    "div[data-testid='column'] {"
    "min-width:0 !important;"
    "}",

    # ROW GAP

    ".kpi-row-gap {"
    "display:block !important;"
    "height:14px !important;"
    "min-height:14px !important;"
    "max-height:14px !important;"
    "width:100% !important;"
    "margin:0 !important;"
    "padding:0 !important;"
    "line-height:0 !important;"
    "}",

    # BOTTOM GAP

    ".kpi-bottom-gap {"
    "display:block !important;"
    "height:14px !important;"
    "min-height:14px !important;"
    "max-height:14px !important;"
    "width:100% !important;"
    "margin:0 !important;"
    "padding:0 !important;"
    "line-height:0 !important;"
    "}",

    "[data-testid='stMarkdownContainer'] .kpi-row-gap,"
    "[data-testid='stMarkdownContainer'] .kpi-bottom-gap {"
    "flex:none !important;"
    "}",

    "@media(max-width:1000px) {"
    ".section-heading{font-size:18px;}"
    ".kpi-title{font-size:12px;}"
    ".kpi-value{font-size:22px;}"
    ".kpi-subtitle{font-size:10px;}"
    "}"

]

st.markdown(
    "<style>" + "\n".join(css_rules) + "</style>",
    unsafe_allow_html=True
)


# ============================================================
# 11. KPI CARD COMPONENT
# ============================================================

def kpi_card(title, value, subtitle, color):
    html = (
        f'<div class="kpi-card" style="--accent:{color};">'
        f'<div class="kpi-title">{title}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="kpi-subtitle">{subtitle}</div>'
        '</div>'
    )

    st.markdown(
        html,
        unsafe_allow_html=True
    )


def score_text(value):
    return f"{value:.1f}" if value is not None else "N/A"


def percentage_text(result):
    value = result[0]

    return f"{value:.1f}%" if value is not None else "N/A"


def count_text(value):
    return str(value) if value is not None else "N/A"


# ============================================================
# 12. EXECUTIVE PROCESS SAFETY SCORECARD
# ============================================================

try:

    kpi = calculate_kpis()

    with st.container(border=True):

        # ----------------------------------------------------
        # SECTION HEADING
        # ----------------------------------------------------

        st.markdown(
            '<div class="section-heading">'
            'EXECUTIVE PROCESS SAFETY SCORECARD'
            '</div>',
            unsafe_allow_html=True
        )

        # ====================================================
        # ROW 1: FIVE KPI CARDS
        # ====================================================

        row1 = st.columns(5, gap="small")

        # CARD 1

        with row1[0]:
            kpi_card(
                "JSAP Overall Score",
                score_text(kpi["overall"]),
                "Unit Overall Score",
                "#0875e8"
            )

            # CARD 2

        with row1[1]:
            kpi_card(
                "Process Safety Score",
                score_text(kpi["process_safety"]),
                "Unit Process Safety Score",
                "#159b25"
            )

            # CARD 3

        with row1[2]:
            kpi_card(
                "MOC Score",
                score_text(kpi["moc_score"]),
                "Unit MOC Score",
                "#ed1717"
            )

            # CARD 4

        with row1[3]:
            result = kpi["jsap_audit"]

            subtitle = (
                f"{result[1]} / {result[2]} Observations Compliant"
                if result[0] is not None
                else "Audit compliance data unavailable"
            )

            kpi_card(
                "JSAP Audit Compliance",
                percentage_text(result),
                subtitle,
                "#e7a600"
            )

            # CARD 5

        with row1[4]:
            result = kpi["pt"]

            subtitle = (
                f"{result[1]} / {result[2]} PT Documents Completed"
                if result[0] is not None
                else "PT status unavailable"
            )

            kpi_card(
                "PT Completed",
                percentage_text(result),
                subtitle,
                "#0097a7"
            )

            # ====================================================
        # 14 PX VERTICAL GAP BETWEEN ROWS
        # ====================================================

        st.markdown(
            '<div class="kpi-row-gap">&nbsp;</div>',
            unsafe_allow_html=True
        )

        # ====================================================
        # ROW 2: FIVE KPI CARDS
        # ====================================================

        row2 = st.columns(5, gap="small")

        # CARD 6

        with row2[0]:
            result = kpi["pha"]

            subtitle = (
                f"{result[1]} / {result[2]} PHA Studies Completed"
                if result[0] is not None
                else "PHA status unavailable"
            )

            kpi_card(
                "PHA Completed",
                percentage_text(result),
                subtitle,
                "#f08c00"
            )

            # CARD 7

        with row2[1]:
            result = kpi["moc"]

            subtitle = (
                f"{result[1]} / {result[2]} MOCs Closed"
                if result[0] is not None
                else "MOC status unavailable"
            )

            kpi_card(
                "MOC Closure",
                percentage_text(result),
                subtitle,
                "#00897b"
            )

            # CARD 8

        with row2[2]:
            result = kpi["pssr"]

            subtitle = (
                f"{result[1]} / {result[2]} PSSR Completed"
                if result[0] is not None
                else "PSSR status unavailable"
            )

            kpi_card(
                "PSSR Completed",
                percentage_text(result),
                subtitle,
                "#6f42c1"
            )

            # CARD 9

        with row2[3]:
            kpi_card(
                "Process Safety Incidents",
                count_text(kpi["psi"]),
                "Total incident records",
                "#d63384"
            )

            # CARD 10

        with row2[4]:
            result = kpi["internal_audit"]

            subtitle = (
                f"{result[1]} / {result[2]} Departments Submitted"
                if result[0] is not None
                else "Audit submission data unavailable"
            )

            kpi_card(
                "Internal Audit Compliance",
                percentage_text(result),
                subtitle,
                "#a000a8"
            )

            # ====================================================
        # 14 PX BOTTOM GAP INSIDE OUTER BORDER
        # ====================================================

        st.markdown(
            '<div class="kpi-bottom-gap">&nbsp;</div>',
            unsafe_allow_html=True
        )


except Exception as error:

    st.error(
        "Dashboard error: " + str(error)
    )

# ============================================================
# SECTION 2 : MANAGEMENT ATTENTION
# Uses Section 1's existing load_sheet() function
# ============================================================

import streamlit as st
import pandas as pd
import re
import html


# ============================================================
# 1. DATA LOADING
# ============================================================

def ma_load_sheet_options(sheet_names):
    errors = []

    for sheet_name in sheet_names:

        try:
            df = load_sheet(sheet_name, header=0)

            if df is not None:

                if not df.empty:
                    return df.dropna(how="all")

                return df

        except Exception as error:

            errors.append(
                f"{sheet_name}: {str(error)}"
            )

    st.error(
        "Management Attention: Unable to load Google Sheets data.\n\n"
        + "\n".join(errors)
    )

    return pd.DataFrame()


# ============================================================
# 2. COLUMN IDENTIFICATION
# ============================================================

def ma_normalize(value):
    if value is None:
        return ""

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(value).strip().lower()
    ).strip()


def ma_find_column(df, aliases):
    if df is None or df.empty:
        return None

    columns = {
        col: ma_normalize(col)
        for col in df.columns
    }

    for alias in aliases:

        target = ma_normalize(alias)

        for col, actual in columns.items():

            if actual == target:
                return col

    for alias in aliases:

        target = ma_normalize(alias)

        for col, actual in columns.items():

            if target and target in actual:
                return col

    return None


def ma_get_value(row, column):
    if column is None:
        return ""

    value = row[column]

    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    value = str(value).strip()

    if value.lower() in [
        "nan", "none", "nat", "n/a"
    ]:
        return ""

    return value


def ma_is_blank(value):
    return ma_normalize(value) in [
        "", "nan", "none", "nat", "n a"
    ]


# ============================================================
# 3. STATUS FILTERING
# ============================================================

def ma_filter_status(df, aliases, required_status):
    if df is None or df.empty:
        return None

    column = ma_find_column(df, aliases)

    if column is None:
        return None

    mask = df[column].apply(
        lambda value:
        ma_normalize(value) == ma_normalize(required_status)
    )

    return df[mask].copy()


def ma_filter_not_completed(df, aliases):
    if df is None or df.empty:
        return None

    column = ma_find_column(df, aliases)

    if column is None:
        return None

    status = df[column].apply(ma_normalize)

    return df[
        (status != "") &
        (status != "completed")
        ].copy()


# ============================================================
# 4. LOAD GOOGLE SHEETS
# ============================================================

ma_pt = ma_load_sheet_options(["PT"])

ma_pha = ma_load_sheet_options([
    "PHA RECOMENDATION",
    "PHA RECOMMENDATION"
])

ma_moc = ma_load_sheet_options(["MOC"])

ma_pssr = ma_load_sheet_options(["PSSR"])

ma_psi = ma_load_sheet_options(["PSI"])

ma_audit = ma_load_sheet_options(["Audit"])

# ============================================================
# 5. PT DOCUMENT PENDING APPROVAL
# ============================================================

ma_pt_approval_col = ma_find_column(
    ma_pt,
    ["Approved"]
)

ma_pt_department_col = ma_find_column(
    ma_pt,
    ["Department"]
)

ma_pt_name_col = ma_find_column(
    ma_pt,
    [
        "PT Name",
        "Name of PT",
        "PT Title",
        "Permit Name"
    ]
)

if ma_pt_approval_col is not None:

    ma_pt_pending = ma_pt[
        ma_pt[ma_pt_approval_col].apply(
            lambda x: ma_normalize(x) == "no"
        )
    ].copy()

else:

    ma_pt_pending = None

# ============================================================
# 6. OPEN PHA RECOMMENDATION
# ============================================================

ma_pha_open = ma_filter_status(
    ma_pha,
    ["Status"],
    "Open"
)

ma_pha_department_col = ma_find_column(
    ma_pha,
    ["Department"]
)

ma_pha_name_col = ma_find_column(
    ma_pha,
    [
        "PHA Recommendation",
        "Recommendation",
        "Recommendation Description",
        "PHA Recommendations"
    ]
)

# ============================================================
# 7. OPEN MOC
# ============================================================

ma_moc_open = ma_filter_status(
    ma_moc,
    ["Status"],
    "Open"
)

ma_moc_department_col = ma_find_column(
    ma_moc,
    ["Department"]
)

ma_moc_name_col = ma_find_column(
    ma_moc,
    [
        "MOC Name",
        "Name of MOC",
        "MOC Title",
        "Change Name",
        "Description"
    ]
)

# ============================================================
# 8. MOC PENDING APPROVAL
# ============================================================

ma_moc_pending = ma_filter_status(
    ma_moc,
    ["Approval Status"],
    "Pending"
)

# ============================================================
# 9. OVERDUE PSSR
# ============================================================

ma_pssr_overdue = ma_filter_status(
    ma_pssr,
    [
        "Overdue/Pending/Completed",
        "Status",
        "PSSR Status"
    ],
    "Overdue"
)

ma_pssr_department_col = ma_find_column(
    ma_pssr,
    ["Department"]
)

ma_pssr_name_col = ma_find_column(
    ma_pssr,
    [
        "PSSR Name",
        "Name of PSSR",
        "PSSR Title",
        "Description"
    ]
)

# ============================================================
# 10. PENDING INCIDENT INVESTIGATION
# ============================================================

ma_psi_pending = ma_filter_not_completed(
    ma_psi,
    ["Investigation Status"]
)

ma_psi_department_col = ma_find_column(
    ma_psi,
    ["Department"]
)

ma_psi_date_col = ma_find_column(
    ma_psi,
    [
        "Incident Date",
        "Date of Incident",
        "Date"
    ]
)

ma_psi_name_col = ma_find_column(
    ma_psi,
    [
        "Incident Name",
        "Incident Description",
        "Description",
        "Incident Details"
    ]
)

# ============================================================
# 11. INTERNAL AUDIT PENDING
# ============================================================

ma_audit_date_col = ma_find_column(
    ma_audit,
    ["Audit Date"]
)

ma_audit_planned_col = ma_find_column(
    ma_audit,
    ["Planned Audit Date"]
)

ma_audit_department_col = ma_find_column(
    ma_audit,
    ["Department"]
)

if ma_audit_date_col is not None:

    ma_audit_pending = ma_audit[
        ma_audit[ma_audit_date_col].apply(
            ma_is_blank
        )
    ].copy()

else:

    ma_audit_pending = None


# ============================================================
# 12. HTML TABLE GENERATOR
# ============================================================

def ma_make_table(
        headers,
        rows,
        unavailable=False
):
    if unavailable:
        return (
            '<div class="ma-empty">'
            'Required sheet or column unavailable'
            '</div>'
        )

    if not rows:
        return (
            '<div class="ma-empty">'
            'No pending records'
            '</div>'
        )

    header_html = "".join(
        f"<th>{html.escape(str(h))}</th>"
        for h in headers
    )

    body_html = ""

    for row in rows:

        body_html += "<tr>"

        for cell in row:
            body_html += (
                f"<td>{html.escape(str(cell))}</td>"
            )

        body_html += "</tr>"

    return (
            '<div class="ma-table-wrapper">'
            '<table class="ma-table">'
            '<thead><tr>'
            + header_html +
            '</tr></thead>'
            '<tbody>'
            + body_html +
            '</tbody></table></div>'
    )


# ============================================================
# 13. CARD GENERATOR
# ============================================================

def ma_make_card(
        title,
        dataset,
        color,
        headers,
        row_builder,
        blank=False
):
    if blank:

        count_html = ""

        table_html = (
            '<div class="ma-blank-body"></div>'
        )

    elif dataset is None:

        count_html = (
            '<div class="ma-count" style="color:#777;">'
            'N/A</div>'
        )

        table_html = ma_make_table(
            headers,
            [],
            unavailable=True
        )

    else:

        count_html = (
            f'<div class="ma-count" style="color:{color};">'
            f'{len(dataset)}'
            '</div>'
        )

        rows = []

        for _, row in dataset.iterrows():
            rows.append(
                row_builder(row, len(rows) + 1)
            )

        table_html = ma_make_table(
            headers,
            rows
        )

    return (
            '<div class="ma-card">'
            '<div class="ma-card-header">'
            + html.escape(title) +
            '</div>'
            '<div class="ma-card-body">'
            + count_html
            + table_html +
            '</div>'
            '</div>'
    )


# ============================================================
# SECTION 3 - PSM LEADING VS LAGGING INDICATORS MATRIX
# ============================================================

import concurrent.futures

# ============================================================
# 1. KPI CONFIGURATION
# ============================================================

S3_KPIS = [
    ("PHA Recommendation Closure", "≥95%", "Monthly", "percentage", 95),
    ("Management of Change (MOC) Compliance", "100%", "Monthly", "percentage", 100),
    ("Pre-Startup Safety Review (PSSR) Compliance", "100%", "Monthly", "percentage", 100),
    ("PSM Critical Equipment & C4/C5 Barrier Integrity", "0", "Monthly", "zero", 0),
    ("Safety Interlock / SIS Bypass Management", "0", "Weekly", "zero", 0),
    ("Alarm Management Compliance", "≥95%", "Monthly", "percentage", 95),
    ("Safe Operating Limit Compliance", "0", "Monthly", "zero", 0),
    ("PSM Competency & Training", "≥95%", "Quarterly", "percentage", 95),
    ("JSAP audit observation closure", "≥95%", "Half-Yearly", "percentage", 95),
    ("C4/C5 Barrier Audit", "100%", "Quarterly", "percentage", 100),
    ("Process Safety Incidents", "0", "Monthly", "zero", 0),
    ("Process Safety Near Misses", "0", "Monthly", "zero", 0),
    ("Process Safety Incident Investigation", "100%", "Monthly", "percentage", 100),
    ("Process Safety-Related Unplanned Shutdowns", "0", "Monthly", "percentage", 0)
]

S3_SHEET_NAMES = [
    "PHA RECOMENDATION",
    "MOC",
    "PSSR",
    "Failure Data",
    "Interlock",
    "Interlock Bypass",
    "SOC-SOL Deviation",
    "TRAINING",
    "JSAP Audit Compliance",
    "Barrier Audit",
    "PSI"
]

# ============================================================
# 2. DEPARTMENT COLUMN CONFIGURATION
#
# IMPORTANT:
# Only these explicitly defined department columns are used.
# "Area" is treated as a department only in Interlock.
# ============================================================

S3_DEPARTMENT_COLUMNS = {
    "PHA RECOMENDATION": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "MOC": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "PSSR": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "Failure Data": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "Interlock": [
        "Area",
        "Department",
        "Department Name",
        "Dept"
    ],

    "Interlock Bypass": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "SOC-SOL Deviation": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "TRAINING": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "JSAP Audit Compliance": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "Barrier Audit": [
        "Department",
        "Department Name",
        "Dept"
    ],

    "PSI": [
        "Department",
        "Department Name",
        "Dept"
    ]
}


# ============================================================
# 3. LOAD GOOGLE SHEETS
# ============================================================

@st.cache_data(ttl=30, show_spinner=False)
def s3_load_all_sheets():
    data = {}

    def load_one(sheet_name):

        try:
            df = load_sheet(sheet_name)

            if df is None:
                df = pd.DataFrame()

            return sheet_name, df

        except Exception:
            return sheet_name, pd.DataFrame()

    with concurrent.futures.ThreadPoolExecutor(
            max_workers=6
    ) as executor:

        futures = [
            executor.submit(load_one, name)
            for name in S3_SHEET_NAMES
        ]

        for future in concurrent.futures.as_completed(futures):
            name, df = future.result()
            data[name] = df

            # PHA spelling fallback

    if data.get(
            "PHA RECOMENDATION",
            pd.DataFrame()
    ).empty:

        for alternative in [
            "PHA RECOMMENDATION",
            "PHA"
        ]:

            try:

                alternative_df = load_sheet(alternative)

                if (
                        alternative_df is not None
                        and not alternative_df.empty
                ):
                    data["PHA RECOMENDATION"] = alternative_df
                    break

            except Exception:
                continue

    return data


s3_data = s3_load_all_sheets()


# ============================================================
# 4. COMMON HELPERS
# ============================================================

def s3_col(df, aliases):
    if df is None or df.empty:
        return None

    return find_column(df, aliases)


def s3_clean(value):
    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in [
        "",
        "nan",
        "none",
        "nat",
        "n/a"
    ]:
        return ""

    return value


def s3_norm(value):
    return normalize(str(value))


def s3_sheet(name):
    return s3_data.get(
        name,
        pd.DataFrame()
    )


def s3_result(value=None, display=None):
    if value is None:
        return {
            "value": None,
            "display": "No records available"
        }

    if display is None:
        display = str(value)

    return {
        "value": value,
        "display": display
    }


def s3_percentage(numerator, denominator):
    if denominator <= 0:
        return s3_result()

    percentage = (
                         numerator / denominator
                 ) * 100

    return s3_result(
        percentage,
        f"{percentage:.1f}% ({numerator:g}/{denominator:g})"
    )


def s3_status_percentage(
        df,
        status_aliases,
        completed_values
):
    if df is None or df.empty:
        return s3_result()

    status_col = s3_col(
        df,
        status_aliases
    )

    if status_col is None:
        return s3_result()

    values = (
        df[status_col]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[values != ""]

    if values.empty:
        return s3_result()

    completed_values = [
        s3_norm(value)
        for value in completed_values
    ]

    completed = sum(
        s3_norm(value) in completed_values
        for value in values
    )

    return s3_percentage(
        completed,
        len(values)
    )


def s3_numeric_sum(df, aliases):
    if df is None or df.empty:
        return None

    column = s3_col(df, aliases)

    if column is None:
        return None

    values = pd.to_numeric(
        df[column],
        errors="coerce"
    )

    if not values.notna().any():
        return None

    return float(values.sum())


# ============================================================
# 5. DEPARTMENT STANDARDIZATION
#
# Blast Furnace-1 / Blast Furnace-2 -> Blast Furnace
# Coke Oven 1 / Coke Oven-1 / Coke Oven-2 -> Coke Oven
#
# Other departments retain their own names.
# ============================================================

def s3_department_key(value):
    value = s3_clean(value)

    if not value:
        return ""

        # Normalize case and remove punctuation/spaces
    key = re.sub(
        r"[^a-z0-9]",
        "",
        value.lower()
    )

    # Blast Furnace grouping
    if re.fullmatch(
            r"blastfurnace(?:1|2)?",
            key
    ):
        return "blast furnace"

        # Coke Oven grouping
    if re.fullmatch(
            r"cokeoven(?:1|2)?",
            key
    ):
        return "coke oven"

    return re.sub(
        r"\s+",
        " ",
        value.lower().strip()
    )


def s3_department_display(value):
    key = s3_department_key(value)

    if key == "blast furnace":
        return "Blast Furnace"

    if key == "coke oven":
        return "Coke Oven"

        # Standardize capitalization for display.
    return " ".join(
        word.capitalize()
        for word in str(value).strip().split()
    )


# ============================================================
# 6. SPLIT MULTIPLE DEPARTMENTS IN ONE CELL
#
# Example:
# "Coke Oven-2, Blast Furnace-2, Central Utility"
#
# Returns:
# ["Coke Oven", "Blast Furnace", "Central Utility"]
# ============================================================

def s3_split_departments(value):
    value = s3_clean(value)

    if not value:
        return []

        # Split comma-separated department names.
    parts = [
        part.strip()
        for part in value.split(",")
        if part.strip()
    ]

    departments = []

    for part in parts:

        key = s3_department_key(part)

        # Remove invalid values.
        if key in [
            "",
            "all",
            "all departments",
            "nan",
            "none",
            "n/a"
        ]:
            continue

        departments.append(
            s3_department_display(part)
        )

    return departments


# ============================================================
# 7. GET DEPARTMENT COLUMN FOR EACH SHEET
# ============================================================

def s3_get_department_column(sheet_name, df):
    if df is None or df.empty:
        return None

    aliases = S3_DEPARTMENT_COLUMNS.get(
        sheet_name,
        []
    )

    if not aliases:
        return None

    return s3_col(
        df,
        aliases
    )


# ============================================================
# 8. BUILD UNIQUE DEPARTMENT LIST
#
# Uses only configured department columns.
# Does not create a department named "All".
# ============================================================

def s3_get_departments(data):
    departments = {}

    for sheet_name, df in data.items():

        if df is None or df.empty:
            continue

        dept_col = s3_get_department_column(
            sheet_name,
            df
        )

        if dept_col is None:
            continue

        for value in df[dept_col].dropna():

            for dept in s3_split_departments(value):

                key = s3_department_key(dept)

                if key and key not in departments:
                    departments[key] = dept

                    # Fixed display names for grouped departments.

    if "blast furnace" in departments:
        departments["blast furnace"] = "Blast Furnace"

    if "coke oven" in departments:
        departments["coke oven"] = "Coke Oven"

    return sorted(
        departments.values(),
        key=str.casefold
    )


# ============================================================
# 9. FILTER DATA BY DEPARTMENT
#
# Handles:
#   Blast Furnace-1
#   Blast Furnace-2
#   Coke Oven-1
#   Coke Oven-2
#
# Also handles comma-separated department cells.
# ============================================================

def s3_filter_department(
        df,
        department,
        sheet_name=None
):
    if df is None or df.empty:
        return pd.DataFrame()

    if department == "All Departments":
        return df.copy()

    if sheet_name is None:

        # If sheet name is not supplied, find the
        # department column using standard names.
        dept_col = s3_col(
            df,
            [
                "Department",
                "Department Name",
                "Dept"
            ]
        )

    else:

        dept_col = s3_get_department_column(
            sheet_name,
            df
        )

    if dept_col is None:
        return pd.DataFrame()

    selected_key = s3_department_key(
        department
    )

    mask = df[dept_col].apply(
        lambda value: any(
            s3_department_key(dept) == selected_key
            for dept in s3_split_departments(value)
        )
    )

    return df[mask].copy()


# ============================================================
# 10. KPI 1 - PHA RECOMMENDATION CLOSURE
# ============================================================

def s3_kpi_1(department):
    df = s3_filter_department(
        s3_sheet("PHA RECOMENDATION"),
        department,
        "PHA RECOMENDATION"
    )

    return s3_status_percentage(
        df,
        ["Status"],
        ["Close", "Closed", "Completed"]
    )


# ============================================================
# 11. KPI 2 - MOC COMPLIANCE
# ============================================================

def s3_kpi_2(department):
    df = s3_filter_department(
        s3_sheet("MOC"),
        department,
        "MOC"
    )

    return s3_status_percentage(
        df,
        ["Status"],
        ["Closed", "Completed"]
    )


# ============================================================
# 12. KPI 3 - PSSR COMPLIANCE
# ============================================================

def s3_kpi_3(department):
    df = s3_filter_department(
        s3_sheet("PSSR"),
        department,
        "PSSR"
    )

    return s3_status_percentage(
        df,
        [
            "Overdue/Pending/Completed",
            "Status",
            "PSSR Status"
        ],
        ["Completed"]
    )


# ============================================================
# 13. KPI 4 - PSM CRITICAL EQUIPMENT / BARRIER INTEGRITY
# ============================================================

def s3_kpi_4(department):
    df = s3_filter_department(
        s3_sheet("Failure Data"),
        department,
        "Failure Data"
    )

    if df.empty:
        return s3_result()

    column = s3_col(
        df,
        ["PSM CE/Barrier"]
    )

    if column is None:
        return s3_result()

    values = df[column].apply(s3_clean)
    values = values[values != ""]

    if values.empty:
        return s3_result()

    count = len(values)

    return s3_result(
        count,
        f"{count} PSM CE/Barrier failures"
    )


# ============================================================
# 14. KPI 5 - SAFETY INTERLOCK / SIS BYPASS MANAGEMENT
#
# Interlock sheet:
# Area
# Interlock Description
# Days Open
# Present Status / Action Required
# ============================================================

def s3_kpi_5(department):
    df = s3_filter_department(
        s3_sheet("Interlock"),
        department,
        "Interlock"
    )

    if df.empty:
        return s3_result()

    status_col = s3_col(
        df,
        [
            "Present Status / Action Required",
            "Present Status",
            "Action Required",
            "Status"
        ]
    )

    days_col = s3_col(
        df,
        ["Days Open", "Days Pending", "Open Days"]
    )

    if status_col is None:
        return s3_result()

    status_values = (
        df[status_col]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    bypass_mask = status_values.str.contains(
        r"\bbypassed\b",
        case=False,
        na=False
    )

    if days_col is not None:

        days_open = pd.to_numeric(
            df[days_col],
            errors="coerce"
        )

        active_mask = (
                bypass_mask
                & (
                        days_open.gt(0)
                        | days_open.isna()
                )
        )

    else:

        active_mask = bypass_mask

    active_rows = df[active_mask].copy()

    count = len(active_rows)

    if count == 0:
        return s3_result(
            0,
            "0 active safety interlocks"
        )

    if days_col is not None:

        total_days = pd.to_numeric(
            active_rows[days_col],
            errors="coerce"
        ).fillna(0).sum()

        display = (
            f"{count} active bypass(es) "
            f"({total_days:g} total days open)"
        )

    else:

        display = (
            f"{count} active safety interlock bypass(es)"
        )

    return s3_result(
        count,
        display
    )


# ============================================================
# 15. KPI 6 - ALARM MANAGEMENT COMPLIANCE
#
# Selected department:
#   Submitted          = 100%
#   Partially Submitted = 50%
#   Blank/Not Submitted = 0%
#
# Plant-wide:
#   Average of all department scores.
# ============================================================

def s3_kpi_6(department, expected_departments):
    df = s3_sheet("Interlock Bypass")

    if df is None or df.empty:
        return s3_result()

    dept_col = s3_get_department_column(
        "Interlock Bypass",
        df
    )

    status_col = s3_col(
        df,
        [
            "Status",
            "Submission Status",
            "Alarm Management Status"
        ]
    )

    if dept_col is None or status_col is None:
        return s3_result()

    df = df.copy()

    df["_s3_dept_key"] = df[dept_col].apply(
        lambda value: [
            s3_department_key(dept)
            for dept in s3_split_departments(value)
        ]
    )

    df["_s3_status"] = (
        df[status_col]
        .fillna("")
        .astype(str)
        .apply(s3_norm)
    )

    def get_department_score(dept_name):

        dept_key = s3_department_key(
            dept_name
        )

        rows = df[
            df["_s3_dept_key"].apply(
                lambda keys: dept_key in keys
            )
        ]

        if rows.empty:
            return 0, "Not submitted"

        statuses = rows["_s3_status"].tolist()

        completed_values = [
            "completed",
            "submitted",
            "complete",
            "done"
        ]

        partial_values = [
            "partially submitted",
            "partially completed",
            "partial",
            "partially submit"
        ]

        if any(
                value in completed_values
                for value in statuses
        ):
            return 100, "Submitted"

        if any(
                value in partial_values
                for value in statuses
        ):
            return 50, "Partially submitted"

        return 0, "Not submitted"

        # Selected department

    if department != "All Departments":
        score, status_text = get_department_score(
            department
        )

        return s3_result(
            score,
            f"{score:.1f}% ({status_text})"
        )

        # All departments

    if not expected_departments:
        return s3_result()

    scores = []

    submitted_count = 0
    partial_count = 0
    not_submitted_count = 0

    for dept in expected_departments:

        score, status_text = get_department_score(
            dept
        )

        scores.append(score)

        if score == 100:
            submitted_count += 1

        elif score == 50:
            partial_count += 1

        else:
            not_submitted_count += 1

    total = len(scores)

    if total == 0:
        return s3_result()

    average = sum(scores) / total

    display = (
        f"{average:.1f}% "
        f"({submitted_count} submitted, "
        f"{partial_count} partially submitted, "
        f"{not_submitted_count} not submitted / "
        f"{total} departments)"
    )

    return s3_result(
        average,
        display
    )


# ============================================================
# 16. KPI 7 - SAFE OPERATING LIMIT COMPLIANCE
# ============================================================

def s3_kpi_7(department):
    df = s3_filter_department(
        s3_sheet("SOC-SOL Deviation"),
        department,
        "SOC-SOL Deviation"
    )

    total = s3_numeric_sum(
        df,
        ["SOL Deviation"]
    )

    if total is None:
        return s3_result()

    return s3_result(
        total,
        f"{total:g} SOL deviation records"
    )


# ============================================================
# 17. KPI 8 - PSM COMPETENCY & TRAINING
# ============================================================

def s3_kpi_8(department):
    df = s3_filter_department(
        s3_sheet("TRAINING"),
        department,
        "TRAINING"
    )

    if df.empty:
        return s3_result()

    columns = [
        s3_col(df, ["Total Employees (L08 & Above)"]),
        s3_col(df, ["Total Employees (Below L08)"]),
        s3_col(df, ["Completed Training (L08 & Above)"]),
        s3_col(df, ["Completed Training (Below L08)"])
    ]

    if any(col is None for col in columns):
        return s3_result()

    total_l08 = pd.to_numeric(
        df[columns[0]], errors="coerce"
    ).sum()

    total_below = pd.to_numeric(
        df[columns[1]], errors="coerce"
    ).sum()

    completed_l08 = pd.to_numeric(
        df[columns[2]], errors="coerce"
    ).sum()

    completed_below = pd.to_numeric(
        df[columns[3]], errors="coerce"
    ).sum()

    total = total_l08 + total_below
    completed = completed_l08 + completed_below

    if total <= 0:
        return s3_result()

    percentage = completed / total * 100

    return s3_result(
        percentage,
        f"{percentage:.1f}%"
    )


# ============================================================
# 18. KPI 9 - JSAP AUDIT OBSERVATION CLOSURE
# ============================================================

def s3_kpi_9(department):
    df = s3_filter_department(
        s3_sheet("JSAP Audit Compliance"),
        department,
        "JSAP Audit Compliance"
    )

    if df.empty:
        return s3_result()

    column = s3_col(
        df,
        ["Compliance"]
    )

    if column is None:
        return s3_result()

    values = (
        df[column]
        .dropna()
        .astype(str)
        .str.strip()
    )

    true_values = ["true", "yes", "1"]
    false_values = ["false", "no", "0"]

    valid = [
        value
        for value in values
        if s3_norm(value) in (
                true_values + false_values
        )
    ]

    if not valid:
        return s3_result()

    compliant = sum(
        s3_norm(value) in true_values
        for value in valid
    )

    return s3_percentage(
        compliant,
        len(valid)
    )


# ============================================================
# 19. KPI 10 - C4/C5 BARRIER AUDIT
# ============================================================

def s3_kpi_10(department):
    df = s3_filter_department(
        s3_sheet("Barrier Audit"),
        department,
        "Barrier Audit"
    )

    if df.empty:
        return s3_result()

    plan_col = s3_col(
        df,
        ["Barrier Audit Conducted (Plan)"]
    )

    actual_col = s3_col(
        df,
        ["Barrier Audit Conducted (Actual)"]
    )

    if plan_col is None or actual_col is None:
        return s3_result()

    planned = pd.to_numeric(
        df[plan_col],
        errors="coerce"
    ).sum()

    actual = pd.to_numeric(
        df[actual_col],
        errors="coerce"
    ).sum()

    return s3_percentage(
        actual,
        planned
    )


# ============================================================
# 20. KPI 11 - PROCESS SAFETY INCIDENTS
# Serious Process Incident + Process Incident
# ============================================================

def s3_kpi_11(department):
    df = s3_filter_department(
        s3_sheet("PSI"),
        department,
        "PSI"
    )

    if df.empty:
        return s3_result()

    column = s3_col(
        df,
        ["Incident Classification"]
    )

    if column is None:
        return s3_result()

    values = (
        df[column]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    if not values.ne("").any():
        return s3_result()

    count = int(
        values.apply(
            lambda value: s3_norm(value) in [
                "serious process incident",
                "process incident"
            ]
        ).sum()
    )

    return s3_result(
        count,
        f"{count} incidents"
    )


# ============================================================
# 21. KPI 12 - PROCESS SAFETY NEAR MISSES
# ============================================================

def s3_kpi_12(department):
    df = s3_filter_department(
        s3_sheet("PSI"),
        department,
        "PSI"
    )

    if df.empty:
        return s3_result()

    column = s3_col(
        df,
        ["Incident Classification"]
    )

    if column is None:
        return s3_result()

    values = (
        df[column]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    if not values.ne("").any():
        return s3_result()

    count = int(
        values.apply(
            lambda value: s3_norm(value) in [
                "near miss",
                "near-miss",
                "nearmiss"
            ]
        ).sum()
    )

    return s3_result(
        count,
        f"{count} near misses"
    )


# ============================================================
# 22. KPI 13 - INCIDENT INVESTIGATION
# ============================================================

def s3_kpi_13(department):
    df = s3_filter_department(
        s3_sheet("PSI"),
        department,
        "PSI"
    )

    return s3_status_percentage(
        df,
        ["Investigation status"],
        ["Completed", "Closed"]
    )


# ============================================================
# 23. KPI 14 - UNPLANNED SHUTDOWNS
# Source sheet and column not yet specified.
# ============================================================

def s3_kpi_14(department):
    return s3_result()


# ============================================================
# 24. CALCULATE ALL KPIs
# ============================================================

def s3_calculate_all(department, departments):
    functions = [
        s3_kpi_1,
        s3_kpi_2,
        s3_kpi_3,
        s3_kpi_4,
        s3_kpi_5,
        lambda dept: s3_kpi_6(dept, departments),
        s3_kpi_7,
        s3_kpi_8,
        s3_kpi_9,
        s3_kpi_10,
        s3_kpi_11,
        s3_kpi_12,
        s3_kpi_13,
        s3_kpi_14
    ]

    results = []

    for definition, function in zip(
            S3_KPIS,
            functions
    ):

        try:
            result = function(department)

        except Exception:
            result = s3_result()

        results.append({
            "name": definition[0],
            "target": definition[1],
            "frequency": definition[2],
            "type": definition[3],
            "target_value": definition[4],
            "value": result["value"],
            "display": result["display"]
        })

    return results


# ============================================================
# 25. OVERALL PSM IMPLEMENTATION HEALTH
# ============================================================

def s3_health_score(results):
    scores = []

    for item in results:

        value = item["value"]

        if value is None:
            continue

        if item["type"] == "percentage":

            target = item["target_value"]

            if target <= 0:
                continue

            score = min(
                max(value / target * 100, 0),
                100
            )

        elif item["type"] == "zero":

            score = 100 if value <= 0 else 0

        else:
            continue

        scores.append(score)

    if not scores:
        return None, 0

    return sum(scores) / len(scores), len(scores)


def s3_health_color(score):
    if score is None:
        return "#64748b"

    if score < 30:
        return "#dc2626"

    if score < 60:
        return "#f97316"

    if score < 80:
        return "#eab308"

    return "#16a34a"


# ============================================================

# ============================================================
# OVERALL PLANT PSM HEALTH - SHARED SECTION 3 CALCULATION
# ============================================================

s3_departments = s3_get_departments(s3_data)

s3_plant_results = s3_calculate_all(
    "All Departments",
    s3_departments
)

s3_plant_health, s3_plant_available_count = s3_health_score(
    s3_plant_results
)

s3_plant_health_colour = s3_health_color(
    s3_plant_health
)


def ma_make_health_donut():
    """Render the plant-wide PSM health score as a CSS donut chart."""

    if s3_plant_health is None:
        score = 0
        score_text = "N/A"
        arc_colour = "#94a3b8"
        note = "No KPI records available"
    else:
        score = max(0.0, min(100.0, float(s3_plant_health)))
        score_text = f"{score:.1f}%"
        arc_colour = s3_plant_health_colour
        note = (
            f"Based on {s3_plant_available_count} of 14 available KPIs"
            "<br>Equal weightage"
        )

    return f""" 
    <div class="ma-card"> 
        <div class="ma-card-header"> 
            Overall PSM Implementation Health 
        </div> 
        <div class="ma-card-body ma-health-body"> 
            <div class="ma-donut" 
                 style="background:conic-gradient({arc_colour} 0% {score:.3f}%, #e8edf4 {score:.3f}% 100%);"> 
                <div class="ma-donut-inner"> 
                    <div class="ma-donut-score" style="color:{arc_colour};">{score_text}</div> 
                    <div class="ma-donut-label">PLANT HEALTH</div> 
                </div> 
            </div> 
            <div class="ma-health-note">{note}</div> 
        </div> 
    </div> 
    """


# 14. PREPARE EIGHT CARDS
# ============================================================

ma_cards = []

# CARD 1 - OVERALL PSM IMPLEMENTATION HEALTH

ma_cards.append(ma_make_health_donut())

# CARD 2 - PT DOCUMENT PENDING APPROVAL

ma_cards.append(
    ma_make_card(
        "PT Document Pending Approval",
        ma_pt_pending,
        "#1685e8",
        [
            "Sl. No.",
            "Department",
            "PT Name"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_pt_department_col),
            ma_get_value(row, ma_pt_name_col)
        ]
    )
)

# CARD 3 - OPEN PHA RECOMMENDATION

ma_cards.append(
    ma_make_card(
        "Open PHA Recommendation",
        ma_pha_open,
        "#f08c00",
        [
            "Sl. No.",
            "Department",
            "PHA Recommendation"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_pha_department_col),
            ma_get_value(row, ma_pha_name_col)
        ]
    )
)

# CARD 4 - OPEN MOC

ma_cards.append(
    ma_make_card(
        "Open MOC",
        ma_moc_open,
        "#e5a600",
        [
            "Sl. No.",
            "Department",
            "Open MOC Name"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_moc_department_col),
            ma_get_value(row, ma_moc_name_col)
        ]
    )
)

# CARD 5 - MOC PENDING APPROVAL

ma_cards.append(
    ma_make_card(
        "MOC Pending Approval",
        ma_moc_pending,
        "#ed1717",
        [
            "Sl. No.",
            "Department",
            "MOC Name"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_moc_department_col),
            ma_get_value(row, ma_moc_name_col)
        ]
    )
)

# CARD 6 - OVERDUE PSSR

ma_cards.append(
    ma_make_card(
        "Overdue PSSR",
        ma_pssr_overdue,
        "#ed1717",
        [
            "Sl. No.",
            "Department",
            "PSSR Name (Overdue)"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_pssr_department_col),
            ma_get_value(row, ma_pssr_name_col)
        ]
    )
)

# CARD 7 - PENDING INCIDENT INVESTIGATION

ma_cards.append(
    ma_make_card(
        "Pending Incident Investigation",
        ma_psi_pending,
        "#ed1717",
        [
            "Sl. No.",
            "Department",
            "Incident Date",
            "Incident Name"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_psi_department_col),
            ma_get_value(row, ma_psi_date_col),
            ma_get_value(row, ma_psi_name_col)
        ]
    )
)

# CARD 8 - INTERNAL AUDIT PENDING

ma_cards.append(
    ma_make_card(
        "Internal Audit Pending",
        ma_audit_pending,
        "#e5a600",
        [
            "Sl. No.",
            "Department",
            "Planned Date"
        ],
        lambda row, i: [
            i,
            ma_get_value(row, ma_audit_department_col),
            ma_get_value(row, ma_audit_planned_col) or "-"
        ]
    )
)

# ============================================================
# 15. SECTION 2 CSS
# ============================================================

ma_section_html = """ 

<style> 

/* MAIN SECTION */ 

.ma-section { 
    width:100%; 
    box-sizing:border-box; 
    padding:14px; 
    margin-top:16px; 
    border:1px solid #d0dce9; 
    border-radius:12px; 
    background:#ffffff; 
} 


/* SECTION TITLE */ 

.ma-section-title { 
    width:100%; 
    box-sizing:border-box; 
    padding:9px 14px; 
    margin-bottom:14px; 
    border-radius:8px; 

    /* MATCHED WITH SECTION 1 TITLE BLUE */ 

    background:linear-gradient( 
        90deg, 
        #b8def8, 
        #a9d8f5 
    ); 

    color:#071b55; 
    font-size:21px; 
    font-weight:900; 
    line-height:1.2; 
} 


/* GRID */ 

.ma-grid { 
    width:100%; 
    display:grid; 
    grid-template-columns:repeat(4,minmax(0,1fr)); 
    gap:14px; 
    align-items:stretch; 
} 


/* CARD */ 

.ma-card { 
    width:100%; 
    height:354px; 
    min-width:0; 
    box-sizing:border-box; 
    border:1px solid #b7cee5; 
    border-radius:12px; 
    background:#fafdff; 
    overflow:hidden; 
    display:flex; 
    flex-direction:column; 
} 


/* CARD HEADER */ 

.ma-card-header { 
    height:47px; 
    min-height:47px; 
    flex-shrink:0; 
    box-sizing:border-box; 
    display:flex; 
    align-items:center; 
    justify-content:center; 
    text-align:center; 
    padding:5px 8px; 
    background:linear-gradient( 
        90deg, 
        #eaf4ff, 
        #deedff 
    ); 
    color:#071b55; 
    font-size:15px; 
    font-weight:850; 
    line-height:1.15; 
} 


/* CARD BODY */ 

.ma-card-body { 
    flex:1; 
    min-height:0; 
    box-sizing:border-box; 
    padding:8px 9px 9px 9px; 
    display:flex; 
    flex-direction:column; 
    overflow:hidden; 
    background:#fafdff; 
} 


/* KPI NUMBER */ 

.ma-count { 
    height:73px; 
    min-height:73px; 
    flex-shrink:0; 
    display:flex; 
    align-items:center; 
    justify-content:center; 
    font-size:48px; 
    font-weight:900; 
    line-height:1; 
    background:#f4f9ff; 
    border-radius:8px; 
    margin-bottom:5px; 
} 


/* TABLE CONTAINER */ 

.ma-table-wrapper { 
    width:100%; 
    flex:1; 
    min-height:0; 
    overflow-x:hidden; 
    overflow-y:auto; 
    border:1px solid #d5e3f2; 
    border-radius:8px; 
    background:#ffffff; 

    scrollbar-width:none; 
    -ms-overflow-style:none; 
} 


/* HIDE SCROLLBAR */ 

.ma-table-wrapper::-webkit-scrollbar { 
    display:none; 
    width:0; 
    height:0; 
} 


/* TABLE */ 

.ma-table { 
    width:100%; 
    border-collapse:collapse; 
    table-layout:auto; 
    font-size:11.5px; 
    color:#111827; 
} 


/* TABLE HEADER */ 

.ma-table th { 
    background:#e6f1ff; 
    color:#102b60; 
    font-weight:850; 
    padding:8px 5px; 
    text-align:center; 
    border:1px solid #d5e3f2; 
    position:sticky; 
    top:0; 
    z-index:2; 
} 


/* TABLE CELLS */ 

.ma-table td { 
    padding:7px 6px; 
    border:1px solid #e0eaf4; 
    text-align:center; 
    vertical-align:middle; 
    line-height:1.25; 
    overflow-wrap:anywhere; 
    background:#ffffff; 
} 


/* ALTERNATE ROW */ 

.ma-table tbody tr:nth-child(even) td { 
    background:#f3f8fe; 
} 


/* EMPTY TABLE */ 

.ma-empty { 
    flex:1; 
    min-height:40px; 
    display:flex; 
    align-items:center; 
    justify-content:center; 
    text-align:center; 
    color:#64748b; 
    font-size:12px; 
    font-weight:600; 
    border:1px solid #dce8f5; 
    border-radius:8px; 
    padding:8px; 
    background:#f7fbff; 
} 


/* BLANK HEALTH CARD */ 

.ma-blank-body { 
    flex:1; 
    min-height:0; 
    background:#fafdff; 
} 


/* RESPONSIVE */ 

@media(max-width:1100px) { 

    .ma-grid { 
        grid-template-columns:repeat(2,minmax(0,1fr)); 
    } 

} 

@media(max-width:600px) { 

    .ma-grid { 
        grid-template-columns:1fr; 
    } 

} 


/* OVERALL PLANT PSM HEALTH DONUT */ 
.ma-health-body { 
    align-items:center; 
    justify-content:center; 
    gap:12px; 
    background:#fafdff; 
} 
.ma-donut { 
    width:155px; 
    height:155px; 
    min-width:155px; 
    border-radius:50%; 
    display:flex; 
    align-items:center; 
    justify-content:center; 
} 
.ma-donut-inner { 
    width:119px; 
    height:119px; 
    border-radius:50%; 
    background:#ffffff; 
    display:flex; 
    flex-direction:column; 
    align-items:center; 
    justify-content:center; 
} 
.ma-donut-score { 
    font-size:27px; 
    font-weight:950; 
    line-height:1.2; 
} 
.ma-donut-label { 
    color:#64748b; 
    font-size:10px; 
    font-weight:850; 
    letter-spacing:1px; 
    margin-top:3px; 
} 
.ma-health-note { 
    color:#526174; 
    font-size:11px; 
    font-weight:650; 
    line-height:1.5; 
    text-align:center; 
} 

</style> 


<div class="ma-section"> 

    <div class="ma-section-title"> 
        MANAGEMENT ATTENTION 
    </div> 

    <div class="ma-grid"> 

        {CARD_1} 
        {CARD_2} 
        {CARD_3} 
        {CARD_4} 
        {CARD_5} 
        {CARD_6} 
        {CARD_7} 
        {CARD_8} 

    </div> 

</div> 

"""

# ============================================================
# 16. INSERT EIGHT CARDS
# ============================================================

for i, card_html in enumerate(ma_cards, start=1):
    ma_section_html = ma_section_html.replace(
        "{CARD_" + str(i) + "}",
        card_html
    )

# ============================================================
# 17. FINAL RENDERING
# ============================================================

st.html(ma_section_html)

# ============================================================
# 26. CSS
# ============================================================

s3_css = """ 
<style> 

.s3-title { 
    width:100%; 
    box-sizing:border-box; 
    padding:10px 16px; 
    background:linear-gradient(90deg,#b9ddf7,#a6d5f2); 
    color:#071b55; 
    font-size:22px; 
    font-weight:900; 
    line-height:1.25; 
    border-radius:7px; 
    margin-bottom:8px; 
} 

.s3-health-row { 
    width:100%; 
    min-height:42px; 
    display:flex; 
    justify-content:flex-end; 
    align-items:center; 
    gap:6px; 
    padding:5px 8px; 
    margin:4px 0 8px 0; 
    box-sizing:border-box; 
} 

.s3-health-label { 
    color:#071b55; 
    font-size:13px; 
    font-weight:850; 
} 

.s3-health-value { 
    font-size:19px; 
    font-weight:950; 
} 

.s3-table-wrap { 
    width:100%; 
    overflow-x:auto; 
    border:1px solid #8fb4d5; 
    border-radius:4px; 
} 

.s3-table { 
    width:100%; 
    border-collapse:collapse; 
    table-layout:fixed; 
    color:#10234c; 
    font-size:13px; 
} 

.s3-table .col-sno { 
    width:7%; 
} 

.s3-table .col-indicator { 
    width:40%; 
} 

.s3-table .col-target { 
    width:16%; 
} 

.s3-table .col-actual { 
    width:17%; 
} 

.s3-table .col-frequency { 
    width:20%; 
} 

.s3-table thead th { 
    background:#c8e2f8; 
    color:#102b60; 
    border:1px solid #9abbd8; 
    padding:10px 8px; 
    font-size:14px; 
    font-weight:900; 
    text-align:center; 
    vertical-align:middle; 
    line-height:1.2; 
} 

.s3-table tbody td { 
    border:1px solid #a9c4dc; 
    padding:8px 9px; 
    height:36px; 
    line-height:1.25; 
    vertical-align:middle; 
    font-size:13px; 
} 

.s3-table tbody tr:nth-child(odd) td { 
    background:#ffffff; 
} 

.s3-table tbody tr:nth-child(even) td { 
    background:#f1f8fd; 
} 

.s3-table tbody td:nth-child(1) { 
    text-align:center; 
    font-weight:600; 
} 

.s3-table tbody td:nth-child(2) { 
    text-align:left; 
    font-weight:750; 
} 

.s3-table tbody td:nth-child(3), 
.s3-table tbody td:nth-child(4), 
.s3-table tbody td:nth-child(5) { 
    text-align:center; 
} 

.s3-actual-value { 
    color:#102b60; 
    font-weight:850; 
} 

.s3-no-records { 
    color:#858585; 
    font-size:12px; 
    font-weight:750; 
    font-style:italic; 
} 

@media(max-width:1000px) { 

    .s3-title { 
        font-size:18px; 
    } 

    .s3-table { 
        min-width:900px; 
    } 

} 

</style> 
"""

st.html(s3_css)

# ============================================================
# 27. RENDER SECTION 3
# ============================================================

with st.container(border=True):
    # SECTION TITLE

    st.html(""" 
        <div class="s3-title"> 
            PSM LEADING VS LAGGING INDICATORS MATRIX 
        </div> 
    """)

    # Reuse the standardized department list built above for the plant donut.

    # DEPARTMENT FILTER - NO REFRESH BUTTON

    filter_space, filter_widget = st.columns(
        [7, 3],
        vertical_alignment="center"
    )

    with filter_widget:

        selected_department = st.selectbox(
            "Department",
            options=[
                        "All Departments"
                    ] + s3_departments,
            index=0,
            key="s3_department_filter",
            label_visibility="collapsed"
        )

        # CALCULATE KPIs

    s3_results = s3_calculate_all(
        selected_department,
        s3_departments
    )

    # OVERALL HEALTH SCORE

    health, available_count = s3_health_score(
        s3_results
    )

    health_colour = s3_health_color(
        health
    )

    if health is None:
        health_display = "No records available"
    else:
        health_display = f"{health:.1f}%"

    st.html(f""" 
        <div class="s3-health-row"> 

            <span class="s3-health-label"> 
                Overall PSM Implementation Health: 
            </span> 

            <span class="s3-health-value" 
                  style="color:{health_colour};"> 
                {html.escape(health_display)} 
            </span> 

        </div> 
    """)

    # BUILD TABLE ROWS

    table_rows = ""

    for index, item in enumerate(
            s3_results,
            start=1
    ):

        if item["value"] is None:

            actual_html = (
                '<span class="s3-no-records">'
                'No records available'
                '</span>'
            )

        else:

            actual_html = (
                    '<span class="s3-actual-value">'
                    + html.escape(item["display"])
                    + '</span>'
            )

        table_rows += f""" 
        <tr> 

            <td>{index}</td> 

            <td>{html.escape(item["name"])}</td> 

            <td>{html.escape(item["target"])}</td> 

            <td>{actual_html}</td> 

            <td>{html.escape(item["frequency"])}</td> 

        </tr> 
        """

        # TABLE

    st.html(f""" 
    <div class="s3-table-wrap"> 

        <table class="s3-table"> 

            <colgroup> 
                <col class="col-sno"> 
                <col class="col-indicator"> 
                <col class="col-target"> 
                <col class="col-actual"> 
                <col class="col-frequency"> 
            </colgroup> 

            <thead> 
                <tr> 
                    <th>Sl. No.</th> 
                    <th style="text-align:left;"> 
                        PSM Indicator / KPI 
                    </th> 
                    <th>Target</th> 
                    <th>Actual</th> 
                    <th>Review Frequency</th> 
                </tr> 
            </thead> 

            <tbody> 
                {table_rows} 
            </tbody> 

        </table> 

    </div> 
    """)

    st.html('<div style="height:10px;"></div>')

# ============================================================
# END OF SECTION 3
# ============================================================

# ============================================================
# SECTION 4 - DEPARTMENT-WISE PSM HEALTH PERFORMANCE
# Uses Section 3 KPI calculations and health formula
# ============================================================

import html


# ============================================================
# 1. CALCULATE DEPARTMENT-WISE PSM HEALTH
# ============================================================

def s4_calculate_department_health():
    department_scores = []
    calculation_errors = []

    if not s3_departments:
        return department_scores, calculation_errors

    for department in s3_departments:

        try:

            # Reuse Section 3 KPI calculation
            department_results = s3_calculate_all(
                department,
                s3_departments
            )

            # Reuse Section 3 health calculation
            health, available_count = s3_health_score(
                department_results
            )

            if health is None:
                continue

            department_scores.append({
                "department": department,
                "health": float(health),
                "available_kpis": available_count
            })

        except Exception as error:

            calculation_errors.append(
                f"{department}: {str(error)}"
            )

            # Highest score first
    department_scores.sort(
        key=lambda x: x["health"],
        reverse=True
    )

    return department_scores, calculation_errors


# ============================================================
# 2. BAR COLOUR CONFIGURATION
# ============================================================

def s4_bar_color(score):
    if score >= 75:
        return "#35bd3f"

    elif score >= 70:
        return "#f2c400"

    return "#f04444"


# ============================================================
# 3. DEPARTMENT LABEL FORMATTING
# ============================================================

def s4_department_label(value):
    """Return display-friendly labels without changing department keys."""

    normalized = normalize(value)

    abbreviation_labels = {
        "rmhs": "RMHS",
        "dri": "DRI",
        "crm": "CRM",
        "sms 1": "SMS-1",
        "sms 2": "SMS-2",
        "wrm": "WRM",
        "cpp": "CPP",
        "csp": "CSP",
    }

    if normalized in abbreviation_labels:
        return abbreviation_labels[normalized]

        # Preserve the established display names for other departments.
    return str(value).strip()


# ============================================================
# 4. BUILD DEPARTMENT-WISE HTML BAR GRAPH
# ============================================================

def s4_build_bar_chart(department_scores):
    if not department_scores:
        return """ 
        <div class="s4-no-data"> 
            <div style="font-size:17px;font-weight:800;"> 
                Department-wise performance data unavailable 
            </div> 

            <div style="font-size:12px;margin-top:8px;"> 
                No department has sufficient KPI data to calculate 
                its PSM health score. 
            </div> 
        </div> 
        """

    number_of_departments = len(department_scores)

    # Reduced minimum width per department.
    # This allows more departments to fit on screen.
    chart_min_width = max(
        850,
        number_of_departments * 82
    )

    bars_html = ""

    for item in department_scores:
        department = item["department"]
        score = item["health"]

        bar_height = max(
            0,
            min(score, 100)
        )

        color = s4_bar_color(score)

        # Keep standard department abbreviations in uppercase.
        # This affects chart labels only; KPI calculations and
        # department filtering continue to use the original names.
        department_label = html.escape(
            s4_department_label(department)
        )

        bars_html += f""" 
        <div class="s4-bar-item"> 

            <div class="s4-bar-value"> 
                {score:.1f}% 
            </div> 

            <div class="s4-bar-area"> 

                <div 
                    class="s4-bar" 
                    style=" 
                        height:{bar_height:.2f}%; 
                        background:{color}; 
                    "> 
                </div> 

            </div> 

            <div class="s4-bar-label"> 
                {department_label} 
            </div> 

        </div> 
        """

    return f""" 
    <div class="s4-chart-scroll"> 

        <div 
            class="s4-chart" 
            style="min-width:{chart_min_width}px;" 
        > 

            <div class="s4-y-axis"> 

                <div class="s4-y-label">100</div> 
                <div class="s4-y-label">80</div> 
                <div class="s4-y-label">60</div> 
                <div class="s4-y-label">40</div> 
                <div class="s4-y-label">20</div> 
                <div class="s4-y-label">0</div> 

            </div> 

            <div class="s4-plot-area"> 

                <div class="s4-grid-lines"> 
                    <div></div> 
                    <div></div> 
                    <div></div> 
                    <div></div> 
                    <div></div> 
                    <div></div> 
                </div> 

                <div class="s4-bars"> 
                    {bars_html} 
                </div> 

            </div> 

        </div> 

        <div class="s4-axis-title"> 
            PSM Health Score (%) 
        </div> 

    </div> 
    """


# ============================================================
# 4. SECTION 4 CSS
# ============================================================

s4_html = """ 
<style> 

/* OUTER SECTION */ 

.s4-section { 
    width:100%; 
    box-sizing:border-box; 
    padding:14px; 
    border:1px solid #d0dce9; 
    border-radius:12px; 
    background:#ffffff; 
} 


/* SECTION HEADING */ 

.s4-title { 
    width:100%; 
    box-sizing:border-box; 
    padding:9px 14px; 
    margin-bottom:14px; 
    border-radius:8px; 

    background:linear-gradient( 
        90deg, 
        #b8def8, 
        #a9d8f5 
    ); 

    color:#071b55; 
    font-size:21px; 
    font-weight:900; 
    line-height:1.2; 
} 


/* CHART SCROLL AREA */ 

.s4-chart-scroll { 
    width:100%; 
    overflow-x:auto; 
    overflow-y:hidden; 
    padding:5px 4px 0 4px; 
    box-sizing:border-box; 
} 


/* COMPLETE CHART */ 

.s4-chart { 
    width:100%; 
    height:270px; 
    display:flex; 
    position:relative; 
    box-sizing:border-box; 
} 


/* Y AXIS */ 

.s4-y-axis { 
    width:48px; 
    min-width:48px; 
    height:200px; 
    display:flex; 
    flex-direction:column; 
    justify-content:space-between; 
    align-items:flex-end; 
    padding-right:9px; 
    box-sizing:border-box; 
} 

.s4-y-label { 
    font-size:12px; 
    font-weight:650; 
    color:#111827; 
    line-height:1; 
} 


/* PLOT AREA */ 

.s4-plot-area { 
    flex:1; 
    height:200px; 
    position:relative; 
    min-width:0; 
    border-bottom:1.5px solid #687789; 
    border-left:1.5px solid #687789; 
} 


/* GRID LINES */ 

.s4-grid-lines { 
    position:absolute; 
    inset:0; 
    display:flex; 
    flex-direction:column; 
    justify-content:space-between; 
    pointer-events:none; 
} 

.s4-grid-lines div { 
    width:100%; 
    height:1px; 
    background:#dce2e8; 
} 


/* BARS CONTAINER */ 

.s4-bars { 
    position:absolute; 
    inset:0; 
    display:flex; 
    align-items:stretch; 
    justify-content:space-around; 

    /* Reduced spacing */ 
    gap:2px; 

    padding:0 3px; 
    box-sizing:border-box; 
} 


/* EACH DEPARTMENT */ 

.s4-bar-item { 
    flex:1; 
    min-width:42px; 
    height:100%; 
    display:flex; 
    flex-direction:column; 
    align-items:center; 
    position:relative; 
} 


/* PERCENTAGE ABOVE BAR */ 

.s4-bar-value { 
    height:24px; 
    min-height:24px; 
    display:flex; 
    align-items:flex-start; 
    justify-content:center; 

    color:#111827; 

    font-size:12px; 
    font-weight:900; 
    white-space:nowrap; 
} 


/* BAR AREA */ 

.s4-bar-area { 
    width:100%; 
    height:176px; 
    display:flex; 
    align-items:flex-end; 
    justify-content:center; 
    box-sizing:border-box; 
} 


/* REDUCED BAR WIDTH */ 

.s4-bar { 
    width:48%; 
    max-width:55px; 
    min-width:12px; 
    border-radius:2px 2px 0 0; 
    transition:height .3s ease; 
} 


/* DEPARTMENT LABEL */ 

.s4-bar-label { 
    position:absolute; 
    top:205px; 
    left:0; 
    width:100%; 
    padding:0 2px; 
    box-sizing:border-box; 
    text-align:center; 

    color:#071b55; 

    font-size:11px; 
    font-weight:850; 
    line-height:1.2; 

    overflow-wrap:anywhere; 
} 


/* Y AXIS TITLE */ 

.s4-axis-title { 
    text-align:center; 
    color:#111827; 
    font-size:12px; 
    font-weight:700; 
    padding-top:3px; 
} 


/* NO DATA MESSAGE */ 

.s4-no-data { 
    width:100%; 
    min-height:220px; 
    display:flex; 
    flex-direction:column; 
    justify-content:center; 
    align-items:center; 
    text-align:center; 
    color:#64748b; 
    background:#fafdff; 
    border:1px solid #dce8f5; 
    border-radius:8px; 
    padding:15px; 
    box-sizing:border-box; 
} 


/* RESPONSIVE */ 

@media(max-width:1000px) { 

    .s4-title { 
        font-size:18px; 
    } 

} 

</style> 
"""

# ============================================================
# 5. CALCULATE DEPARTMENT SCORES
# ============================================================

s4_department_scores, s4_calculation_errors = (
    s4_calculate_department_health()
)

# ============================================================
# 6. BUILD GRAPH
# ============================================================

s4_chart = s4_build_bar_chart(
    s4_department_scores
)

# ============================================================
# 7. RENDER SECTION 4
# ============================================================

with st.container(border=True):
    # CSS AND SECTION HEADING

    st.html(
        s4_html
        + """ 
        <div class="s4-title"> 
            DEPARTMENT-WISE PERFORMANCE 
        </div> 
        """
    )

    # RENDER GRAPH

    st.html(s4_chart)

    # DIAGNOSTICS

    if s4_calculation_errors:

        with st.expander(
                "Department calculation diagnostics"
        ):

            for error in s4_calculation_errors:
                st.write(error)

    if not s4_department_scores:
        st.caption(
            f"Departments detected in Section 3: "
            f"{len(s3_departments)}"
        )

    # ============================================================
# END OF SECTION 4
# ============================================================



