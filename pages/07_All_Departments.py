import io
import re
import base64
from pathlib import Path
from html import escape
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

# =========================================================
# HIDE STREAMLIT DEFAULT UI
# =========================================================

st.markdown("""
<style>

/* Hide Streamlit default top menu */
#MainMenu {
    visibility: hidden !important;
    display: none !important;
}

/* Hide Streamlit footer */
footer {
    visibility: hidden !important;
    display: none !important;
}

/* SHOW STREAMLIT DEFAULT HEADER */
header {
    visibility: visible !important;
    display: block !important;
}

/* SHOW STREAMLIT TOP-RIGHT TOOLBAR */
[data-testid="stToolbar"] {
    visibility: visible !important;
    display: flex !important;
}

/* SHOW DEPLOY BUTTON */
[data-testid="stAppDeployButton"] {
    visibility: visible !important;
    display: flex !important;
    opacity: 1 !important;
}

/* Hide decoration/status area */
[data-testid="stDecoration"] {
    visibility: hidden !important;
    display: none !important;
}

/* Hide status widget if present */
[data-testid="stStatusWidget"] {
    visibility: hidden !important;
    display: none !important;
}

/* Remove top padding created by Streamlit header */
[data-testid="stAppViewContainer"] > .main {
    padding-top: 0rem !important;
}

/* Keep your application itself visible */
.stApp {
    overflow-x: hidden !important;
}

</style>
""", unsafe_allow_html=True)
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
    "PT Identified": "742532495",
    "PHA": "1151637695",
    "PHA Recommendation": "1114420199",
    "MOC": "1493447251",
    "PSSR": "1914804736",
    "PS Incident": "354502422",  # corrected: Incident
    "Training": "1071736559",  # corrected: Training
    "SOC-SOL": "510439154",
    "Interlock ": 1595602222,
    "PSM CE ": 1552637895,
    "Failure Data": 1071263265,
    "Barrier Audit": "1741048982",
    "Audit Compliance": "1790395364",
}

# ============================================================
# STYLE
# ============================================================
st.markdown(
    """
    <style>

    .stApp {
        background:#f3f8fc;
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

    /* ============================================================
       CUSTOM KPI CARDS
       Uses HTML instead of st.metric so labels never become ...
       ============================================================ */

    .custom-kpi {
        width:100% !important;
        height:72px !important;
        min-height:72px !important;
        box-sizing:border-box !important;

        background:#ffffff !important;
        border:1px solid #cbddea !important;
        border-radius:7px !important;

        padding:7px 8px 5px 8px !important;
        margin:0 !important;

        display:flex !important;
        flex-direction:column !important;
        justify-content:space-between !important;
        align-items:flex-start !important;

        overflow:visible !important;
    }

    .custom-kpi-label {
        width:100% !important;
        margin:0 !important;
        padding:0 !important;

        color:#285775 !important;
        font-size:11px !important;
        font-weight:700 !important;
        line-height:1.15 !important;
        text-align:left !important;

        white-space:normal !important;
        overflow:visible !important;
        text-overflow:clip !important;
        word-break:normal !important;
        overflow-wrap:anywhere !important;
    }

    .custom-kpi-value {
        width:100% !important;
        margin:0 !important;
        padding:0 !important;

        color:#123f77 !important;
        font-size:27px !important;
        font-weight:900 !important;
        line-height:1 !important;
        text-align:left !important;

        white-space:nowrap !important;
        overflow:visible !important;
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

    height: 7px; 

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

                ALL DEPARTMENTS 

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
    "<div style='height:12px;'></div>",
    unsafe_allow_html=True
)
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


def exec_num(values):
    """Convert numeric dashboard fields safely to numbers."""
    if values is None:
        return pd.Series(dtype=float)
    if isinstance(values, pd.Series):
        s = values.astype(str)
    else:
        s = pd.Series(values).astype(str)
    s = (
        s.str.strip()
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
    )
    return pd.to_numeric(s, errors="coerce").fillna(0)


def module_summary(df, status_names=None):
    """Return the closure summary expected by the executive KPI matrix."""
    if df is None or df.empty:
        return 0, 0, 0, 0, 0.0

    counts = status_counts(df, status_names)
    total = int(counts.get("total", len(df)))
    done = int(counts.get("completed", 0)) + int(counts.get("closed", 0))
    ongoing = int(counts.get("ongoing", 0))
    pending = int(counts.get("pending", 0))
    pct = (done / total * 100.0) if total else 0.0
    return total, done, ongoing, pending, pct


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


# ============================================================
# MODULE PAGE LINKS
# ============================================================

MODULE_PAGE_LINKS = {
    "PROCESS TECHNOLOGY (PT)": "pages/09_PT.py",
    "PROCESS HAZARD ANALYSIS (PHA)": "pages/10_PHA.py",
    "PHA RECOMMENDATION": "pages/10_PHA.py",
    "MOC": "pages/11_MOC.py",
    "PRE-STARTUP SAFETY REVIEW (PSSR)": "pages/12_PSSR.py",
    "PROCESS SAFETY INCIDENT": "pages/14_PSI.py",
    "TRAINING": "pages/13_Training.py",
    "INTERLOCK BYPASS": "pages/19_ALARM_&_INTERLOCK_MANAGEMENT.py",
    "PSM CE": "pages/20_PSM CE & BARRIER HEALTH.py",
}


def show_module_title(number, icon, title):
    page = MODULE_PAGE_LINKS.get(title)

    if page:
        st.page_link(
            page,
            label=f" {number} {icon} {title}",
        )
    else:
        st.markdown(
            f'<div class="module-title"> {number} {icon} {title}</div>',
            unsafe_allow_html=True,
        )


def show_kpi_card(label, value):
    """Render one KPI card without Streamlit st.metric label truncation."""
    safe_label = escape(str(label))
    safe_value = escape(str(value))

    st.markdown(
        f"""
        <div class="custom-kpi">
            <div class="custom-kpi-label">{safe_label}</div>
            <div class="custom-kpi-value">{safe_value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def show_metric_row(items):
    """Render KPI cards with equal columns and reduced gaps."""
    cols = st.columns(len(items), gap="xxsmall")

    for c, (label, value) in zip(cols, items):
        with c:
            show_kpi_card(label, value)


def get_date_column(df):
    return find_col(
        df,
        [
            "Date",
            "Audit Date",
            "Last Audit Date",
            "Deviation Date",
            "Record Date",
            "Incident Date",
        ],
    )


# ============================================================
# LOAD DATA
# ============================================================
loaded = {}

for module_name in SHEETS:
    loaded[module_name] = load_module(module_name)

pt = loaded["PT"]
pt_identified = loaded["PT Identified"]
pha = loaded["PHA"]
rec = loaded["PHA Recommendation"]
moc = loaded["MOC"]
pssr = loaded["PSSR"]
training = loaded["Training"]
soc = loaded["SOC-SOL"]
incident = loaded["PS Incident"]
interlock = load_interlock_sheet()
psm_ce = load_psm_ce_sheet()
loaded["PSM CE "] = psm_ce
audit = load_audit_with_links(SHEETS["Audit Compliance"])
failure_data = loaded["Failure Data"]

# ============================================================
# COMMON DEPARTMENT SELECTOR
# ============================================================

ALL_DEPARTMENTS = [
    "All Departments",
    "Blast Furnace",
    "Coke Oven",
    "SMS-1",
    "SMS-2",
    "DRI",
    "Central Utility",
    "CRM",
    "WRM",
    "CPP",
    "Sinter",
    "Tube Mill",
    "CSP",
    "Pellet & Beneficiation",
    "LCP",
]

selected_department = st.selectbox(
    "Department Status",
    ALL_DEPARTMENTS,
    index=0,
    key="global_department_selector",
)
# ============================================================
# APPLY GLOBAL DEPARTMENT FILTER
# ============================================================

pt = filter_selected_department(
    pt,
    selected_department
)
pt_identified = filter_selected_department(
    pt_identified,
    selected_department
)
pha = filter_selected_department(
    pha,
    selected_department
)

rec = filter_selected_department(
    rec,
    selected_department
)

moc = filter_selected_department(
    moc,
    selected_department
)

pssr = filter_selected_department(
    pssr,
    selected_department
)

training = filter_selected_department(
    training,
    selected_department
)

soc = filter_selected_department(
    soc,
    selected_department
)

incident = filter_selected_department(
    incident,
    selected_department
)

interlock = filter_selected_department(
    interlock,
    selected_department
)

# Apply the same department selector to PSM CE so that KPI values
# and department-wise progress show the selected department only.
psm_ce = filter_selected_department(
    psm_ce,
    selected_department
)
# ============================================================
# LIVE DATA BAR
# ============================================================
module_count = sum(
    1 for df in loaded.values()
    if df is not None and not df.empty
)

st.markdown(
    f"""
    <div class="live-bar">
        <b>LIVE DATA: Google Sheet → All Departments</b>
        &nbsp; | &nbsp;
        Refresh: 5 minutes
        &nbsp; | &nbsp;
        Modules with data: <b>{module_count}</b>
        &nbsp; | &nbsp;
        Last load: <b>{datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d-%b-%Y %H:%M:%S")}</b>
    </div>
    """,
    unsafe_allow_html=True,
)
# ============================================================

# ============================================================
# SECTION 3/4 COMPATIBILITY HELPERS
# Connect the supplied Section 3 code to this dashboard's
# existing Google Sheet ID and common data utilities.
# ============================================================

import concurrent.futures
import html
from urllib.parse import quote

SHEET_ID = SPREADSHEET_ID

def normalize(value):
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]+", " ", str(value).strip().lower()).strip()

def find_column(frame, aliases):
    return find_col(frame, aliases)

@st.cache_data(ttl=30, show_spinner=False)
def load_sheet(sheet_name, header=0):
    url = (
        f"https://docs.google.com/spreadsheets/d/{SHEET_ID}"
        f"/gviz/tq?tqx=out:csv&sheet={quote(sheet_name)}"
    )
    response = requests.get(
        url,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()
    content = response.text.lstrip().lower()
    if content.startswith("<!doctype html") or content.startswith("<html"):
        raise ValueError(f"Google Sheets access error: {sheet_name}")
    frame = pd.read_csv(io.StringIO(response.text), header=header)
    return frame.dropna(how="all").dropna(axis=1, how="all")


# ============================================================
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
    ("Process Safety-Related Unplanned Shutdowns", "0", "Monthly", "percentage", 0),
    ("PSM Execution Quality", "100%", "Monthly", "percentage", 100)
]


# ============================================================
# KPI 15 - MANUAL FIELD IMPLEMENTATION DATA
# ============================================================
# EDIT ONLY THIS DICTIONARY TO UPDATE KPI 15.
# Enter actual field implementation as a percentage from 0 to 100.
# Example: 92 means 92%. Use parent names for grouped departments.

S3_FIELD_IMPLEMENTATION = {
    "Blast Furnace": 85,
    "Central Utility": 20,
    "Coke Oven": 85,
    "CPP": 15,
    "CRM": 10,
    "CSP": 30,
    "DRI": 60,
    "Lime Plant": 20,
    "Pellet & Beneficiation": 10,
    "Sinter Plant": 10,
    "SMS-1": 30,
    "SMS-2": 30,
    "TUBE MILL": 10,
    "WRM": 10,
}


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
    """
    Normalized comparison key only.
    The original Google Sheets spelling/capitalization is retained
    separately for display in the filter.
    """
    value = s3_clean(value)
    if not value:
        return ""

    return re.sub(
        r"\s+",
        " ",
        re.sub(r"[^a-z0-9]+", " ", value.lower())
    ).strip()


def s3_department_display(value):
    """Preserve the exact department text as entered in Google Sheets."""
    return s3_clean(value)


# ============================================================
# 6. SPLIT MULTIPLE DEPARTMENTS IN ONE CELL
# ============================================================

def s3_split_departments(value):
    value = s3_clean(value)
    if not value:
        return []

    parts = [
        part.strip()
        for part in value.split(",")
        if part.strip()
    ]

    departments = []
    for part in parts:
        key = s3_department_key(part)
        if key in {"", "all", "all departments", "nan", "none", "n a"}:
            continue
        departments.append(part)

    return departments


# ============================================================
# 7. GET DEPARTMENT COLUMN FOR EACH SHEET
# ============================================================

def s3_get_department_column(sheet_name, df):
    """Use only a header that is exactly 'Department' (case-insensitive).

    Area, Department Name, Dept, and other columns must never be used
    to populate the department filter.
    """

    if df is None or df.empty:
        return None

    for column in df.columns:
        normalized_header = re.sub(
            r"[^a-z0-9]+",
            " ",
            str(column).strip().lower()
        ).strip()

        if normalized_header == "department":
            return column

    return None


# ============================================================
# 8. BUILD UNIQUE DEPARTMENT LIST
#
# Uses only configured department columns.
# Does not create a department named "All".
# ============================================================

def s3_department_group_key(value):
    """
    Combine the two sub-departments into their parent filter:
    Blast Furnace-1/-2 -> Blast Furnace
    Coke Oven-1/-2 -> Coke Oven
    All other department names remain independent.
    """
    key = s3_department_key(value)
    key = re.sub(r"\s+", " ", key).strip()

    if re.fullmatch(r"blast furnace(?: 1| 2|-1|-2)", key):
        return "blast furnace"
    if re.fullmatch(r"coke oven(?: 1| 2|-1|-2)", key):
        return "coke oven"

    return key


def s3_get_departments(data):
    """
    Build department options only from exact Department columns.
    Keep original source labels, except the explicitly combined parent groups.
    """
    departments = {}

    for sheet_name, df in data.items():
        if df is None or df.empty:
            continue

        dept_col = s3_get_department_column(sheet_name, df)
        if dept_col is None:
            continue

        for value in df[dept_col].dropna():
            for dept in s3_split_departments(value):
                group_key = s3_department_group_key(dept)
                if not group_key:
                    continue

                if group_key == "blast furnace":
                    departments[group_key] = "Blast Furnace"
                elif group_key == "coke oven":
                    departments[group_key] = "Coke Oven"
                elif group_key not in departments:
                    departments[group_key] = dept

    return sorted(departments.values(), key=str.casefold)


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
        dept_col = s3_get_department_column(
            "",
            df
        )

    else:

        dept_col = s3_get_department_column(
            sheet_name,
            df
        )

    if dept_col is None:
        return pd.DataFrame()

    selected_key = s3_department_group_key(department)

    mask = df[dept_col].apply(
        lambda value: any(
            s3_department_group_key(dept) == selected_key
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
    """
    Count active / bypassed interlocks for the selected department.

    The Interlock sheet may identify the operating unit under `Area`
    rather than `Department`. For this KPI only, known plant-area labels
    are mapped to their parent departments. The global department filter
    continues to use the exact Department column only.
    """

    df = s3_sheet("Interlock")

    if df is None or df.empty:
        return s3_result()

    # 1) Find the actual department field if the Interlock sheet has one.
    dept_col = None
    for column in df.columns:
        normalized_header = re.sub(
            r"[^a-z0-9]+",
            " ",
            str(column).strip().lower()
        ).strip()

        if normalized_header == "department":
            dept_col = column
            break

    # 2) If there is no Department column, use Area ONLY inside KPI 5.
    area_col = None
    if dept_col is None:
        area_col = s3_col(df, ["Area", "Plant Area", "Unit", "Location"])

    # 3) Filter to the selected department.
    if department != "All Departments":
        selected_key = s3_department_group_key(department)

        if dept_col is not None:
            df = df[
                df[dept_col].apply(
                    lambda value: any(
                        s3_department_group_key(item) == selected_key
                        for item in s3_split_departments(value)
                    )
                )
            ].copy()

        elif area_col is not None:
            # Map area labels in the Interlock sheet to the department
            # that owns them. Add mappings here only when confirmed by
            # the plant's reporting structure.
            area_to_department = {
                "1000 tpd oxygen plant": "central utility",
                "1000 tpd oxygen plant ": "central utility",
                "oxygen plant": "central utility",
                "beneficiation": "pellet beneficiation",
                "pellet beneficiation": "pellet beneficiation",
                "pellet and beneficiation": "pellet beneficiation",
                "blast furnace": "blast furnace",
                "blast furnace 1": "blast furnace",
                "blast furnace 2": "blast furnace",
                "coke oven": "coke oven",
                "coke oven 1": "coke oven",
                "coke oven 2": "coke oven",
            }

            def area_matches_department(value):
                area_key = s3_department_key(value)
                mapped_department = area_to_department.get(area_key)

                if mapped_department is None:
                    # Also allow an Area cell that already contains the
                    # department name or a comma-separated department.
                    return any(
                        s3_department_group_key(item) == selected_key
                        for item in s3_split_departments(value)
                    )

                return s3_department_group_key(mapped_department) == selected_key

            df = df[df[area_col].apply(area_matches_department)].copy()

        else:
            # Neither Department nor Area is available: do not attribute
            # records to an arbitrary department.
            return s3_result()

    if df.empty:
        return s3_result(
            0,
            "0 active safety interlocks"
        )

    # 4) Read the current status / action field.
    status_col = s3_col(
        df,
        [
            "Present Status / Action Required",
            "Present Status",
            "Action Required",
            "Status",
            "Current Status"
        ]
    )

    if status_col is None:
        return s3_result()

    status_values = (
        df[status_col]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Count explicit bypasses and bypasses awaiting normalization.
    # A record marked restored/normalized is not counted as active.
    active_pattern = (
        r"\bbypass(?:ed|ing)?\b"
        r"|due\s+for\s+normalization"
        r"|normalization\s+pending"
        r"|pending\s+normalization"
        r"|awaiting\s+normalization"
        r"|not\s+normalized"
        r"|not\s+normalised"
    )

    active_mask = status_values.str.contains(
        active_pattern,
        case=False,
        regex=True,
        na=False
    )

    restored_pattern = (
        r"\brestored\b"
        r"|\bnormalized\b"
        r"|\bnormalised\b"
        r"|normalization\s+completed"
        r"|normalisation\s+completed"
    )

    restored_mask = status_values.str.contains(
        restored_pattern,
        case=False,
        regex=True,
        na=False
    )

    active_rows = df[active_mask & ~restored_mask].copy()
    count = len(active_rows)

    if count == 0:
        return s3_result(
            0,
            "0 active safety interlocks"
        )

    # Keep the KPI context concise: show only the active bypass count.
    display = f"{count} active bypass(es)"

    return s3_result(count, display)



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

def s3_filter_training_department(df, department):
    """
    TRAINING-only compatibility filter.

    The department dropdown is still built exclusively from the exact
    'Department' column. However, the TRAINING sheet may use 'Dept' or
    'Department Name' as its row-label header. Allow those aliases here
    so existing training records are not incorrectly discarded.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    if department == "All Departments":
        return df.copy()

    dept_col = s3_col(
        df,
        ["Department", "Department Name", "Dept"]
    )

    if dept_col is None:
        return pd.DataFrame()

    selected_key = s3_department_group_key(department)

    mask = df[dept_col].apply(
        lambda value: any(
            s3_department_group_key(item) == selected_key
            for item in s3_split_departments(value)
        )
    )

    return df[mask].copy()


def s3_kpi_8(department):

    training_df = s3_sheet("TRAINING")

    # Use aliases only for filtering this sheet. These aliases do not
    # add extra values to the global Department dropdown.
    df = s3_filter_training_department(
        training_df,
        department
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

    numeric_columns = [
        pd.to_numeric(
            df[column].astype(str).str.replace(",", "", regex=False),
            errors="coerce"
        )
        for column in columns
    ]

    # Require at least one valid numeric value in the total-employee
    # columns; otherwise the source data is not sufficient to calculate.
    if not (
        numeric_columns[0].notna().any()
        or numeric_columns[1].notna().any()
    ):
        return s3_result()

    total_l08 = numeric_columns[0].sum(min_count=1)
    total_below = numeric_columns[1].sum(min_count=1)
    completed_l08 = numeric_columns[2].sum(min_count=1)
    completed_below = numeric_columns[3].sum(min_count=1)

    total = (0 if pd.isna(total_l08) else total_l08) + (
        0 if pd.isna(total_below) else total_below
    )
    completed = (0 if pd.isna(completed_l08) else completed_l08) + (
        0 if pd.isna(completed_below) else completed_below
    )

    if total <= 0:
        return s3_result()

    percentage = (completed / total) * 100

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
# 24. KPI 15 - ACTUAL FIELD IMPLEMENTATION (MANUAL DATA)
# ============================================================

def s3_kpi_15(department):
    """Return the manually maintained PSM execution quality percentage."""

    manual_values = {}

    for dept_name, raw_value in S3_FIELD_IMPLEMENTATION.items():
        key = s3_department_group_key(dept_name)

        if raw_value is None or str(raw_value).strip() == "":
            continue

        try:
            score = float(raw_value)
        except (TypeError, ValueError):
            continue

        manual_values[key] = max(0.0, min(100.0, score))

    if department == "All Departments":
        values = list(manual_values.values())
        if not values:
            return s3_result()

        actual = sum(values) / len(values)
        return s3_result(
            actual,
            f"{actual:.1f}% (average across {len(values)} departments)"
        )

    selected_key = s3_department_group_key(department)
    if selected_key not in manual_values:
        return s3_result()

    actual = manual_values[selected_key]
    return s3_result(actual, f"{actual:.1f}%")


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
        s3_kpi_14,
        s3_kpi_15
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
    """
    Weighted overall PSM health score.

    KPI 15 (PSM Execution Quality) receives 30% of the overall score.
    The other 14 KPIs collectively receive 70%, shared equally among
    the available existing KPI scores.

    Positive-target percentage KPIs:
        score = actual / target * 100, capped at 100.

    Zero-target KPIs:
        lower actual values receive higher scores:
        score = 100 / (1 + actual).

    Missing KPI records are excluded from the average of the other
    KPIs. KPI 15 is kept as a separate weighted component.
    """

    EXECUTION_QUALITY_WEIGHT = 0.30
    OTHER_KPIS_WEIGHT = 0.70
    EXECUTION_QUALITY_KPI_NAME = "PSM Execution Quality"

    other_scores = []
    execution_quality_score = None

    for item in results:
        value = item.get("value")

        if value is None:
            continue

        try:
            actual = float(value)
        except (TypeError, ValueError):
            continue

        kpi_type = str(item.get("type", "")).strip().lower()

        try:
            target = float(item.get("target_value", 0))
        except (TypeError, ValueError):
            target = 0.0

        if kpi_type == "percentage" and target > 0:
            score = (max(actual, 0.0) / target) * 100.0
            score = min(max(score, 0.0), 100.0)

        elif kpi_type == "zero" or (
            kpi_type == "percentage" and target == 0
        ):
            score = 100.0 / (1.0 + max(actual, 0.0))

        else:
            continue

        score = min(max(score, 0.0), 100.0)

        if item.get("name") == EXECUTION_QUALITY_KPI_NAME:
            execution_quality_score = score
        else:
            other_scores.append(score)

    # KPI 15 is the main weighted component. If it is unavailable,
    # return no overall score rather than silently ignoring its weight.
    if execution_quality_score is None:
        return None, len(other_scores)

    if not other_scores:
        return round(execution_quality_score, 1), 1

    other_kpis_average = sum(other_scores) / len(other_scores)

    overall_score = (
        execution_quality_score * EXECUTION_QUALITY_WEIGHT
        + other_kpis_average * OTHER_KPIS_WEIGHT
    )

    return round(overall_score, 1), len(other_scores) + 1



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



# Management Attention cards were omitted because their source data
# and helper functions are not included in the supplied Section 3 code.
# The PSM KPI matrix and department ranking sections below remain intact.


# ============================================================
# 26. CSS
# ============================================================

s3_css = """
<style>
.s3-title{width:100%;box-sizing:border-box;padding:8px 10px;background:linear-gradient(90deg,#244f86,#315f98);color:#fff;font-size:12px;font-weight:900;line-height:1.2;border-radius:6px;margin:0 0 8px;letter-spacing:.15px}
.s3-health-row{width:100%;min-height:38px;display:flex;justify-content:flex-end;align-items:center;gap:5px;padding:3px 4px;margin:0 0 6px;box-sizing:border-box}
.s3-health-label{color:#071b55;font-size:11px;font-weight:850}
.s3-health-value{font-size:17px;font-weight:950}
.s3-table-wrap{width:100%;max-height:520px;overflow-y:auto;overflow-x:hidden;border:1px solid #8faecb;border-radius:4px;background:#fff;scrollbar-width:thin}
.s3-table{width:100%;border-collapse:collapse;table-layout:fixed;color:#10234c;font-size:11px}
.s3-table .col-sno{width:7%}.s3-table .col-indicator{width:40%}.s3-table .col-target{width:16%}.s3-table .col-actual{width:17%}.s3-table .col-frequency{width:20%}
.s3-table thead th{position:sticky;top:0;z-index:3;background:#c8def5;color:#102b60;border:1px solid #91b1cf;padding:9px 6px;font-size:11px;font-weight:900;text-align:center;vertical-align:middle;line-height:1.15}
.s3-table tbody td{border:1px solid #a9bfd3 !important;padding:7px;height:34px;line-height:1.2;vertical-align:middle;font-size:10.5px;font-weight:650}
.s3-table tbody tr:nth-child(odd) td{background:#fff !important}.s3-table tbody tr:nth-child(even) td{background:#f0f6fc !important}
.s3-table tbody td:nth-child(1){text-align:center;font-weight:800}.s3-table tbody td:nth-child(2){text-align:left;font-weight:850}
.s3-table tbody td:nth-child(3),.s3-table tbody td:nth-child(4),.s3-table tbody td:nth-child(5){text-align:center}
.s3-actual-value{color:#102b60;font-weight:850}.s3-no-records{color:#858585;font-size:10px;font-weight:750;font-style:italic}
@media(max-width:1000px){.s3-table{min-width:620px}}
</style>
"""

# Section 3 CSS is injected with the final dashboard render.


# ============================================================
# 27. RENDER SECTION 3
# ============================================================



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
    """
    Department bar-graph colour bands:
      >70%   = Green
      50-70% = Yellow
      <50%   = Red
    """

    if score > 70:
        return "#35bd3f"   # Green

    elif score >= 50:
        return "#f2c400"   # Yellow

    return "#f04444"       # Red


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
            <div style="font-size:14px;font-weight:800;">Department-wise performance data unavailable</div>
            <div style="font-size:10px;margin-top:6px;">No department has sufficient KPI data to calculate its PSM health score.</div>
        </div>
        """

    cards_html = ""
    for item in department_scores:
        department = html.escape(s4_department_label(item["department"]))
        score = max(0.0, min(float(item["health"]), 100.0))
        color = s4_bar_color(score)
        available = int(item.get("available_kpis", 0))
        cards_html += f"""
        <div class="s4-rank-card">
            <div class="s4-rank-top">
                <span class="s4-rank-name">{department}</span>
                <span class="s4-rank-score" style="color:{color};">{score:.0f}%</span>
            </div>
            <div class="s4-progress-track">
                <div class="s4-progress-fill" style="width:{score:.2f}%;background:{color};"></div>
            </div>
            <div class="s4-rank-meta">{available} KPI records</div>
        </div>
        """

    return f'<div class="s4-ranking-list">{cards_html}</div>'


# ============================================================
# 4. SECTION 4 CSS
# ============================================================

s4_html = """
<style>
.s4-title{width:100%;box-sizing:border-box;padding:8px 10px;margin:0 0 10px;border-radius:6px;background:linear-gradient(90deg,#244f86,#315f98);color:#fff;font-size:12px;font-weight:900;line-height:1.2;letter-spacing:.15px}
.s4-ranking-list{width:100%;max-height:590px;overflow-y:auto;overflow-x:hidden;padding:2px 1px 4px;box-sizing:border-box;scrollbar-width:thin}
.s4-rank-card{width:100%;box-sizing:border-box;padding:8px 10px 6px;margin:0 0 7px;border:1px solid #d5e0e8;border-radius:8px;background:linear-gradient(180deg,#fff,#f7fafc);min-height:48px}
.s4-rank-top{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:5px}
.s4-rank-name{color:#263d55;font-size:10px;font-weight:850;line-height:1.15}
.s4-rank-score{font-size:10px;font-weight:900;white-space:nowrap}
.s4-progress-track{width:100%;height:6px;border-radius:10px;background:#e6eaee;overflow:hidden;box-shadow:inset 0 1px 2px rgba(0,0,0,.08)}
.s4-progress-fill{height:100%;border-radius:10px;transition:width .25s ease}
.s4-rank-meta{margin-top:4px;color:#8995a1;font-size:7px;line-height:1;font-weight:600}
.s4-no-data{width:100%;min-height:180px;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;color:#64748b;background:#fafdff;border:1px solid #dce8f5;border-radius:8px;padding:15px;box-sizing:border-box}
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


# ============================================================
# END OF SECTION 4
# ============================================================


# ============================================================
# FINAL DASHBOARD RENDERING
# All data preparation and calculations above finish before any
# dashboard section is displayed.
# ============================================================

# Keep the original side-by-side layout shown in the reference image.
section3_column, section4_column = st.columns(2, gap="small")
SECTION_PANEL_HEIGHT = 730  # Equal height for both executive panels

# 27. RENDER SECTION 3
# ============================================================

with section3_column, st.container(border=True, height=SECTION_PANEL_HEIGHT):
    st.html(s3_css)
    # SECTION TITLE

    st.html(""" 
        <div class="s3-title"> 
            PSM LEADING VS LAGGING INDICATORS MATRIX 
        </div> 
    """)
    st.html('<div style="height:4px;"></div>')

    # Filter stays below the blue title on the left.
    # Overall health is aligned on the same row at the right.
    filter_widget, health_widget = st.columns(
        [0.42, 0.58],
        vertical_alignment="center"
    )

    with filter_widget:
        s3_selected_department = st.selectbox(
            "Department",
            options=["All Departments"] + s3_departments,
            index=0,
            key="s3_department_filter",
            label_visibility="collapsed"
        )

    # CALCULATE KPIs
    s3_results = s3_calculate_all(
        s3_selected_department,
        s3_departments
    )

    # OVERALL HEALTH SCORE
    health, available_count = s3_health_score(s3_results)
    health_colour = s3_health_color(health)

    if health is None:
        health_display = "No records available"
    else:
        health_display = f"{health:.1f}%"

    with health_widget:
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

with section4_column, st.container(border=True, height=SECTION_PANEL_HEIGHT):
    # CSS AND SECTION HEADING

    st.html(
        s4_html
        + """ 
        <div class="s4-title"> 
            DEPARTMENT-WISE KPI &amp; DATA PERFORMANCE RANKING 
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

# EXISTING MODULE SECTIONS CONTINUE
# ============================================================

# ============================================================
# ROW 1 — PT / PHA / RECOMMENDATION
# ============================================================

a, b, c = st.columns(3, gap="small")

# ============================================================
# 1 — PROCESS TECHNOLOGY (PT)
# ============================================================

with a:
    with st.container(
            border=True,
            height=460
    ):

        show_module_title(
            "",
            "",
            "PROCESS TECHNOLOGY (PT)"
        )

        # PT KPI
        x = status_counts(pt)

        # ============================================================
        # IDENTIFIED PT
        # Source: Google Sheet GID 742532495
        # ============================================================

        if "PT Name" in pt_identified.columns:
            identified_pt = (
                pt_identified["PT Name"]
                .fillna("")
                .astype(str)
                .str.strip()
                .replace("", pd.NA)
                .dropna()
                .shape[0]
            )
        else:
            identified_pt = 0

        show_metric_row([
            ("IDENTIFIED PT", identified_pt),
            ("TOTAL", x["total"]),
            ("COMPLETED", x["completed"]),
            ("ONGOING", x["ongoing"]),
        ])

        # PT REGISTER
        show_register(
            "PT REGISTER",
            pt,
            [
                "PT No",
                "PT No.",
                "PT ID",
                "ID"
            ],
            [
                "NAME OF PT",
                "Name of PT",
                "PT Name",
                "PT Description",
                "Description",
            ],
            [
                "Status",
                "Current Status"
            ],
        )

# ============================================================
# 2 — PROCESS HAZARD ANALYSIS (PHA)
# ============================================================

with b:
    with st.container(
            border=True,
            height=460
    ):
        show_module_title(
            "",
            "",
            "PROCESS HAZARD ANALYSIS (PHA)"
        )

        # PHA KPI
        x = status_counts(pha)

        show_metric_row([
            ("TOTAL", x["total"]),
            ("COMPLETED", x["completed"]),
            ("ONGOING", x["ongoing"]),
        ])

        # PHA REGISTER
        show_register(
            "PHA REGISTER",
            pha,
            [
                "PHA No",
                "PHA No.",
                "PHA ID",
                "ID"
            ],
            [
                "NAME OF PHA",
                "Name of PHA",
                "PHA Name",
                "PHA Description",
                "Description"
            ],
            [
                "Status",
                "Current Status"
            ],
        )

# ============================================================
# 3 — PHA RECOMMENDATION
# ============================================================

with c:
    with st.container(
            border=True,
            height=460
    ):
        show_module_title(
            "",
            "",
            "PHA RECOMMENDATION"
        )

        # PHA RECOMMENDATION KPI
        x = status_counts(
            rec,
            [
                "Status (Open/Close)",
                "Status Open Close",
                "Open/Close Status",
                "Recommendation Status",
            ],
        )

        show_metric_row([
            (
                "TOTAL",
                x["total"]
            ),
            (
                "OPEN",
                x["open"]
            ),
            (
                "CLOSED",
                x["closed"]
            ),
        ])

        # RECOMMENDATION REGISTER
        show_register(
            "RECOMMENDATION REGISTER",
            rec,
            [
                "PHA No",
                "PHA No.",
                "Recommendation No",
                "Recommendation ID",
                "ID"
            ],
            [
                "Recommendation Description",
                "Recommendation",
                "Description"
            ],
            [
                "Status (Open/Close)",
                "Status Open Close",
                "Open/Close Status",
                "Recommendation Status",
                "Status"
            ],
        )

# ============================================================
# MOC — FINAL HORIZONTAL LAYOUT
# ============================================================

with st.container(
        border=True,
        height=460
):
    # --------------------------------------------------------
    # MOC TITLE
    # --------------------------------------------------------

    show_module_title(
        "",
        "",
        "MANAGEMENT OF CHANGE(MOC)"
    )

    # --------------------------------------------------------
    # MOC COLUMN MAPPING
    # --------------------------------------------------------

    moc_change_type_col = find_col(
        moc,
        [
            "Change Type (Permanent/Temporary/Emergency)",
            "Change Type",
            "Type",
        ],
    )

    moc_category_col = find_col(
        moc,
        [
            "Category of changes (Technology/Personnel/Facility)",
            "Category of changes",
            "Category",
        ],
    )

    moc_chart = moc.copy()

    # ========================================================
    # FOUR SECTIONS
    #
    # SUMMARY | TYPE CHART | CATEGORY CHART | REGISTER
    # ========================================================

    moc_kpi_col, moc_type_col, moc_category_col_box, moc_register_col = st.columns(
        [0.70, 1.70, 1.70, 2.50],
        gap="small"
    )

    # ========================================================
    # 1 — MOC SUMMARY
    # ========================================================

    with moc_kpi_col:

        with st.container(
                border=True,
                height=390
        ):
            st.markdown(
                """
                <div style="
                    background:#07558E;
                    color:white;
                    font-size:9px;
                    font-weight:800;
                    padding:8px 8px;
                    border-radius:4px;
                    text-align:center;
                    margin-bottom:10px;
                ">
                    MOC SUMMARY
                </div>
                """,
                unsafe_allow_html=True,
            )

            x = status_counts(moc)

            # TOTAL
            show_kpi_card(
                "TOTAL",
                x["total"]
            )

            st.markdown(
                "<div style='height:6px;'></div>",
                unsafe_allow_html=True
            )

            # OPEN
            show_kpi_card(
                "OPEN",
                x["open"]
            )

            st.markdown(
                "<div style='height:6px;'></div>",
                unsafe_allow_html=True
            )

            # CLOSED
            show_kpi_card(
                "CLOSED",
                x["closed"]
            )

    # ========================================================
    # 2 — TYPE-WISE DISTRIBUTION
    # ========================================================

    with moc_type_col:

        with st.container(
                border=True,
                height=390
        ):

            st.markdown(
                """
                <div style="
                    background:#07558E;
                    color:white;
                    font-size:11px;
                    font-weight:800;
                    padding:8px 8px;
                    border-radius:4px;
                    text-align:center;
                    margin-bottom:5px;
                ">
                    TYPE-WISE DISTRIBUTION
                </div>
                """,
                unsafe_allow_html=True,
            )

            if (
                    moc_change_type_col
                    and not moc_chart.empty
            ):

                type_data = (
                    moc_chart[moc_change_type_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )

                type_data = type_data[
                    type_data != ""
                    ]

                type_counts = (
                    type_data.value_counts()
                )

                if not type_counts.empty:

                    type_labels = [
                        f"{label} {int(value)} "
                        f"({value / type_counts.sum() * 100:.0f}%)"
                        for label, value
                        in zip(
                            type_counts.index,
                            type_counts.values
                        )
                    ]

                    # -------------------------------
                    # DONUT CHART
                    # -------------------------------

                    fig_type = go.Figure(
                        data=[
                            go.Pie(
                                labels=type_labels,
                                values=type_counts.values,
                                hole=0.60,
                                textinfo="none",
                                hovertemplate=(
                                    "%{label}"
                                    "<extra></extra>"
                                ),
                            )
                        ]
                    )

                    # -------------------------------
                    # CENTER TEXT
                    # -------------------------------

                    fig_type.add_annotation(
                        text=(
                            f"<b>{x['total']}</b>"
                            "<br>"
                            "<span style='font-size:11px'>"
                            "Total MOC"
                            "</span>"
                        ),
                        x=0.5,
                        y=0.5,
                        showarrow=False,
                        font=dict(
                            size=24,
                            color="#173F70"
                        ),
                        align="center",
                    )

                    fig_type.update_layout(
                        height=330,

                        margin=dict(
                            l=5,
                            r=5,
                            t=5,
                            b=45
                        ),

                        # LEGEND AT BOTTOM
                        showlegend=True,

                        legend=dict(
                            orientation="h",
                            x=0.5,
                            y=-0.08,
                            xanchor="center",
                            yanchor="top",
                            font=dict(
                                size=9
                            ),
                        ),

                        font=dict(
                            size=9
                        ),
                    )

                    st.plotly_chart(
                        fig_type,
                        use_container_width=True,
                        config={
                            "displayModeBar": False
                        },
                        key="moc_type_donut_final",
                    )

                else:

                    st.info(
                        "No MOC Type data found."
                    )

            else:

                st.info(
                    "MOC Change Type column not found."
                )

    # ========================================================
    # 3 — CATEGORY-WISE DISTRIBUTION
    # ========================================================

    with moc_category_col_box:

        with st.container(
                border=True,
                height=390
        ):

            st.markdown(
                """
                <div style="
                    background:#07558E;
                    color:white;
                    font-size:11px;
                    font-weight:800;
                    padding:8px 8px;
                    border-radius:4px;
                    text-align:center;
                    margin-bottom:5px;
                ">
                    CATEGORY-WISE DISTRIBUTION
                </div>
                """,
                unsafe_allow_html=True,
            )

            if (
                    moc_category_col
                    and not moc_chart.empty
            ):

                category_data = (
                    moc_chart[moc_category_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )

                category_data = category_data[
                    category_data != ""
                    ]

                category_counts = (
                    category_data.value_counts()
                )

                if not category_counts.empty:

                    category_labels = [
                        f"{label} {int(value)} "
                        f"({value / category_counts.sum() * 100:.0f}%)"
                        for label, value
                        in zip(
                            category_counts.index,
                            category_counts.values
                        )
                    ]

                    # -------------------------------
                    # DONUT CHART
                    # -------------------------------

                    fig_category = go.Figure(
                        data=[
                            go.Pie(
                                labels=category_labels,
                                values=category_counts.values,
                                hole=0.60,
                                textinfo="none",
                                hovertemplate=(
                                    "%{label}"
                                    "<extra></extra>"
                                ),
                            )
                        ]
                    )

                    # -------------------------------
                    # CENTER TEXT
                    # -------------------------------

                    fig_category.add_annotation(
                        text=(
                            f"<b>{x['total']}</b>"
                            "<br>"
                            "<span style='font-size:11px'>"
                            "Total MOC"
                            "</span>"
                        ),
                        x=0.5,
                        y=0.5,
                        showarrow=False,
                        font=dict(
                            size=24,
                            color="#173F70"
                        ),
                        align="center",
                    )

                    fig_category.update_layout(
                        height=330,

                        margin=dict(
                            l=5,
                            r=5,
                            t=5,
                            b=45
                        ),

                        # LEGEND AT BOTTOM
                        showlegend=True,

                        legend=dict(
                            orientation="h",
                            x=0.5,
                            y=-0.08,
                            xanchor="center",
                            yanchor="top",
                            font=dict(
                                size=9
                            ),
                        ),

                        font=dict(
                            size=9
                        ),
                    )

                    st.plotly_chart(
                        fig_category,
                        use_container_width=True,
                        config={
                            "displayModeBar": False
                        },
                        key="moc_category_donut_final",
                    )

                else:

                    st.info(
                        "No MOC Category data found."
                    )

            else:

                st.info(
                    "MOC Category column not found."
                )

    # ========================================================
    # 4 — MOC REGISTER
    # ========================================================

    with moc_register_col:

        with st.container(
                border=True,
                height=390
        ):

            st.markdown(
                """
                <div style="
                    background:#07558E;
                    color:white;
                    font-size:11px;
                    font-weight:800;
                    padding:8px 10px;
                    border-radius:4px;
                    text-align:left;
                    margin-bottom:8px;
                ">
                    MOC REGISTER
                </div>
                """,
                unsafe_allow_html=True,
            )

            # ------------------------------------------------
            # CREATE MOC REGISTER DATA
            # ------------------------------------------------

            register_df = make_moc_register(moc)

            if register_df.empty:

                st.info("No MOC records found.")

            else:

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
                    height=315,

                    column_config={

                        "MOC No.": st.column_config.TextColumn(
                            "MOC No.",
                            width="medium"
                        ),

                        "Description": st.column_config.TextColumn(
                            "Description",
                            width="large"
                        ),

                        "Type": st.column_config.TextColumn(
                            "Type",
                            width="small"
                        ),

                        "Status": st.column_config.TextColumn(
                            "Status",
                            width="small"
                        ),

                        "Remarks": st.column_config.TextColumn(
                            "Remarks",
                            width="small"
                        ),
                    },
                )


# ============================================================
# ROW 2 — PSSR / INCIDENT / TRAINING
# ============================================================

a, b, c = st.columns(
    [1.20, 1.40, 1.40],
    gap="small"
)

# ============================================================
# 5 — PSSR
# ============================================================

with a:
    with st.container(
            border=True,
            height=460
    ):

        show_module_title(
            "",
            "",
            "PRE-STARTUP SAFETY REVIEW (PSSR)"
        )

        # --------------------------------------------------------
        # FIND PSSR STATUS COLUMN
        # --------------------------------------------------------
        pssr_status_col = find_col(
            pssr,
            [
                "Overdue/Pending/Completed",
                "Overdue / Pending / Completed",
                "Overdue Pending Completed",
                "Status",
                "Current Status"
            ]
        )

        # --------------------------------------------------------
        # CALCULATE PSSR STATUS COUNTS
        # --------------------------------------------------------
        if pssr is None or pssr.empty:

            total_pssr = 0
            completed_pssr = 0
            pending_pssr = 0
            overdue_pssr = 0

        else:

            total_pssr = len(pssr)

            if pssr_status_col is not None:

                pssr_status = (
                    pssr[pssr_status_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.casefold()
                )

                completed_pssr = int(
                    pssr_status.str.contains(
                        "completed",
                        na=False
                    ).sum()
                )

                pending_pssr = int(
                    pssr_status.str.contains(
                        "pending",
                        na=False
                    ).sum()
                )

                overdue_pssr = int(
                    pssr_status.str.contains(
                        "overdue",
                        na=False
                    ).sum()
                )

            else:

                completed_pssr = 0
                pending_pssr = 0
                overdue_pssr = 0

        # --------------------------------------------------------
        # KPI CARDS
        # --------------------------------------------------------
        show_metric_row([
            ("TOTAL", total_pssr),
            ("COMPLETED", completed_pssr),
            ("PENDING", pending_pssr),
            ("OVERDUE", overdue_pssr),
        ])

        # --------------------------------------------------------
        # PSSR REGISTER
        # --------------------------------------------------------
        show_register(
            "PSSR REGISTER",
            pssr,
            [
                "PSSR No.",
                "PSSR No",
                "PSSR ID",
                "ID"
            ],
            [
                "PSSR Description",
                "Description",
                "PSSR Name"
            ],
            [
                "Overdue/Pending/Completed",
                "Overdue / Pending / Completed",
                "Status",
                "Current Status"
            ],
        )

# ============================================================
# 6 — PROCESS SAFETY INCIDENT
# ============================================================

with b:
    with st.container(
            border=True,
            height=460
    ):

        show_module_title(
            "",
            "",
            "PROCESS SAFETY INCIDENT"
        )

        # ----------------------------------------------------
        # COLUMN MAPPING
        # B = Department → Total Incidents
        # F = Incident Classification
        # G = Incident Level
        # J = Investigation Status
        # ----------------------------------------------------

        if len(incident.columns) >= 2:
            department_col = incident.columns[1]
        else:
            department_col = None

        if len(incident.columns) >= 6:
            classification_col = incident.columns[5]
        else:
            classification_col = find_col(
                incident,
                [
                    "Incident Classification",
                    "Incident classification",
                    "Classification",
                ]
            )

        if len(incident.columns) >= 7:
            level_col = incident.columns[6]
        else:
            level_col = find_col(
                incident,
                [
                    "Incident Level",
                    "Incident level",
                    "Level",
                ]
            )

        if len(incident.columns) >= 10:
            investigation_status_col = (
                incident.columns[9]
            )
        else:
            investigation_status_col = find_col(
                incident,
                [
                    "Investigation status",
                    "Investigation Status",
                    "Investigation",
                    "Status",
                ]
            )

        # ----------------------------------------------------
        # TOTAL INCIDENTS — COLUMN B
        # ----------------------------------------------------

        total_incidents = 0

        if (
                department_col
                and not incident.empty
        ):
            department_values = (
                incident[department_col]
                .fillna("")
                .astype(str)
                .str.strip()
            )

            total_incidents = (
                department_values
                .replace(
                    [
                        "",
                        "-",
                        "nan",
                        "None"
                    ],
                    pd.NA
                )
                .notna()
                .sum()
            )

        # ----------------------------------------------------
        # INVESTIGATION STATUS — COLUMN J
        # ----------------------------------------------------

        investigation_completed = 0
        investigation_pending = 0

        if (
                investigation_status_col
                and not incident.empty
        ):
            investigation_values = (
                incident[
                    investigation_status_col
                ]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
            )

            investigation_completed = (
                investigation_values
                .isin(
                    [
                        "completed",
                        "complete",
                        "closed",
                        "done",
                    ]
                )
                .sum()
            )

            investigation_pending = (
                investigation_values
                .isin(
                    [
                        "pending",
                        "ongoing",
                        "open",
                        "in progress",
                        "in-progress",
                    ]
                )
                .sum()
            )

        # ----------------------------------------------------
        # COMPACT KPI CARDS
        # ----------------------------------------------------

        m1, m2, m3 = st.columns(
            [1, 1, 1],
            gap="xxsmall"
        )

        with m1:
            show_kpi_card(
                "TOTAL",
                int(total_incidents)
            )

        with m2:
            show_kpi_card(
                "INVESTIGATION COMPLETED",
                int(investigation_completed)
            )

        with m3:
            show_kpi_card(
                "INVESTIGATION PENDING",
                int(investigation_pending)
            )

        # ====================================================
        # TWO PSI GRAPHS
        # ====================================================

        p1, p2 = st.columns(
            2,
            gap="small"
        )

        # ====================================================
        # CLASSIFICATION-WISE
        # ====================================================

        with p1:

            st.caption(
                "CLASSIFICATION-WISE DISTRIBUTION"
            )

            if (
                    classification_col
                    and not incident.empty
            ):

                classification_values = (
                    incident[
                        classification_col
                    ]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.lower()
                )

                classification_values = (
                    classification_values[
                        ~classification_values.isin(
                            [
                                "",
                                "-",
                                "nan",
                                "none"
                            ]
                        )
                    ]
                )

                # ------------------------------------------------
                # STANDARDIZE CLASSIFICATION
                # Serious must be checked FIRST
                # ------------------------------------------------

                classification_values = (
                    classification_values.map(
                        lambda x:
                        "Serious Process Incident"
                        if (
                                "serious" in x
                                and "process" in x
                                and "incident" in x
                        )
                        else
                        "Process Incident"
                        if (
                                "process" in x
                                and "incident" in x
                        )
                        else
                        "Near Miss"
                        if (
                                "near" in x
                                and "miss" in x
                        )
                        else x.title()
                    )
                )

                classification_counts = (
                    classification_values
                    .value_counts()
                )

                classification_order = [
                    "Near Miss",
                    "Process Incident",
                    "Serious Process Incident",
                ]

                classification_counts = (
                    classification_counts
                    .reindex(
                        classification_order,
                        fill_value=0
                    )
                )

                classification_counts = (
                    classification_counts[
                        classification_counts > 0
                        ]
                )

                if not classification_counts.empty:

                    fig_class = go.Figure()

                    fig_class.add_trace(
                        go.Bar(
                            x=classification_counts.values,
                            y=classification_counts.index,
                            orientation="h",
                            width=0.50,
                            text=classification_counts.values,
                            textposition="outside",

                            marker=dict(
                                color=[
                                    "#0751a5"
                                    if x == "Near Miss"
                                    else "#e31b23"
                                    if x == "Process Incident"
                                    else "#808080"
                                    for x
                                    in classification_counts.index
                                ]
                            ),

                            hovertemplate=(
                                "%{y}: %{x}"
                                "<extra></extra>"
                            ),
                        )
                    )

                    fig_class.update_layout(
                        height=180,
                        margin=dict(
                            l=5,
                            r=25,
                            t=5,
                            b=5
                        ),
                        showlegend=False,
                        font=dict(size=9),

                        xaxis=dict(
                            title=None,
                            dtick=1,
                            showgrid=True,
                            gridcolor="#e1e7ef",
                            zeroline=False,
                        ),

                        yaxis=dict(
                            title=None,
                            autorange="reversed",
                        ),

                        plot_bgcolor="white",
                        paper_bgcolor="white",
                    )

                    st.plotly_chart(
                        fig_class,
                        use_container_width=True,
                        config={
                            "displayModeBar": False
                        },
                        key="psi_classification_chart",
                    )

                else:

                    st.info(
                        "No incident classification data."
                    )

            else:

                st.info(
                    "Incident Classification column not found."
                )

        # ====================================================
        # LEVEL-WISE
        # ====================================================

        with p2:

            st.caption(
                "LEVEL-WISE DISTRIBUTION"
            )

            if (
                    level_col
                    and not incident.empty
            ):

                level_values = (
                    incident[level_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .str.lower()
                )

                level_values = (
                    level_values[
                        ~level_values.isin(
                            [
                                "",
                                "-",
                                "nan",
                                "none"
                            ]
                        )
                    ]
                )

                level_values = (
                    level_values.map(
                        lambda x:
                        "Level 1"
                        if "level 1" in x
                        else
                        "Level 2"
                        if "level 2" in x
                        else
                        "Level 3"
                        if "level 3" in x
                        else
                        "Level 4"
                        if "level 4" in x
                        else x.title()
                    )
                )

                level_counts = (
                    level_values
                    .value_counts()
                )

                level_order = [
                    "Level 1",
                    "Level 2",
                    "Level 3",
                    "Level 4",
                ]

                level_counts = (
                    level_counts
                    .reindex(
                        level_order,
                        fill_value=0
                    )
                )

                level_counts = (
                    level_counts[
                        level_counts > 0
                        ]
                )

                if not level_counts.empty:

                    fig_level = go.Figure()

                    fig_level.add_trace(
                        go.Bar(
                            x=level_counts.values,
                            y=level_counts.index,
                            orientation="h",
                            width=0.50,
                            text=level_counts.values,
                            textposition="outside",

                            marker=dict(
                                color=[
                                    "#0751a5"
                                    if x == "Level 1"
                                    else "#e31b23"
                                    if x == "Level 2"
                                    else "#808080"
                                    if x == "Level 3"
                                    else "#173f70"
                                    for x
                                    in level_counts.index
                                ]
                            ),

                            hovertemplate=(
                                "%{y}: %{x}"
                                "<extra></extra>"
                            ),
                        )
                    )

                    fig_level.update_layout(
                        height=180,
                        margin=dict(
                            l=5,
                            r=25,
                            t=5,
                            b=5
                        ),
                        showlegend=False,
                        font=dict(size=9),

                        xaxis=dict(
                            title=None,
                            dtick=1,
                            showgrid=True,
                            gridcolor="#e1e7ef",
                            zeroline=False,
                        ),

                        yaxis=dict(
                            title=None,
                            autorange="reversed",
                        ),

                        plot_bgcolor="white",
                        paper_bgcolor="white",
                    )

                    st.plotly_chart(
                        fig_level,
                        use_container_width=True,
                        config={
                            "displayModeBar": False
                        },
                        key="psi_level_chart",
                    )

                else:

                    st.info(
                        "No incident level data."
                    )

            else:

                st.info(
                    "Incident Level column not found."
                )

# ============================================================
# 7 — TRAINING
# ============================================================

with c:
    with st.container(
            border=True,
            height=460
    ):

        show_module_title(
            "",
            "",
            "TRAINING"
        )

        if (
                training is None
                or training.empty
        ):

            st.info(
                "No training data found."
            )

        else:

            tr = training.copy()

            # ------------------------------------------------
            # FIND COLUMNS
            # ------------------------------------------------

            process_col = find_col(
                tr,
                ["Process"]
            )

            department_col = find_col(
                tr,
                ["Departments"]
            )

            total_l08_col = find_col(
                tr,
                [
                    "Total Employees (L08 & Above)"
                ]
            )

            total_below_l08_col = find_col(
                tr,
                [
                    "Total Employees (Below L08)"
                ]
            )

            total_associates_col = find_col(
                tr,
                [
                    "Total Associates"
                ]
            )

            total_contractual_col = find_col(
                tr,
                [
                    "Total Contractual Workers"
                ]
            )

            completed_l08_col = find_col(
                tr,
                [
                    "Completed Training (L08 & Above)"
                ]
            )

            completed_below_l08_col = find_col(
                tr,
                [
                    "Completed Training (Below L08)"
                ]
            )

            completed_associates_col = find_col(
                tr,
                [
                    "Completed Training (Associates)"
                ]
            )

            completed_contractual_col = find_col(
                tr,
                [
                    "Completed Training (Contracts)"
                ]
            )

            required_columns = [
                process_col,
                total_l08_col,
                total_below_l08_col,
                total_associates_col,
                total_contractual_col,
                completed_l08_col,
                completed_below_l08_col,
                completed_associates_col,
                completed_contractual_col,
            ]

            if any(
                    col is None
                    for col in required_columns
            ):

                st.error(
                    "Training Google Sheet column mapping error."
                )

            else:

                def to_number(series):

                    return pd.to_numeric(
                        series
                        .astype(str)
                        .str.replace(
                            ",",
                            "",
                            regex=False
                        )
                        .str.replace(
                            "%",
                            "",
                            regex=False
                        )
                        .str.strip(),
                        errors="coerce"
                    )


                # ------------------------------------------------
                # BUILD HEATMAP DATA
                # ------------------------------------------------

                heatmap_df = pd.DataFrame()

                # ============================================================
                # TRAINING - ALL DEPARTMENTS CONSOLIDATED
                # ============================================================

                # Convert all employee/count columns to numbers
                tr["__TOTAL_L08"] = to_number(tr[total_l08_col])
                tr["__TOTAL_BELOW"] = to_number(tr[total_below_l08_col])
                tr["__TOTAL_ASSOC"] = to_number(tr[total_associates_col])
                tr["__TOTAL_CONTRACT"] = to_number(tr[total_contractual_col])

                tr["__DONE_L08"] = to_number(tr[completed_l08_col])
                tr["__DONE_BELOW"] = to_number(tr[completed_below_l08_col])
                tr["__DONE_ASSOC"] = to_number(tr[completed_associates_col])
                tr["__DONE_CONTRACT"] = to_number(tr[completed_contractual_col])

                # Combine ALL departments for each module
                summary = (
                    tr.groupby(process_col, dropna=True)[
                        [
                            "__TOTAL_L08",
                            "__TOTAL_BELOW",
                            "__TOTAL_ASSOC",
                            "__TOTAL_CONTRACT",
                            "__DONE_L08",
                            "__DONE_BELOW",
                            "__DONE_ASSOC",
                            "__DONE_CONTRACT",
                        ]
                    ]
                    .sum()
                    .reset_index()
                )

                # Module name
                summary["Module"] = (
                    summary[process_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )

                # Calculate consolidated percentage
                summary["L08 & Above"] = (
                    summary["__DONE_L08"]
                    .div(summary["__TOTAL_L08"].replace(0, float("nan")))
                    .mul(100)
                )

                summary["Below L08"] = (
                    summary["__DONE_BELOW"]
                    .div(summary["__TOTAL_BELOW"].replace(0, float("nan")))
                    .mul(100)
                )

                summary["Associates"] = (
                    summary["__DONE_ASSOC"]
                    .div(summary["__TOTAL_ASSOC"].replace(0, float("nan")))
                    .mul(100)
                )

                summary["Contractual"] = (
                    summary["__DONE_CONTRACT"]
                    .div(summary["__TOTAL_CONTRACT"].replace(0, float("nan")))
                    .mul(100)
                )

                # Remove blank modules
                summary = summary[
                    summary["Module"] != ""
                    ].copy()

                # Final table - SAME FORMAT
                heatmap_df = summary[
                    [
                        "Module",
                        "L08 & Above",
                        "Below L08",
                        "Associates",
                        "Contractual",
                    ]
                ].copy()

                heatmap_df = heatmap_df[
                    heatmap_df["Module"]
                    .str.strip() != ""
                    ].copy()

                # ------------------------------------------------
                # MODULE ORDER
                # ------------------------------------------------

                module_order = [
                    "PSM GA",
                    "PT",
                    "PHA",
                    "MOC",
                    "OP",
                    "BOWTIE",
                    "PSSR",
                    "LOPA",
                    "MIQA",
                ]

                heatmap_df["_order"] = (
                    heatmap_df["Module"]
                    .apply(
                        lambda x:
                        module_order.index(x)
                        if x in module_order
                        else 999
                    )
                )

                heatmap_df = (
                    heatmap_df
                    .sort_values(
                        ["_order", "Module"]
                    )
                    .drop(
                        columns="_order"
                    )
                )

                # ------------------------------------------------
                # DISPLAY DATA
                # ------------------------------------------------

                display_df = heatmap_df.copy()

                percentage_columns = [
                    "L08 & Above",
                    "Below L08",
                    "Associates",
                    "Contractual",
                ]

                for column in percentage_columns:
                    display_df[column] = (
                        display_df[column]
                        .apply(
                            lambda x:
                            "—"
                            if pd.isna(x)
                            else f"{x:.2f}%"
                        )
                    )


                # ------------------------------------------------
                # HEATMAP STYLE
                # ------------------------------------------------

                def heatmap_style(column):

                    styles = []

                    for value in column:

                        numeric = pd.to_numeric(
                            str(value)
                            .replace("%", ""),
                            errors="coerce"
                        )

                        if pd.isna(numeric):

                            styles.append(
                                "background-color:#ffffff;"
                                "color:#8a97a5;"
                                "text-align:center;"
                            )

                        else:

                            numeric = max(
                                0,
                                min(
                                    100,
                                    float(numeric)
                                )
                            )

                            if numeric <= 50:

                                ratio = numeric / 50

                                red = 255

                                green = int(
                                    220
                                    + (
                                            25 * ratio
                                    )
                                )

                                blue = int(
                                    220
                                    - (
                                            70 * ratio
                                    )
                                )

                            else:

                                ratio = (
                                                numeric - 50
                                        ) / 50

                                red = int(
                                    255
                                    - (
                                            55 * ratio
                                    )
                                )

                                green = 245

                                blue = int(
                                    150
                                    + (
                                            45 * ratio
                                    )
                                )

                            styles.append(
                                f"background-color:"
                                f"rgb({red},{green},{blue});"
                                "color:#173f70;"
                                "font-weight:700;"
                                "text-align:center;"
                            )

                    return styles


                styled_df = (
                    display_df.style
                    .apply(
                        heatmap_style,
                        subset=percentage_columns,
                        axis=0,
                    )
                    .set_properties(
                        subset=["Module"],
                        **{
                            "font-weight": "700",
                            "color": "#173f70",
                            "text-align": "left",
                        }
                    )
                    .set_properties(
                        **{
                            "font-size": "10px",
                            "border": "1px solid #d6e1eb",
                        }
                    )
                    .set_table_styles(
                        [
                            {
                                "selector": "th",
                                "props": [
                                    (
                                        "background-color",
                                        "#073f7c"
                                    ),
                                    (
                                        "color",
                                        "white"
                                    ),
                                    (
                                        "font-weight",
                                        "700"
                                    ),
                                    (
                                        "text-align",
                                        "center"
                                    ),
                                    (
                                        "font-size",
                                        "10px"
                                    ),
                                ],
                            }
                        ]
                    )
                )

                st.dataframe(
                    styled_df,
                    use_container_width=True,
                    hide_index=True,
                    height=380,
                    key="bf_training_heatmap",
                )

# ============================================================
# ROW 3 — SOC / SOL + AUDIT
# ============================================================
a, b = st.columns(
    [1, 1],
    gap="small"
)
# ============================================================
# 8 — SOC / SOL DEVIATION
# ============================================================

with a:
    with st.container(
            border=True,
            height=430
    ):

        show_module_title(
            "",
            "",
            "SOC / SOL DEVIATION"
        )

        soc_data = clean_dataframe(soc) if soc is not None else pd.DataFrame()

        if soc_data.empty:
            st.info("No SOC / SOL data available.")

        else:

            # ----------------------------------------------------
            # FIND COLUMNS
            # ----------------------------------------------------
            month_col = find_col(
                soc_data,
                ["Month"]
            )

            dept_col = find_col(
                soc_data,
                ["Department", "Dept"]
            )

            soc_col = find_col(
                soc_data,
                [
                    "SOC Deviation",
                    "SOC Deviation Nos.",
                    "SOC Deviation No.",
                    "SOC"
                ]
            )

            sol_col = find_col(
                soc_data,
                [
                    "SOL Deviation",
                    "SOL Deviation Nos.",
                    "SOL Deviation No.",
                    "SOL"
                ]
            )

            if month_col is None or soc_col is None or sol_col is None:

                st.error(
                    "SOC / SOL columns not found in the sheet."
                )

            else:

                df_socsol = soc_data.copy()

                # ------------------------------------------------
                # DEPARTMENT FILTER
                # ------------------------------------------------
                if (
                        selected_department != "All Departments"
                        and dept_col is not None
                ):
                    df_socsol = filter_selected_department(
                        df_socsol,
                        selected_department
                    )

                # ------------------------------------------------
                # CONVERT NUMERIC VALUES
                # ------------------------------------------------
                df_socsol["_SOC_VALUE"] = pd.to_numeric(
                    df_socsol[soc_col],
                    errors="coerce"
                ).fillna(0)

                df_socsol["_SOL_VALUE"] = pd.to_numeric(
                    df_socsol[sol_col],
                    errors="coerce"
                ).fillna(0)

                # ------------------------------------------------
                # KPI TOTALS
                # ------------------------------------------------
                total_soc = int(
                    df_socsol["_SOC_VALUE"].sum()
                )

                total_sol = int(
                    df_socsol["_SOL_VALUE"].sum()
                )

                show_metric_row([
                    ("TOTAL SOC DEVIATION", total_soc),
                    ("TOTAL SOL DEVIATION", total_sol),
                ])

                # =================================================
                # MONTH-WISE DATA
                # =================================================

                month_map = {
                    "Apr-26": "April-26",
                    "May-26": "May-26",
                    "Jun-26": "June-26",
                    "Jul-26": "July-26",
                    "Aug-26": "August-26",
                    "Sep-26": "September-26",
                    "Oct-26": "October-26",
                    "Nov-26": "November-26",
                    "Dec-26": "December-26",
                    "Jan-27": "January-27",
                    "Feb-27": "February-27",
                    "Mar-27": "March-27",
                }

                fy_months = [
                    "April-26",
                    "May-26",
                    "June-26",
                    "July-26",
                    "August-26",
                    "September-26",
                    "October-26",
                    "November-26",
                    "December-26",
                    "January-27",
                    "February-27",
                    "March-27",
                ]

                df_socsol["_MONTH"] = (
                    df_socsol[month_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                    .replace(month_map)
                )

                # ------------------------------------------------
                # GROUP MONTH-WISE
                # ------------------------------------------------
                monthly = (
                    df_socsol
                    .groupby("_MONTH", as_index=False)
                    [
                        [
                            "_SOC_VALUE",
                            "_SOL_VALUE"
                        ]
                    ]
                    .sum()
                )

                # ------------------------------------------------
                # KEEP FY MONTH ORDER
                # ------------------------------------------------
                monthly["_ORDER"] = monthly["_MONTH"].apply(
                    lambda x:
                    fy_months.index(x)
                    if x in fy_months
                    else 999
                )

                monthly = (
                    monthly
                    .sort_values("_ORDER")
                    .drop(columns="_ORDER")
                )

                # =================================================
                # GRAPH
                # =================================================

                fig_socsol = go.Figure()

                fig_socsol.add_trace(
                    go.Scatter(
                        x=monthly["_MONTH"],
                        y=monthly["_SOC_VALUE"],
                        mode="lines+markers+text",
                        name="SOC Deviation",

                        text=[
                            str(int(v)) if v > 0 else ""
                            for v in monthly["_SOC_VALUE"]
                        ],

                        textposition="top center",

                        line=dict(
                            width=3
                        ),

                        marker=dict(
                            size=7
                        ),

                        hovertemplate=(
                            "<b>SOC Deviation</b><br>"
                            "Month: %{x}<br>"
                            "Count: %{y}"
                            "<extra></extra>"
                        )
                    )
                )

                fig_socsol.add_trace(
                    go.Scatter(
                        x=monthly["_MONTH"],
                        y=monthly["_SOL_VALUE"],
                        mode="lines+markers+text",
                        name="SOL Deviation",

                        text=[
                            str(int(v)) if v > 0 else ""
                            for v in monthly["_SOL_VALUE"]
                        ],

                        textposition="top center",

                        line=dict(
                            width=3
                        ),

                        marker=dict(
                            size=7
                        ),

                        hovertemplate=(
                            "<b>SOL Deviation</b><br>"
                            "Month: %{x}<br>"
                            "Count: %{y}"
                            "<extra></extra>"
                        )
                    )
                )

                # ------------------------------------------------
                # DYNAMIC Y-AXIS
                # ------------------------------------------------
                max_value = max(
                    monthly["_SOC_VALUE"].max(),
                    monthly["_SOL_VALUE"].max(),
                    1
                )

                if max_value <= 10:
                    y_dtick = 1
                elif max_value <= 50:
                    y_dtick = 5
                elif max_value <= 100:
                    y_dtick = 10
                else:
                    y_dtick = 20

                fig_socsol.update_layout(

                    height=300,

                    margin=dict(
                        l=50,
                        r=20,
                        t=55,
                        b=60
                    ),

                    title=dict(
                        text=(
                            "MONTH-WISE DISTRIBUTION "
                            "OF SOC / SOL DEVIATION"
                        ),
                        x=0.5,
                        xanchor="center",
                        font=dict(
                            size=14,
                            color="#173f70"
                        )
                    ),

                    xaxis=dict(
                        title="Month",
                        categoryorder="array",
                        categoryarray=fy_months,
                        tickangle=-45,
                        showgrid=False
                    ),

                    yaxis=dict(
                        title="No. of Deviations",
                        rangemode="tozero",
                        dtick=y_dtick,
                        range=[0, max_value + (y_dtick * 1.5)],
                        showgrid=True,
                        gridcolor="#e1e8ef",
                        automargin=True
                    ),

                    legend=dict(
                        orientation="v",
                        x=0.80,
                        y=1.08,
                        xanchor="left",
                        yanchor="top",
                        font=dict(size=9)
                    ),

                    plot_bgcolor="white",
                    paper_bgcolor="white",

                    hovermode="x unified"
                )

                st.plotly_chart(
                    fig_socsol,
                    use_container_width=True,
                    config={
                        "displayModeBar": False
                    },
                    key="soc_sol_monthwise_graph"
                )

# ============================================================
# 9 — AUDIT / COMPLIANCE
# ============================================================

with b:
    with st.container(
            border=True,
            height=430
    ):

        show_module_title(
            "",
            "",
            "AUDIT / COMPLIANCE"
        )

        # ========================================================
        # AUDIT KPI SUMMARY
        # ========================================================

        # TOTAL NO. OF AUDIT DONE = records with a valid Audit Date
        # PENDING FOR AUDIT = records without a valid Audit Date
        total_audit_done = 0
        pending_audit = 0

        if audit is not None and not audit.empty:
            audit_date_for_kpi = find_col(
                audit,
                [
                    "Audit Date",
                    "Last Audit Date",
                    "Date",
                ],
            )

            if audit_date_for_kpi:
                audit_dates = pd.to_datetime(
                    audit[audit_date_for_kpi],
                    errors="coerce",
                )
                total_audit_done = int(audit_dates.notna().sum())
                pending_audit = int(audit_dates.isna().sum())
            else:
                pending_audit = int(len(audit))

        ak1, ak2 = st.columns(2, gap="xxsmall")

        with ak1:
            show_kpi_card(
                "TOTAL NO. OF AUDIT DONE",
                total_audit_done
            )

        with ak2:
            show_kpi_card(
                "PENDING FOR AUDIT",
                pending_audit
            )

        # ========================================================
        # AUDIT / COMPLIANCE REGISTER
        # ========================================================

        st.markdown(
            '<div class="section-title">AUDIT / COMPLIANCE REGISTER</div>',
            unsafe_allow_html=True,
        )

        if audit is None or audit.empty:
            st.info("No audit records available.")
        else:
            audit_sno_col = find_col(
                audit,
                [
                    "S.No.",
                    "S.No",
                    "Sr No",
                    "Sr. No",
                    "Serial No",
                    "S No",
                ],
            )

            audit_dept_col = find_col(
                audit,
                [
                    "Department",
                    "Dept",
                    "Department Name",
                ],
            )

            audit_date_col = find_col(
                audit,
                [
                    "Audit Date",
                    "Last Audit Date",
                    "Date",
                ],
            )

            audit_score_col = find_col(
                audit,
                [
                    "Audit Score",
                    "Score",
                    "Audit Compliance",
                    "Compliance",
                    "Compliance %",
                    "Percentage",
                ],
            )

            # The live Google Sheet stores the uploaded audit files in the
            # separate "Audit Report" column (column E).
            audit_report_col = find_col(
                audit,
                [
                    "Audit Report",
                    "Audit Report Link",
                    "Report",
                ],
            )

            register_df = pd.DataFrame(index=audit.index)

            if audit_sno_col:
                register_df["S.No."] = audit[audit_sno_col].fillna("").astype(str).str.strip()
            else:
                register_df["S.No."] = range(1, len(audit) + 1)

            if audit_dept_col:
                register_df["Department"] = audit[audit_dept_col].fillna("").astype(str).str.strip()
            else:
                register_df["Department"] = ""

            if audit_date_col:
                register_df["Audit Date"] = audit[audit_date_col].fillna("").astype(str).str.strip()
            else:
                register_df["Audit Date"] = ""

            if audit_score_col:
                register_df["Audit Score"] = audit[audit_score_col].fillna("").astype(str).str.strip()
            else:
                register_df["Audit Score"] = ""

            # IMPORTANT:
            # The sheet screenshot shows the uploaded files under "Audit Report",
            # not under "Compliance Report". Keep the displayed file name from
            # the sheet and use the extracted live URL when one is available.
            if audit_report_col:
                register_df["Audit Report"] = (
                    audit[audit_report_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )
            else:
                register_df["Audit Report"] = ""

            if "__COMPLIANCE_REPORT_URL" in audit.columns:
                register_df["__REPORT_URL"] = (
                    audit["__COMPLIANCE_REPORT_URL"]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )
            else:
                register_df["__REPORT_URL"] = ""

            # --------------------------------------------------------
            # AUDIT REPORT BUTTONS / FILE NAMES
            # --------------------------------------------------------
            rows_html = []

            for _, row in register_df.iterrows():
                report_name = str(row.get("Audit Report", "")).strip()
                report_url = str(row.get("__REPORT_URL", "")).strip()

                if report_url.startswith(("http://", "https://")):
                    report_cell = (
                        f'<a href="{report_url}" target="_blank" rel="noopener noreferrer" '
                        'style="display:inline-block;padding:4px 10px;'
                        'background:#07518b;color:#ffffff !important;border-radius:4px;'
                        'text-decoration:none;font-weight:700;font-size:9px;">'
                        'VIEW AUDIT REPORT ↗</a>'
                    )
                elif report_name and report_name.lower() not in {"nan", "none"}:
                    # Rich-text links from Google Sheets can sometimes lose the URL
                    # during export. Still show the actual report name instead of
                    # incorrectly displaying "Not attached".
                    report_cell = (
                        f'<span style="color:#0067c5;font-weight:700;font-size:9px;">'
                        f'{report_name}</span>'
                    )
                else:
                    report_cell = '<span style="color:#9aa7b3;font-size:9px;">Not attached</span>'

                rows_html.append(
                    f"""
                    <tr>
                        <td>{row['S.No.']}</td>
                        <td>{row['Department']}</td>
                        <td>{row['Audit Date']}</td>
                        <td>{row['Audit Score']}</td>
                        <td>{report_cell}</td>
                    </tr>
                    """
                )

            # Use a real HTML component so the live SharePoint/Google-sheet
            # hyperlink remains an actual clickable button.
            audit_table_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
            <style>
                html, body {{
                    margin:0; padding:0; background:transparent;
                    font-family:Arial, Helvetica, sans-serif;
                }}
                .audit-register-wrap {{
                    width:100%; max-height:400px; overflow-y:auto;
                    border:1px solid #d5e0e8; border-radius:4px;
                    background:#ffffff;
                }}
                table {{
                    width:100%; border-collapse:collapse; table-layout:fixed;
                    font-size:9px; color:#173f70;
                }}
                th {{
                    position:sticky; top:0; z-index:2;
                    background:#f3f7fa; color:#627689;
                    font-weight:800; text-align:left;
                    padding:5px 8px; border-bottom:1px solid #d5e0e8;
                    line-height:1.1;
                }}
                td {{
                    padding:5px 8px; border-bottom:1px solid #e1e8ee;
                    line-height:1.1;
                    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
                }}
                th:nth-child(1), td:nth-child(1) {{ width:8%; }}
                th:nth-child(2), td:nth-child(2) {{ width:24%; }}
                th:nth-child(3), td:nth-child(3) {{ width:18%; }}
                th:nth-child(4), td:nth-child(4) {{ width:17%; }}
                th:nth-child(5), td:nth-child(5) {{ width:33%; }}
                .report-btn {{
                    display:inline-block; padding:4px 10px;
                    background:#07518b; color:#ffffff !important;
                    border-radius:4px; text-decoration:none !important;
                    font-weight:700; font-size:9px; cursor:pointer;
                }}
                .report-btn:hover {{ background:#063e70; }}
            </style>
            </head>
            <body>
                <div class="audit-register-wrap">
                    <table>
                        <thead>
                            <tr>
                                <th>S.No.</th>
                                <th>Department</th>
                                <th>Audit Date</th>
                                <th>Audit Score</th>
                                <th>Audit Report</th>
                            </tr>
                        </thead>
                        <tbody>
                            {''.join(rows_html)}
                        </tbody>
                    </table>
                </div>
            </body>
            </html>
            """

            st.components.v1.html(
                audit_table_html,
                height=305,
                scrolling=False,
            )

# ============================================================
# 10 — INTERLOCK BYPASS
# ============================================================

with st.container(border=True):
    show_module_title(
        "",
        "",
        "INTERLOCK BYPASS"
    )

    # ------------------------------------------------------------
    # PREPARE LIVE INTERLOCK REGISTER
    # ------------------------------------------------------------
    interlock_data = clean_dataframe(interlock)

    sno_col = find_col(
        interlock_data,
        ["S.No.", "S No", "S.No", "Serial No", "Sr No", "Sr. No."]
    )
    department_col = find_col(
        interlock_data,
        ["Department", "Departments", "Dept", "Department Name"]
    )
    description_col = find_col(
        interlock_data,
        ["Interlock Description", "Interlock Details", "Description"]
    )
    bypassed_date_col = find_col(
        interlock_data,
        ["Date Bypassed", "Bypassed Date", "Date of Bypass"]
    )
    status_col = find_col(
        interlock_data,
        [
            "Present Status / Action Required",
            "Present Status",
            "Status / Action Required",
            "Status",
        ]
    )

    if interlock_data.empty:
        pending_interlock = pd.DataFrame()

    else:
        # Keep only actual register rows using S.No.
        if sno_col:
            sno_numeric = pd.to_numeric(
                interlock_data[sno_col],
                errors="coerce",
            )
            valid_rows = sno_numeric.notna()
            interlock_data = interlock_data.loc[valid_rows].copy()

            # Protect against accidental duplicate rows from the source.
            interlock_data["__sno_numeric"] = sno_numeric.loc[valid_rows]
            interlock_data = (
                interlock_data
                .drop_duplicates(subset=["__sno_numeric"], keep="first")
                .drop(columns=["__sno_numeric"])
            )

        # Only records currently due for normalization are pending.
        if status_col:
            status_values = (
                interlock_data[status_col]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
            )

            pending_mask = status_values.str.contains(
                r"due\s*for\s*normalization|normalization\s*pending",
                case=False,
                regex=True,
                na=False,
            )
            pending_interlock = interlock_data.loc[pending_mask].copy()
        else:
            pending_interlock = interlock_data.copy()

    pending_count = len(pending_interlock)

    # ------------------------------------------------------------
    # KPI
    # ------------------------------------------------------------
    show_kpi_card(
        "NORMALIZATION PENDING",
        f"{pending_count:,}",
    )

    # ------------------------------------------------------------
    # CHART + REGISTER SIDE BY SIDE
    # ------------------------------------------------------------
    chart_col, register_col = st.columns([1.05, 1.95], gap="small")

    with chart_col:
        st.markdown(
            '<div class="section-bar">'
            'Pending for Normalization by Department'
            '</div>',
            unsafe_allow_html=True,
        )

        if pending_interlock.empty:
            st.info("No interlock is pending for normalization.")

        else:
            if department_col:
                department_values = (
                    pending_interlock[department_col]
                    .fillna("Unknown")
                    .astype(str)
                    .str.strip()
                    .replace("", "Unknown")
                )

                department_counts = (
                    pd.DataFrame({"Department": department_values})
                    .groupby("Department", as_index=False)
                    .size()
                    .rename(columns={"size": "Pending"})
                )
            else:
                department_counts = pd.DataFrame(
                    {
                        "Department": ["Unknown"],
                        "Pending": [pending_count],
                    }
                )

            fig_interlock = go.Figure(
                data=[
                    go.Pie(
                        labels=department_counts["Department"],
                        values=department_counts["Pending"],
                        hole=0.56,
                        textinfo="value",
                        textposition="inside",
                        domain=dict(x=[0.00, 0.58], y=[0.00, 1.00]),
                        insidetextorientation="horizontal",
                    )
                ]
            )

            fig_interlock.update_layout(
                height=394,
                margin=dict(l=0, r=0, t=0, b=0),
                paper_bgcolor="white",
                plot_bgcolor="white",
                legend=dict(
                    orientation="v",
                    x=0.62,
                    y=0.5,
                    xanchor="left",
                    yanchor="middle",
                    font=dict(size=9),
                ),
                annotations=[
                    dict(
                        text=f"<b>{pending_count}</b><br>Pending",
                        x=0.29,
                        y=0.50,
                        xref="paper",
                        yref="paper",
                        xanchor="center",
                        yanchor="middle",
                        showarrow=False,
                        font=dict(size=16),
                    )
                ],
            )

            st.plotly_chart(
                fig_interlock,
                use_container_width=True,
                config={"displayModeBar": False},
                key="all_department_interlock_donut",
            )

    with register_col:
        st.markdown(
            '<div class="section-bar">'
            'Interlock Bypass Register - Normalization Pending'
            '</div>',
            unsafe_allow_html=True,
        )

        if pending_interlock.empty:
            st.info("No interlock bypass is pending for normalization.")

        else:
            register_df = pd.DataFrame(index=pending_interlock.index)

            if sno_col:
                register_df["S.No."] = pd.to_numeric(
                    pending_interlock[sno_col],
                    errors="coerce",
                ).astype("Int64")
            else:
                register_df["S.No."] = range(1, len(pending_interlock) + 1)

            if department_col:
                register_df["Department"] = (
                    pending_interlock[department_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )
            else:
                register_df["Department"] = ""

            if description_col:
                register_df["Interlock Description"] = (
                    pending_interlock[description_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )
            else:
                register_df["Interlock Description"] = ""

            if bypassed_date_col:
                raw_dates = pd.to_datetime(
                    pending_interlock[bypassed_date_col],
                    errors="coerce",
                    dayfirst=True,
                )
            else:
                raw_dates = pd.Series(
                    pd.NaT,
                    index=pending_interlock.index,
                )

            today = pd.Timestamp(datetime.now(ZoneInfo("Asia/Kolkata")).date())
            days_open = (today - raw_dates.dt.normalize()).dt.days

            register_df["Date Bypassed"] = (
                raw_dates.dt.strftime("%d-%b-%Y").fillna("-")
            )
            register_df["Days Open"] = days_open.fillna(0).astype(int)

            register_df = register_df.sort_values(
                "Days Open",
                ascending=False,
            )

            st.dataframe(
                register_df,
                use_container_width=True,
                hide_index=True,
                height=394,
                column_config={
                    "S.No.": st.column_config.NumberColumn(
                        "S.No.",
                        format="%d",
                    ),
                    "Department": st.column_config.TextColumn(
                        "Department"
                    ),
                    "Interlock Description": st.column_config.TextColumn(
                        "Interlock Description"
                    ),
                    "Date Bypassed": st.column_config.TextColumn(
                        "Date Bypassed"
                    ),
                    "Days Open": st.column_config.NumberColumn(
                        "Days Open",
                        format="%d",
                    ),
                },
            )

# ============================================================
# 11 — PSM CE
# ============================================================

with st.container(border=True):
    show_module_title(
        "",
        "",
        "PSM CRITICAL EQUIPMENT NOTIFICATION"
    )

    psm_ce_data = clean_dataframe(psm_ce)

    # Actual Google Sheet columns.
    failed_col = find_col(
        psm_ce_data,
        [
            "No. of PSM CE failed (Breakdown)",
            "No. Of PSM CE Failed (Breakdown)",
            "PSM CE Failed",
            "PSM CE Failed (Breakdown)",
        ],
    )
    mech_generated_col = find_col(
        psm_ce_data,
        [
            "Compliance of PSM CE MO – Mechanical – Generated",
            "Compliance of PSM CE MO - Mechanical - Generated",
            "PSM CE MO Mechanical Generated",
        ],
    )
    mech_completed_col = find_col(
        psm_ce_data,
        [
            "Compliance of PSM CE MO – Mechanical – Completed",
            "Compliance of PSM CE MO - Mechanical - Completed",
            "PSM CE MO Mechanical Completed",
        ],
    )
    ei_generated_col = find_col(
        psm_ce_data,
        [
            "Compliance of PSM CE MO – E&I – Generated",
            "Compliance of PSM CE MO - E&I - Generated",
            "PSM CE MO E&I Generated",
        ],
    )
    ei_completed_col = find_col(
        psm_ce_data,
        [
            "Compliance of PSM CE MO – E&I – Completed",
            "Compliance of PSM CE MO - E&I - Completed",
            "PSM CE MO E&I Completed",
        ],
    )


    def numeric_total(df, column):
        if column is None or df.empty:
            return 0
        return int(
            pd.to_numeric(df[column], errors="coerce")
            .fillna(0)
            .sum()
        )


    total_psm_ce_failed = numeric_total(psm_ce_data, failed_col)
    mech_generated = numeric_total(psm_ce_data, mech_generated_col)
    mech_completed = numeric_total(psm_ce_data, mech_completed_col)
    ei_generated = numeric_total(psm_ce_data, ei_generated_col)
    ei_completed = numeric_total(psm_ce_data, ei_completed_col)

    # Short dashboard labels.
    show_metric_row([
        ("TOTAL PSM CE FAILED", total_psm_ce_failed),
        ("MECHANICAL-MAINTENANCE ORDER GENERATED", mech_generated),
        ("MECHANICAL-MAINTENANCE ORDER COMPLETED", mech_completed),
        ("E&I-MAINTENANCE ORDER GENERATED", ei_generated),
        ("E&I-MAINTENANCE ORDER COMPLETED", ei_completed),
    ])

    # --------------------------------------------------------
    # DEPARTMENT-WISE PSM CE COMPLETION PROGRESS
    # --------------------------------------------------------
    dept_col_progress = find_col(psm_ce_data, ["Department", "Dept"])
    if not psm_ce_data.empty and dept_col_progress is not None:
        progress_df = pd.DataFrame({
            "Department": psm_ce_data[dept_col_progress].fillna("").astype(str).str.strip(),
            "M Generated": pd.to_numeric(psm_ce_data[mech_generated_col], errors="coerce").fillna(
                0) if mech_generated_col else 0,
            "M Completed": pd.to_numeric(psm_ce_data[mech_completed_col], errors="coerce").fillna(
                0) if mech_completed_col else 0,
            "E&I Generated": pd.to_numeric(psm_ce_data[ei_generated_col], errors="coerce").fillna(
                0) if ei_generated_col else 0,
            "E&I Completed": pd.to_numeric(psm_ce_data[ei_completed_col], errors="coerce").fillna(
                0) if ei_completed_col else 0,
        })
        progress_df = (
            progress_df.groupby("Department", as_index=False)[
                ["M Generated", "M Completed", "E&I Generated", "E&I Completed"]
            ].sum()
        )
        progress_df = progress_df[progress_df["Department"].str.strip() != ""]

        if not progress_df.empty:
            st.markdown(
                '<div class="section-bar">PSM CE Completion Progress by Department</div>',
                unsafe_allow_html=True,
            )


            def progress_color(pct):
                # Completion status: red < 50%, amber 50-79%, green >= 80%.
                if pct < 50:
                    return "#e53935"
                if pct < 80:
                    return "#f5a623"
                return "#2e9d50"


            progress_rows = []
            for _, r in progress_df.iterrows():
                m_gen = float(r["M Generated"])
                m_comp = float(r["M Completed"])
                ei_gen = float(r["E&I Generated"])
                ei_comp = float(r["E&I Completed"])

                m_pct = (100.0 if m_gen <= 0 and m_comp > 0 else
                         0.0 if m_gen <= 0 else min(100.0, max(0.0, m_comp / m_gen * 100.0)))
                ei_pct = (100.0 if ei_gen <= 0 and ei_comp > 0 else
                          0.0 if ei_gen <= 0 else min(100.0, max(0.0, ei_comp / ei_gen * 100.0)))

                m_color = progress_color(m_pct)
                ei_color = progress_color(ei_pct)

                progress_rows.append(
                    f'<div style="display:grid;grid-template-columns:180px 1fr 52px 1fr 52px;gap:10px;align-items:center;margin:5px 0;font-family:Arial,sans-serif;font-size:10px;color:#173f70;">'
                    f'<div style="font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{r["Department"]}</div>'
                    f'<div style="height:9px;background:#e8eef3;border-radius:8px;overflow:hidden;"><div style="width:{m_pct:.1f}%;height:100%;background:{m_color};border-radius:8px;"></div></div>'
                    f'<div style="font-weight:700;text-align:right;color:{m_color};">M {m_pct:.0f}%</div>'
                    f'<div style="height:9px;background:#e8eef3;border-radius:8px;overflow:hidden;"><div style="width:{ei_pct:.1f}%;height:100%;background:{ei_color};border-radius:8px;"></div></div>'
                    f'<div style="font-weight:700;text-align:right;color:{ei_color};">E&I {ei_pct:.0f}%</div>'
                    f'</div>'
                )

            progress_html = (
                    '<div style="background:#fff;border:1px solid #d5e0e8;border-radius:5px;padding:8px 12px;">'
                    '<div style="display:grid;grid-template-columns:180px 1fr 52px 1fr 52px;gap:10px;align-items:center;'
                    'font-family:Arial,sans-serif;font-size:9px;font-weight:800;color:#627689;margin-bottom:6px;">'
                    '<div>Department</div><div>MECHANICAL MAINTENANCE ORDER</div><div></div><div>E&I MAINTENANCE ORDER</div><div></div>'
                    '</div>'
                    + ''.join(progress_rows)
                    + '</div>'
            )
            st.markdown(progress_html, unsafe_allow_html=True)

# ============================================================
# ROW 5 — BARRIER AUDIT + FAILURE DATA
# ============================================================

barrier_col, failure_col = st.columns(
    [1, 1],
    gap="small"
)

# ============================================================
# ROW 5 — BARRIER AUDIT + FAILURE DATA
# ============================================================

barrier_col, failure_col = st.columns(
    [1, 1],
    gap="small"
)

# ============================================================
# ROW 5 — BARRIER AUDIT + FAILURE DATA
# ============================================================

barrier_col, failure_col = st.columns(
    [1, 1],
    gap="small"
)

# ============================================================
# 12 — BARRIER AUDIT
# ============================================================

with barrier_col:
    with st.container(border=True, height=520):

        show_module_title(
            "",
            "",
            "(C4/C5)BARRIER AUDIT"
        )

        barrier_data = (
            clean_dataframe(loaded.get("Barrier Audit"))
            if loaded.get("Barrier Audit") is not None
            else pd.DataFrame()
        )

        if barrier_data.empty:
            st.info("No Barrier Audit data available.")

        else:
            # ----------------------------------------------------
            # COLUMN DETECTION
            # ----------------------------------------------------
            month_col = find_col(
                barrier_data,
                ["Month"]
            )

            dept_col = find_col(
                barrier_data,
                ["Department", "Dept"]
            )

            plan_col = find_col(
                barrier_data,
                [
                    "Barrier Audit Conducted (Plan)",
                    "Barrier Audit Conducted Plan",
                ],
            )

            actual_col = find_col(
                barrier_data,
                [
                    "Barrier Audit Conducted (Actual)",
                    "Barrier Audit Conducted Actual",
                ],
            )

            assessed_col = find_col(
                barrier_data,
                [
                    "Barrier Health (C4/C5) (Number) Assessed",
                    "Assessed",
                ],
            )

            unacceptable_col = find_col(
                barrier_data,
                [
                    "Barrier Health (C4/C5) (Number) Unacceptable",
                    "Unacceptable Barrier",
                    "Unacceptable",
                ],
            )

            # ----------------------------------------------------
            # APPLY EXISTING GLOBAL DEPARTMENT SELECTION
            # No separate filter is created inside this module.
            # ----------------------------------------------------
            barrier_display = barrier_data.copy()

            if selected_department != "All Departments":
                barrier_display = filter_selected_department(
                    barrier_display,
                    selected_department
                )

            # ----------------------------------------------------
            # TOTAL ASSESSED / UNACCEPTABLE
            # ----------------------------------------------------
            total_assessed = (
                int(
                    pd.to_numeric(
                        barrier_display[assessed_col],
                        errors="coerce"
                    )
                    .fillna(0)
                    .sum()
                )
                if assessed_col and not barrier_display.empty
                else 0
            )

            total_unacceptable = (
                int(
                    pd.to_numeric(
                        barrier_display[unacceptable_col],
                        errors="coerce"
                    )
                    .fillna(0)
                    .sum()
                )
                if unacceptable_col and not barrier_display.empty
                else 0
            )

            # ----------------------------------------------------
            # KPI — BARRIER HEALTH
            # ----------------------------------------------------
            show_metric_row([
                (
                    "BARRIER HEALTH ASSESSED",
                    total_assessed
                ),
                (
                    "BARRIER HEALTH UNACCEPTABLE",
                    total_unacceptable
                ),
            ])

            # ====================================================
            # GRAPH — BARRIER AUDIT CONDUCTED
            # MONTH-WISE PLAN VS ACTUAL
            # ====================================================
            if month_col and not barrier_display.empty:

                monthly_audit = pd.DataFrame()

                monthly_audit["Month"] = (
                    barrier_display[month_col]
                    .fillna("")
                    .astype(str)
                    .str.strip()
                )

                monthly_audit["Plan"] = (
                    pd.to_numeric(
                        barrier_display[plan_col],
                        errors="coerce"
                    ).fillna(0)
                    if plan_col
                    else 0
                )

                monthly_audit["Actual"] = (
                    pd.to_numeric(
                        barrier_display[actual_col],
                        errors="coerce"
                    ).fillna(0)
                    if actual_col
                    else 0
                )

                monthly_audit = monthly_audit[
                    monthly_audit["Month"] != ""
                    ]

                # Sum values month-wise
                monthly_audit = (
                    monthly_audit
                    .groupby("Month", as_index=False)[
                        ["Plan", "Actual"]
                    ]
                    .sum()
                )

                if not monthly_audit.empty:

                    # Keep chronological month order where possible
                    month_order = [
                        "Jan-26", "Feb-26", "Mar-26",
                        "Apr-26", "May-26", "Jun-26",
                        "Jul-26", "Aug-26", "Sep-26",
                        "Oct-26", "Nov-26", "Dec-26"
                    ]

                    monthly_audit["_sort"] = (
                        monthly_audit["Month"]
                        .apply(
                            lambda x:
                            month_order.index(x)
                            if x in month_order
                            else 999
                        )
                    )

                    monthly_audit = (
                        monthly_audit
                        .sort_values("_sort")
                        .drop(columns="_sort")
                    )

                    # ------------------------------------------------
                    # PLOTLY BAR CHART
                    # ------------------------------------------------
                    fig_monthly = go.Figure()

                    fig_monthly.add_trace(
                        go.Bar(
                            x=monthly_audit["Month"],
                            y=monthly_audit["Plan"],
                            name="Plan",
                            marker_color="#4f97d1",
                            text=monthly_audit["Plan"].astype(int),
                            textposition="outside",
                            cliponaxis=False,
                        )
                    )

                    fig_monthly.add_trace(
                        go.Bar(
                            x=monthly_audit["Month"],
                            y=monthly_audit["Actual"],
                            name="Actual",
                            marker_color="#f5c542",
                            text=monthly_audit["Actual"].astype(int),
                            textposition="outside",
                            cliponaxis=False,
                        )
                    )

                    fig_monthly.update_layout(
                        title=dict(
                            text="BARRIER AUDIT CONDUCTED (PLAN VS ACTUAL)",
                            x=0,
                            xanchor="left",
                            font=dict(
                                size=15,
                                color="#173f70"
                            ),
                        ),

                        barmode="group",

                        height=300,

                        margin=dict(
                            l=45,
                            r=20,
                            t=55,
                            b=50
                        ),

                        font=dict(
                            size=9,
                            color="#173f70"
                        ),

                        legend=dict(
                            orientation="h",
                            y=1.08,
                            x=1,
                            xanchor="right",
                            yanchor="bottom",
                            font=dict(size=9),
                        ),

                        xaxis=dict(
                            title="Month",
                            title_font=dict(size=10),
                            tickfont=dict(size=9),
                            showgrid=False,
                        ),

                        yaxis=dict(
                            title="Number of Audits",
                            title_font=dict(size=10),
                            tickfont=dict(size=9),
                            rangemode="tozero",
                            gridcolor="#e5edf4",
                            dtick=5,
                        ),

                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                    )

                    st.plotly_chart(
                        fig_monthly,
                        use_container_width=True,
                        config={
                            "displayModeBar": False
                        },
                    )

                else:
                    st.info(
                        "No monthly Barrier Audit data available."
                    )

# ============================================================
# 13 — FAILURE DATA
# ============================================================

with failure_col:
    with st.container(border=True, height=520):

        show_module_title(
            "",
            "",
            "PSM CRITICAL EQUIPMENT/BARRIER (C4/C5)FAILURE DETAILS"
        )

        failure_df = clean_dataframe(failure_data)

        if failure_df.empty:
            st.info("No Failure Data available.")
        else:
            f_dept_col = find_col(failure_df, ["Department", "Dept"])
            f_month_col = find_col(failure_df, ["Month"])
            f_type_col = find_col(
                failure_df,
                ["PSM CE/Barrier", "PSM CE / Barrier", "PSM CE-Barriers"],
            )
            f_name_col = find_col(failure_df, ["Name"])
            f_reason_col = find_col(
                failure_df,
                ["Reason of Failure", "Failure Reason"],
            )

            failure_register = pd.DataFrame(index=failure_df.index)
            failure_register["Department"] = failure_df[f_dept_col] if f_dept_col else "-"
            failure_register["Month"] = failure_df[f_month_col] if f_month_col else "-"
            failure_register["PSM CE/Barrier"] = failure_df[f_type_col] if f_type_col else "-"
            failure_register["Name"] = failure_df[f_name_col] if f_name_col else "-"
            failure_register["Reason of Failure"] = failure_df[f_reason_col] if f_reason_col else "-"

            # ----------------------------------------------------
            # TOTAL FAILURE COUNTS — KEEP AT TOP
            # ----------------------------------------------------
            type_counts = {"PSM CE": 0, "Barrier": 0}
            if f_type_col:
                type_series = failure_df[f_type_col].astype(str).str.strip().str.lower()
                type_counts["PSM CE"] = int((type_series == "psm ce").sum())
                type_counts["Barrier"] = int((type_series == "barrier").sum())

            total_psm_ce = type_counts["PSM CE"]
            total_barrier = type_counts["Barrier"]
            total_psm_col, total_barrier_col = st.columns(2, gap="xxsmall")

            with total_psm_col:
                show_kpi_card(
                    "PSM CE",
                    total_psm_ce
                )

            with total_barrier_col:
                show_kpi_card(
                    "BARRIER",
                    total_barrier
                )

            # ----------------------------------------------------
            # GRAPHICAL REPRESENTATION — FAILURE COUNT
            # ----------------------------------------------------
            failure_chart_col_1, failure_chart_col_2 = st.columns([0.88, 1.12], gap="small")


            def highlight_failure_type(value):
                text = str(value).strip().lower()
                if text == "psm ce":
                    return "background-color: #dbeafe; color: #173f70; font-weight: 700;"
                if text == "barrier":
                    return "background-color: #fff1cc; color: #8a5a00; font-weight: 700;"
                return ""


            failure_styled = failure_register.style.map(
                highlight_failure_type,
                subset=["PSM CE/Barrier"],
            )

            st.markdown(
                '<div class="section-bar">Failure Data Register</div>',
                unsafe_allow_html=True,
            )

            # Keep the table only as tall as its actual rows so there is no
            # unnecessary blank area inside the Failure Data table.
            failure_table_height = min(330, max(100, 38 * (len(failure_register) + 1) + 8))

            st.dataframe(
                failure_styled,
                use_container_width=True,
                hide_index=True,
                height=failure_table_height,
                column_config={
                    "Department": st.column_config.TextColumn("Department"),
                    "Month": st.column_config.TextColumn("Month"),
                    "PSM CE/Barrier": st.column_config.TextColumn("PSM CE/Barrier"),
                    "Name": st.column_config.TextColumn("Name"),
                    "Reason of Failure": st.column_config.TextColumn("Reason of Failure"),
                },
            )
