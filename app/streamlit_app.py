"""
LogIntel - industrial records: capture, check, save, find.

Run from the project folder:

    streamlit run app/streamlit_app.py

Three areas only:
    Add record   - take a photograph or upload files, then check and save
    Find record  - one search bar plus simple filters
    View record  - the information, the original document, its status
"""

from __future__ import annotations

import html
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import records as svc  # noqa: E402
from app.document_types import DOCUMENT_TYPES, type_label  # noqa: E402


st.set_page_config(
    page_title="LogIntel · Industrial records",
    page_icon=":material/inventory_2:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

UPLOAD_TYPES = ["jpg", "jpeg", "png", "pdf", "docx", "webp", "tif", "tiff", "bmp"]
TYPE_KEYS = list(DOCUMENT_TYPES)


# =========================================================
# STYLE
# =========================================================

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500&display=swap');

:root {
  --ink: #1D1B22; --muted: #5E5A69; --soft: #8A8595;
  --line: #E5E2EB; --canvas: #F7F6F9; --surface: #FFFFFF;
  --accent: #4A2C82; --accent-2: #5E3EA1; --accent-soft: #F1ECFA;
  --amber: #7A4A00; --amber-line: #E8B85C; --amber-soft: #FFF6E3;
}

html, body, .stApp, button, input, textarea, select, p, label, li, td, th, h1, h2, h3 {
  font-family: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
}
/* Keep the icon font for icons */
[data-testid="stIconMaterial"], .material-symbols-rounded {
  font-family: 'Material Symbols Rounded' !important;
}
.stApp { background: var(--canvas); color: var(--ink); }

/* No framework chrome */
header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], #MainMenu, footer, .stDeployButton,
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"], [data-testid="stAppDeployButton"] { display: none !important; }

.block-container { max-width: 1180px; padding: 1.1rem 1.5rem 4rem; }

/* Brand bar */
.brand { display: flex; align-items: center; gap: .75rem; padding: .25rem 0 .9rem; }
.brand-mark { width: 38px; height: 38px; border-radius: 10px; background: var(--accent);
  display: grid; place-items: center; flex-shrink: 0; }
.brand-name { font-weight: 700; font-size: 1.25rem; letter-spacing: -.01em; line-height: 1.1; }
.brand-sub { color: var(--muted); font-size: .85rem; }

/* Navigation */
.st-key-nav { border-bottom: 1px solid var(--line); padding-bottom: .9rem; margin-bottom: .6rem; }
.st-key-nav button { min-height: 50px; font-size: 1rem; padding: 0 1.25rem; }

/* Buttons */
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {
  min-height: 48px; border-radius: 10px; font-weight: 600; font-size: .98rem;
  border: 1px solid var(--line); background: var(--surface); color: var(--ink);
  box-shadow: none; transition: background .12s, border-color .12s;
}
.stButton button p, .stDownloadButton button p, [data-testid="stFormSubmitButton"] button p {
  font-size: 1rem; font-weight: 600;
}
.stButton button:hover, .stDownloadButton button:hover, [data-testid="stFormSubmitButton"] button:hover {
  border-color: var(--accent); color: var(--accent); background: var(--surface);
}
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {
  background: var(--accent); border-color: var(--accent); color: #fff;
}
.stButton button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"]:hover {
  background: var(--accent-2); border-color: var(--accent-2); color: #fff;
}
.stButton button[kind="tertiary"] { border: none; background: transparent; color: var(--muted); min-height: 40px; }
.stButton button[kind="tertiary"]:hover { color: var(--accent); }
button:focus-visible { outline: 3px solid #B9A5E3 !important; outline-offset: 2px; }

/* Inputs */
[data-testid="stWidgetLabel"] p { font-weight: 600; font-size: .95rem; color: var(--ink); }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
  background: var(--surface) !important; border-radius: 10px !important; border-color: #D9D5E0 !important;
}
[data-baseweb="input"] input { min-height: 44px; font-size: 1rem; }
textarea { font-size: 1rem !important; }

/* Headings */
.page-title { font-size: 1.8rem; font-weight: 700; letter-spacing: -.015em; margin: .6rem 0 .2rem; }
.page-sub { color: var(--muted); font-size: 1.02rem; margin-bottom: 1.2rem; max-width: 46rem; }
.section-title { font-size: 1.1rem; font-weight: 700; margin: 1.2rem 0 .35rem; }
.muted { color: var(--muted); }
.small { font-size: .86rem; }

/* Steps */
.step { display: flex; align-items: center; gap: .6rem; font-weight: 700; font-size: 1.05rem; margin: 1.4rem 0 .5rem; }
.step-n { width: 28px; height: 28px; border-radius: 50%; background: var(--accent); color: #fff;
  display: grid; place-items: center; font-size: .85rem; flex-shrink: 0; }

/* Surfaces */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) { border-color: var(--line); }
.st-key-card_camera, .st-key-card_upload {
  background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 1.4rem 1.4rem 1.2rem;
}
.st-key-card_camera:hover, .st-key-card_upload:hover { border-color: #C9BCE6; }
.opt-icon { width: 52px; height: 52px; border-radius: 14px; background: var(--accent-soft);
  display: grid; place-items: center; margin-bottom: .8rem; }
.opt-title { font-size: 1.2rem; font-weight: 700; margin-bottom: .2rem; }
.opt-text { color: var(--muted); margin-bottom: .9rem; min-height: 3em; }

.panel { background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 1.1rem 1.2rem; }
.doc-text { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 1rem;
  font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: .82rem; white-space: pre-wrap;
  max-height: 520px; overflow: auto; color: #3A3644; }
[data-testid="stImage"] img { border: 1px solid var(--line); border-radius: 10px; background: #fff; }

/* Chips */
.chip { display: inline-flex; align-items: center; gap: .35rem; padding: .18rem .62rem; border-radius: 999px;
  font-size: .8rem; font-weight: 600; border: 1px solid var(--line); background: var(--surface); color: var(--muted);
  white-space: nowrap; }
.chip-verified { background: var(--accent); border-color: var(--accent); color: #fff; }
.chip-review, .chip-check { background: var(--amber-soft); border-color: var(--amber-line); color: var(--amber); }
.chip-corrected, .chip-added { background: var(--accent-soft); border-color: #D4C7EF; color: var(--accent); }
.chip-confirmed { background: #fff; border-color: #CFC3EA; color: var(--accent); }
.dot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; display: inline-block; }

/* Field status */
[class*="st-key-fld_uncertain"] [data-baseweb="input"], [class*="st-key-fld_uncertain"] [data-baseweb="textarea"] {
  background: var(--amber-soft) !important; border-color: var(--amber-line) !important; }
[class*="st-key-fld_not_found"] [data-baseweb="input"], [class*="st-key-fld_not_found"] [data-baseweb="textarea"] {
  border-style: dashed !important; }
.fnote { font-size: .82rem; color: var(--muted); margin: -.45rem 0 .55rem; display: flex; gap: .4rem; align-items: center; flex-wrap: wrap; }
.fnote.warn { color: var(--amber); }

/* Key-value list */
.kv, .kv tr, .kv td { border: none !important; background: transparent !important; }
.kv { width: 100%; border-collapse: collapse; margin: 0; }
.kv td { padding: .55rem 0; border-bottom: 1px solid var(--line) !important; vertical-align: top; font-size: .97rem; }
.kv td:first-child { color: var(--muted); width: 40%; padding-right: 1rem; }
.kv tr:last-child td { border-bottom: none; }
.was { color: var(--soft); font-size: .82rem; }

/* Results */
[class*="st-key-res_"] { background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: .9rem 1.1rem; }
[class*="st-key-res_"]:hover { border-color: #C9BCE6; }
.res-title { font-weight: 700; font-size: 1.05rem; margin-bottom: .2rem; }
.res-meta { color: var(--muted); font-size: .9rem; display: flex; flex-wrap: wrap; gap: .25rem 1.1rem; }
.res-meta b { color: var(--ink); font-weight: 600; }
.mono { font-family: 'IBM Plex Mono', ui-monospace, monospace; font-size: .85em; }

.notice { border-radius: 12px; padding: .8rem 1rem; margin: .4rem 0 .8rem; font-size: .95rem; border: 1px solid; }
.notice-warn { background: var(--amber-soft); border-color: var(--amber-line); color: #5A3800; }
.notice-info { background: var(--accent-soft); border-color: #D9CCF2; color: #34205E; }
.notice-ok { background: #fff; border-color: #CFC3EA; color: var(--ink); }

.empty { text-align: center; padding: 2.5rem 1rem; color: var(--muted); }

@media (max-width: 640px) {
  .block-container { padding: .6rem .8rem 3rem; }
  .page-title { font-size: 1.45rem; }
  .brand-sub { display: none; }
  .st-key-nav { flex-wrap: nowrap !important; gap: .4rem !important; }
  .st-key-nav > * { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
  .st-key-nav button { width: 100%; padding: 0 .3rem; min-height: 46px; gap: 0; }
  .st-key-nav button p { font-size: .88rem; white-space: nowrap; }
  .st-key-nav span:has(> [data-testid="stIconMaterial"]) { display: none !important; }
  .kv td:first-child { width: 45%; }
}
</style>
"""

LOGO = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="18" rx="2"/>'
    '<path d="M8 8h8M8 12h8M8 16h5"/></svg>'
)
ICON_CAMERA = (
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#4A2C82" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/>'
    '<circle cx="12" cy="13" r="3.5"/></svg>'
)
ICON_UPLOAD = (
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#4A2C82" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V4M7 9l5-5 5 5"/>'
    '<path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/></svg>'
)


def esc(value) -> str:
    return html.escape(str(value)) if value not in (None, "") else ""


def md(markup: str):
    st.markdown(markup, unsafe_allow_html=True)


def chip(text: str, kind: str = "", dot: bool = False) -> str:
    inner = ('<span class="dot"></span>' if dot else "") + esc(text)
    return f'<span class="chip chip-{kind}">{inner}</span>'


def status_chip(status: str) -> str:
    if status == "verified":
        return chip("Verified", "verified", dot=True)
    return chip("Needs review", "review", dot=True)


FIELD_CHIPS = {
    "extracted": ("As read", ""),
    "uncertain": ("Check this", "check"),
    "corrected": ("Corrected", "corrected"),
    "added": ("Added by person", "added"),
    "confirmed": ("Confirmed", "confirmed"),
    "not_found": ("Not found", ""),
}


def fmt_date(value) -> str:
    if not value:
        return "—"
    if isinstance(value, datetime):
        local = value.replace(tzinfo=timezone.utc).astimezone()
        return local.strftime("%d %b %Y, %H:%M")
    if isinstance(value, date):
        return value.strftime("%d %b %Y")
    return str(value)


def certainty_words(confidence) -> str:
    if confidence is None:
        return ""
    if confidence >= 0.9:
        return "high certainty"
    if confidence >= 0.7:
        return "fair certainty"
    return f"low certainty ({confidence:.0%})"


# =========================================================
# STATE AND NAVIGATION
# =========================================================

@st.cache_resource
def _prepare_database():
    svc.init_db()
    return True


def state_defaults():
    defaults = {
        "area": "add", "user_name": "", "add_mode": None, "batch": [],
        "review_id": None, "view_id": None, "view_edit": False, "rev": {},
        "uploader_nonce": 0, "camera_nonce": 0, "find_limit": 25, "flash": None,
        "saved_id": None, "_query_checked": False,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)

    if not st.session_state["_query_checked"]:
        st.session_state["_query_checked"] = True
        uid = st.query_params.get("record")
        if uid:
            record = svc.get_record_by_uid(uid)
            if record:
                st.session_state.update(area="view", view_id=record.id)


def go(area: str):
    st.session_state["area"] = area
    if area != "view":
        st.query_params.clear()
    elif st.session_state.get("view_id"):
        record = svc.get_record(st.session_state["view_id"])
        if record:
            st.query_params["record"] = record.record_uid


def open_record(record_id: int, edit: bool = False):
    st.session_state.update(view_id=record_id, view_edit=edit)
    go("view")


def rev(record_id: int) -> int:
    return st.session_state["rev"].get(record_id, 0)


def bump(record_id: int):
    st.session_state["rev"][record_id] = rev(record_id) + 1


def flash(message: str, kind: str = "ok"):
    st.session_state["flash"] = (message, kind)


def show_flash():
    item = st.session_state.get("flash")
    if item:
        message, kind = item
        md(f'<div class="notice notice-{kind}">{message}</div>')
        st.session_state["flash"] = None


def brand_and_nav():
    md(
        f'<div class="brand"><div class="brand-mark">{LOGO}</div>'
        f'<div><div class="brand-name">LogIntel</div>'
        f'<div class="brand-sub">Industrial records — capture, check, find</div></div></div>'
    )
    area = st.session_state["area"]
    with st.container(key="nav", horizontal=True, gap="small"):
        for key, label, icon in (
            ("add", "Add record", ":material/add_a_photo:"),
            ("find", "Find record", ":material/search:"),
            ("view", "View record", ":material/description:"),
        ):
            st.button(
                label, icon=icon, key=f"nav_{key}",
                type="primary" if area == key else "secondary",
                on_click=go, args=(key,),
            )


# =========================================================
# DOCUMENT VIEWER
# =========================================================

def original_bytes(record) -> bytes | None:
    return svc.file_bytes(record.storage_path)


def document_viewer(record, key: str):
    pages = [p for p in record.pages if p.image_path]
    if pages:
        number = 1
        if len(pages) > 1:
            number = st.selectbox(
                "Page", [p.page_number for p in pages], key=f"{key}_page",
                format_func=lambda n: f"Page {n} of {len(pages)}",
            )
        page = next(p for p in pages if p.page_number == number)
        path = svc.local_file(page.image_path)
        if path:
            st.image(str(path), width="stretch")
        else:
            md('<div class="notice notice-warn">The page image could not be found on disk.</div>')
    else:
        md('<div class="muted small">This file type is shown as the text it contains.</div>')
        md(f'<div class="doc-text">{esc(record.extracted_text) or "No text was found."}</div>')

    data = original_bytes(record)
    if data:
        st.download_button(
            "Download original file", data, file_name=record.original_filename,
            mime=record.file_type, icon=":material/download:", key=f"{key}_dl",
            width="stretch",
        )
    else:
        md('<div class="notice notice-warn">The original file is missing from storage.</div>')


# =========================================================
# REVIEW FORM (used after adding and when editing)
# =========================================================

def review_form(record, context: str):
    rid, r = record.id, rev(record.id)
    k = lambda name: f"r{rid}_{r}_{name}"  # noqa: E731

    left, right = st.columns([5, 6], gap="large")

    with left:
        md('<div class="section-title">Original document</div>')
        document_viewer(record, k("viewer"))
        with st.expander("Text read from the document"):
            md(f'<div class="doc-text">{esc(record.extracted_text) or "No text was found."}</div>')

    with right:
        for note in record.processing_notes or []:
            md(f'<div class="notice notice-warn">{esc(note)}</div>')

        uncertain = sum(1 for f in record.fields if f.get("status") == "uncertain")
        flagged_cells = sum(len(t.get("flags", [])) for t in record.tables or [])
        if uncertain or flagged_cells:
            parts = []
            if uncertain:
                parts.append(f"{uncertain} detail{'s' if uncertain != 1 else ''}")
            if flagged_cells:
                parts.append(f"{flagged_cells} table value{'s' if flagged_cells != 1 else ''}")
            md(
                '<div class="notice notice-warn"><b>Please check carefully.</b> '
                f'{" and ".join(parts)} could not be read with certainty and '
                "are highlighted. Compare them with the original.</div>"
            )

        for other in svc.possible_duplicates(record):
            md(
                '<div class="notice notice-info">This may be the same paperwork as '
                f'<b>{esc(other.title or other.original_filename)}</b> '
                f'({svc.display_id(other)}, {esc(type_label(other.document_type))}, '
                f'{fmt_date(other.document_date)}). Check before approving.</div>'
            )

        # Step 1 - document type
        md('<div class="step"><span class="step-n">1</span>What kind of document is this?</div>')

        def on_type_change():
            new_type = st.session_state[k("type")]
            svc.change_document_type(rid, new_type, st.session_state.get("user_name") or None)
            bump(rid)

        st.selectbox(
            "Document type", TYPE_KEYS, index=TYPE_KEYS.index(record.document_type)
            if record.document_type in TYPE_KEYS else len(TYPE_KEYS) - 1,
            format_func=type_label, key=k("type"), on_change=on_type_change,
            label_visibility="collapsed",
        )
        if record.suggested_type:
            words = (
                "fairly sure" if (record.type_confidence or 0) >= 0.7
                else "not completely sure" if (record.type_confidence or 0) >= 0.4
                else "unsure, please choose"
            )
            md(
                f'<div class="fnote">Suggested from the words in the document: '
                f'<b>{esc(type_label(record.suggested_type))}</b> ({words}). '
                "Changing the type reorganises the details below.</div>"
            )

        # Step 2 - details
        md('<div class="step"><span class="step-n">2</span>Check the details</div>')
        st.text_input("Title", value=record.title or "", key=k("title"))

        values = {}
        for field in record.fields:
            status = field.get("status", "extracted")
            label = field["label"]
            widget_key = k("f_" + field["key"])
            with st.container(key=f"fld_{status}_{rid}_{r}_{field['key']}"):
                if field.get("kind") == "longtext" or len(str(field.get("value") or "")) > 70:
                    values[field["key"]] = st.text_area(label, value=field.get("value") or "", key=widget_key, height=90)
                else:
                    placeholder = "YYYY-MM-DD or DD/MM/YYYY" if field.get("kind") == "date" else ""
                    values[field["key"]] = st.text_input(label, value=field.get("value") or "", key=widget_key, placeholder=placeholder)
            text, kind = FIELD_CHIPS.get(status, ("", ""))
            note = field.get("note") or ""
            if status == "not_found":
                note = "Not found in the document. Fill in only if you know it."
            extra = ""
            if field.get("extracted_value") and field.get("extracted_value") != field.get("value"):
                extra = f' · <span class="was">read as “{esc(field["extracted_value"])}”</span>'
            md(
                f'<div class="fnote{" warn" if status == "uncertain" else ""}">{chip(text, kind)} '
                f'{esc(note)}{extra}</div>'
            )

        removable = [f for f in record.fields if f["key"].startswith("x_")]
        removed = []
        if removable:
            removed = st.multiselect(
                "Remove details that are not useful", [f["key"] for f in removable],
                format_func=lambda key: next(f["label"] for f in removable if f["key"] == key),
                key=k("remove"),
            )

        with st.expander("Add a detail that is missing"):
            new_frame = st.data_editor(
                pd.DataFrame({"Detail": pd.Series(dtype="str"), "Value": pd.Series(dtype="str")}),
                num_rows="dynamic", key=k("new"), hide_index=True, width="stretch",
            )

        # Step 3 - tables
        edited_tables = []
        if record.tables:
            md('<div class="step"><span class="step-n">3</span>Check the table of readings</div>')
            for index, table in enumerate(record.tables):
                if len(record.tables) > 1:
                    md(f'<div class="section-title">{esc(table.get("title"))}</div>')
                frame = pd.DataFrame(table["rows"], columns=table["columns"]).astype(str)
                flags = table.get("flags", [])
                if flags:
                    md(
                        f'<div class="notice notice-warn small"><b>{len(flags)} value'
                        f'{"s" if len(flags) != 1 else ""}</b> in this table could not be read '
                        "with certainty and are highlighted in yellow. Compare them with the original.</div>"
                    )
                editing = st.toggle("Correct values in this table", key=k(f"edit_t{index}"))
                if editing:
                    edited = st.data_editor(
                        frame, num_rows="dynamic", key=k(f"t{index}"), hide_index=True, width="stretch",
                    )
                else:
                    st.dataframe(styled_table(table), hide_index=True, width="stretch")
                    edited = frame
                edited_tables.append({
                    "title": table.get("title"),
                    "columns": list(edited.columns),
                    "rows": edited.fillna("").astype(str).values.tolist(),
                })

        # Final step - save
        step = 4 if record.tables else 3
        md(f'<div class="step"><span class="step-n">{step}</span>Save</div>')
        st.text_area("Notes (optional)", value=record.notes or "", key=k("notes"), height=80)
        reviewer = st.text_input(
            "Your name", value=st.session_state.get("user_name") or "", key=k("reviewer"),
            help="Recorded with the approval so others know who checked this record.",
        )

        def collect():
            new_fields = [
                (str(row.get("Detail") or ""), str(row.get("Value") or ""))
                for row in new_frame.to_dict("records")
                if str(row.get("Detail") or "").strip() and str(row.get("Detail")) != "nan"
            ]
            return dict(
                reviewer=reviewer,
                document_type=st.session_state[k("type")],
                title=st.session_state[k("title")],
                field_values=values,
                new_fields=new_fields,
                removed_fields=removed,
                tables=edited_tables if record.tables else None,
                notes=st.session_state[k("notes")],
            )

        with st.container(horizontal=True, key=k("actions")):
            approve = st.button("Approve and save", type="primary", icon=":material/check_circle:", key=k("approve"))
            later = st.button("Save, check later", icon=":material/schedule:", key=k("later"))

        if approve or later:
            try:
                saved = svc.save_review(rid, approve=bool(approve), **collect())
                if reviewer.strip():
                    st.session_state["user_name"] = reviewer.strip()
                bump(rid)
                if approve:
                    flash(f"<b>Saved and verified.</b> {esc(saved.title)} is now {svc.display_id(saved)} in the records.")
                else:
                    flash(f"<b>Saved.</b> {esc(saved.title)} is marked <b>Needs review</b> until someone approves it.")
                if context == "add":
                    st.session_state["saved_id"] = rid
                    st.session_state["review_id"] = None
                else:
                    st.session_state["view_edit"] = False
                st.rerun()
            except ValueError as error:
                st.error(str(error))

        if record.verification_status != "verified":
            with st.expander("Discard this document"):
                md('<div class="small muted">Removes this unapproved record and its stored file.</div>')
                sure = st.checkbox("Yes, discard it", key=k("discard_ok"))
                if st.button("Discard", key=k("discard"), disabled=not sure, icon=":material/delete:"):
                    svc.delete_record(rid, st.session_state.get("user_name") or None)
                    st.session_state["batch"] = [b for b in st.session_state["batch"] if b.get("record_id") != rid]
                    st.session_state.update(review_id=None, view_id=None, view_edit=False)
                    flash("The document was discarded.")
                    go("add" if context == "add" else "find")
                    st.rerun()


# =========================================================
# ADD RECORD
# =========================================================

def process_files(files: list[tuple[str, bytes]], method: str):
    results = []
    name = st.session_state.get("user_name") or None
    with st.status(f"Reading {len(files)} document{'s' if len(files) != 1 else ''}…", expanded=True) as status:
        st.write("The first document can take up to a minute while the reader starts.")
        for filename, data in files:
            line = st.empty()
            line.write(f"**{filename}** — starting")
            try:
                result = svc.submit_document(
                    data, filename, uploaded_by=name, capture_method=method,
                    progress=lambda msg, line=line, filename=filename: line.write(f"**{filename}** — {msg.lower()}…"),
                )
            except Exception as error:  # keep going with the other files
                results.append({"filename": filename, "error": f"Something went wrong while reading: {error}"})
                line.write(f"**{filename}** — could not be read")
                continue
            if result.error:
                results.append({"filename": filename, "error": result.error})
                line.write(f"**{filename}** — not accepted")
            elif result.duplicate_of:
                results.append({"filename": filename, "duplicate_id": result.duplicate_of.id})
                line.write(f"**{filename}** — already in the records")
            else:
                results.append({"filename": filename, "record_id": result.record.id})
                line.write(f"**{filename}** — ready to check")
        status.update(label="Finished reading", state="complete", expanded=False)

    st.session_state["batch"] = results
    ready = [r for r in results if r.get("record_id")]
    st.session_state["review_id"] = ready[0]["record_id"] if len(results) == 1 and ready else None
    st.session_state["add_mode"] = None
    st.session_state["uploader_nonce"] += 1
    st.session_state["camera_nonce"] += 1
    st.rerun()


def batch_list():
    batch = st.session_state["batch"]
    if not batch:
        return
    md('<div class="section-title">Documents you just added</div>')
    for index, item in enumerate(batch):
        with st.container(key=f"res_batch_{index}"):
            cols = st.columns([5, 2], vertical_alignment="center")
            with cols[0]:
                if item.get("record_id"):
                    record = svc.get_record(item["record_id"])
                    if record is None:
                        continue
                    md(
                        f'<div class="res-title">{esc(record.title)}</div><div class="res-meta">'
                        f'<span>{esc(item["filename"])}</span><span>{esc(type_label(record.document_type))}</span>'
                        f'<span>{status_chip(record.verification_status)}</span></div>'
                    )
                elif item.get("duplicate_id"):
                    existing = svc.get_record(item["duplicate_id"])
                    md(
                        f'<div class="res-title">{esc(item["filename"])}</div>'
                        f'<div class="res-meta">This exact file is already in the records as '
                        f'<b>{svc.display_id(existing)}</b> (added {fmt_date(existing.uploaded_at)}). '
                        "It was not added again.</div>"
                    )
                else:
                    md(
                        f'<div class="res-title">{esc(item["filename"])}</div>'
                        f'<div class="res-meta" style="color:var(--amber)">{esc(item["error"])}</div>'
                    )
            with cols[1]:
                if item.get("record_id"):
                    record = svc.get_record(item["record_id"])
                    if record and record.verification_status == "verified":
                        st.button("Open", key=f"b_open_{index}", on_click=open_record, args=(record.id,), width="stretch")
                    else:
                        st.button("Check and save", type="primary", key=f"b_rev_{index}", width="stretch",
                                  on_click=lambda rid=item["record_id"]: st.session_state.update(review_id=rid))
                elif item.get("duplicate_id"):
                    st.button("Open existing", key=f"b_dup_{index}", on_click=open_record,
                              args=(item["duplicate_id"],), width="stretch")
    st.button("Clear this list", type="tertiary", key="clear_batch",
              on_click=lambda: st.session_state.update(batch=[], saved_id=None))


def page_add():
    review_id = st.session_state.get("review_id")
    if review_id:
        record = svc.get_record(review_id)
        if record is None:
            st.session_state["review_id"] = None
            st.rerun()
        if len(st.session_state["batch"]) > 1:
            st.button("Back to the list", icon=":material/arrow_back:", type="tertiary",
                      on_click=lambda: st.session_state.update(review_id=None))
        md('<div class="page-title">Check what was found</div>')
        md(
            f'<div class="page-sub">{esc(record.original_filename)} · {status_chip(record.verification_status)}<br>'
            "Compare each detail with the original. Correct anything that is wrong, then approve.</div>"
        )
        review_form(record, "add")
        return

    md('<div class="page-title">Add a record</div>')
    md(
        '<div class="page-sub">Photograph a paper record or upload a file. LogIntel reads it and '
        "shows you what it found, so you can check it before it is saved.</div>"
    )
    show_flash()

    saved_id = st.session_state.get("saved_id")
    if saved_id:
        record = svc.get_record(saved_id)
        if record:
            with st.container(horizontal=True):
                st.button("View the saved record", icon=":material/description:", key="see_saved",
                          on_click=open_record, args=(saved_id,))
                st.button("Add another document", type="primary", icon=":material/add:", key="add_another",
                          on_click=lambda: st.session_state.update(saved_id=None, batch=[]))

    # Widget values are dropped when a widget is not on screen, so the
    # name is copied into its own state entry to survive page changes.
    st.session_state["user_name_input"] = st.session_state.get("user_name", "")
    st.text_input(
        "Your name (optional)", key="user_name_input",
        help="Saved with the record so others can see who added it.",
        on_change=lambda: st.session_state.update(user_name=st.session_state["user_name_input"].strip()),
    )

    mode = st.session_state.get("add_mode")
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(key="card_camera"):
            md(
                f'<div class="opt-icon">{ICON_CAMERA}</div><div class="opt-title">Take a photograph</div>'
                '<div class="opt-text">Use this device’s camera to photograph a page.</div>'
            )
            st.button("Use the camera", key="choose_camera", width="stretch",
                      type="primary" if mode == "camera" else "secondary",
                      on_click=lambda: st.session_state.update(add_mode="camera"))
    with right:
        with st.container(key="card_upload"):
            md(
                f'<div class="opt-icon">{ICON_UPLOAD}</div><div class="opt-title">Upload a document</div>'
                '<div class="opt-text">Photos, scans, PDF or Word files. You can choose several at once.</div>'
            )
            st.button("Choose files", key="choose_upload", width="stretch",
                      type="primary" if mode == "upload" else "secondary",
                      on_click=lambda: st.session_state.update(add_mode="upload"))

    if mode == "camera":
        md('<div class="section-title">Take the photograph</div>')
        md(
            '<div class="small muted">Lay the page flat in good light and fill the frame with it. '
            "If the camera does not open, use <b>Upload a document</b> instead — on a phone it "
            "also lets you take a picture.</div>"
        )
        photo = st.camera_input(
            "Camera", key=f"camera_{st.session_state['camera_nonce']}",
            resolution="1080p", label_visibility="collapsed",
        )
        if photo is not None:
            if st.button("Read this photograph", type="primary", icon=":material/document_scanner:", key="go_camera"):
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                process_files([(f"camera_photo_{stamp}.jpg", photo.getvalue())], "camera")

    elif mode == "upload":
        md('<div class="section-title">Choose your files</div>')
        files = st.file_uploader(
            "Files", type=UPLOAD_TYPES, accept_multiple_files=True,
            key=f"uploader_{st.session_state['uploader_nonce']}", label_visibility="collapsed",
        )
        md(
            '<div class="small muted">Accepted: JPG, PNG, PDF, Word (DOCX), TIFF, WebP and BMP, '
            "up to 100 MB each.</div>"
        )
        if files:
            label = f"Read {len(files)} document{'s' if len(files) != 1 else ''}"
            if st.button(label, type="primary", icon=":material/document_scanner:", key="go_upload"):
                process_files([(f.name, f.getvalue()) for f in files], "upload")

    batch_list()


# =========================================================
# FIND RECORD
# =========================================================

def page_find():
    md('<div class="page-title">Find a record</div>')
    md(
        '<div class="page-sub">Search for a name, an equipment number, a sample number or any '
        "word from the document. Use the filters to narrow the list.</div>"
    )
    show_flash()

    with st.form("search", border=False):
        cols = st.columns([6, 1.4], vertical_alignment="bottom")
        keywords = cols[0].text_input(
            "Search", key="q_keywords", placeholder="e.g. P-104A, Musa, LAB-2291, seal leak",
            label_visibility="collapsed",
        )
        cols[1].form_submit_button("Search", type="primary", icon=":material/search:", width="stretch")

        f1, f2, f3, f4 = st.columns([2, 1.3, 1.3, 1.4])
        doc_type = f1.selectbox("Type of document", [None] + TYPE_KEYS, key="q_type",
                                format_func=lambda key: "Any type" if key is None else type_label(key))
        date_from = f2.date_input("From date", value=None, key="q_from", format="DD/MM/YYYY")
        date_to = f3.date_input("To date", value=None, key="q_to", format="DD/MM/YYYY")
        status = f4.selectbox("Status", [None, "verified", "needs_review"], key="q_status",
                              format_func=lambda key: {None: "Any status", "verified": "Verified",
                                                       "needs_review": "Needs review"}[key])
        basis = st.radio("Dates refer to", ["document", "added"], horizontal=True, key="q_basis",
                         format_func=lambda key: {"document": "Date on the document",
                                                  "added": "Date it was added"}[key])

        with st.expander("More filters"):
            m1, m2 = st.columns(2)
            person = m1.text_input("Person’s name", key="q_person",
                                   help="Operator, technician, analyst, or who added or approved it.")
            equipment = m2.text_input("Equipment", key="q_equipment", placeholder="e.g. P-104A")
            filename = m1.text_input("File name", key="q_filename")
            department = m2.text_input("Department or facility", key="q_department")

    filters = svc.SearchFilters(
        keywords=keywords, document_type=doc_type, date_from=date_from, date_to=date_to,
        date_basis=basis, person=person, filename=filename, equipment=equipment,
        department=department, status=status,
    )
    limit = st.session_state["find_limit"]
    found, total = svc.search_records(filters, limit=limit)

    if total == 0:
        if svc.count_records()["total"] == 0:
            md('<div class="empty"><div class="section-title">No records yet</div>'
               "Records you add will appear here.</div>")
            st.button("Add your first record", type="primary", on_click=go, args=("add",))
        else:
            md('<div class="empty"><div class="section-title">Nothing matches</div>'
               "Try fewer words or remove a filter.</div>")
        return

    head = st.columns([3, 2], vertical_alignment="center")
    head[0].markdown(f"**{total} record{'s' if total != 1 else ''} found**")
    with head[1]:
        with st.container(horizontal=True, horizontal_alignment="right"):
            everything, _ = svc.search_records(filters, limit=5000)
            st.download_button("Export list (CSV)", svc.records_to_csv(everything),
                               file_name=f"logintel_records_{date.today():%Y%m%d}.csv",
                               mime="text/csv", icon=":material/table_view:", key="exp_csv")
            st.download_button("JSON", svc.records_to_json(everything),
                               file_name=f"logintel_records_{date.today():%Y%m%d}.json",
                               mime="application/json", key="exp_json")

    for record in found:
        with st.container(key=f"res_{record.id}"):
            cols = st.columns([6, 1.6], vertical_alignment="center")
            with cols[0]:
                meta = [
                    f'<span class="mono">{svc.display_id(record)}</span>',
                    f"<span>{esc(type_label(record.document_type))}</span>",
                    f"<span>Date <b>{fmt_date(record.document_date)}</b></span>",
                ]
                if record.operator_name:
                    meta.append(f"<span>Person <b>{esc(record.operator_name)}</b></span>")
                if record.equipment_ref:
                    meta.append(f"<span>Equipment <b>{esc(record.equipment_ref)}</b></span>")
                if record.department:
                    meta.append(f"<span>{esc(record.department)}</span>")
                meta.append(f'<span class="small">{esc(record.original_filename)}</span>')
                md(
                    f'<div class="res-title">{esc(record.title or record.original_filename)} '
                    f'&nbsp;{status_chip(record.verification_status)}</div>'
                    f'<div class="res-meta">{"".join(meta)}</div>'
                )
            with cols[1]:
                st.button("Open", key=f"open_{record.id}", on_click=open_record,
                          args=(record.id,), width="stretch", icon=":material/arrow_forward:",
                          icon_position="right")

    if total > limit:
        st.button(f"Show more ({total - limit} more)", key="more",
                  on_click=lambda: st.session_state.update(find_limit=limit + 25))


# =========================================================
# VIEW RECORD
# =========================================================

def styled_table(table: dict):
    frame = pd.DataFrame(table["rows"], columns=table["columns"]).astype(str)
    flags = {(r, c) for r, c, _ in table.get("flags", [])}
    if not flags:
        return frame

    def highlight(data):
        styles = pd.DataFrame("", index=data.index, columns=data.columns)
        for r, c in flags:
            if r < len(styles) and c < len(styles.columns):
                styles.iat[r, c] = "background-color: #FFF0CC; color: #5A3800"
        return styles

    return frame.style.apply(highlight, axis=None)


def page_view():
    record_id = st.session_state.get("view_id")
    record = svc.get_record(record_id) if record_id else None

    if record is None:
        md('<div class="page-title">View a record</div>')
        md('<div class="page-sub">Open a record from <b>Find record</b>, or pick one you worked on recently.</div>')
        show_flash()
        recent = svc.recent_records(8)
        if not recent:
            md('<div class="empty">No records yet.</div>')
            st.button("Add a record", type="primary", on_click=go, args=("add",))
        for item in recent:
            with st.container(key=f"res_recent_{item.id}"):
                cols = st.columns([6, 1.6], vertical_alignment="center")
                cols[0].markdown(
                    f'<div class="res-title">{esc(item.title or item.original_filename)} '
                    f'&nbsp;{status_chip(item.verification_status)}</div>'
                    f'<div class="res-meta"><span class="mono">{svc.display_id(item)}</span>'
                    f'<span>{esc(type_label(item.document_type))}</span>'
                    f'<span>Updated {fmt_date(item.updated_at)}</span></div>',
                    unsafe_allow_html=True,
                )
                cols[1].button("Open", key=f"recent_{item.id}", on_click=open_record,
                               args=(item.id,), width="stretch")
        return

    st.query_params["record"] = record.record_uid
    md(
        f'<div class="page-title">{esc(record.title or record.original_filename)}</div>'
        f'<div class="page-sub"><span class="mono">{svc.display_id(record)}</span> · '
        f'{esc(type_label(record.document_type))} · {status_chip(record.verification_status)}</div>'
    )
    show_flash()

    if st.session_state.get("view_edit"):
        st.button("Stop editing", icon=":material/close:", type="tertiary",
                  on_click=lambda: st.session_state.update(view_edit=False))
        review_form(record, "view")
        return

    with st.container(horizontal=True):
        if record.verification_status == "verified":
            st.button("Edit", icon=":material/edit:", key="edit",
                      on_click=lambda: st.session_state.update(view_edit=True))
        else:
            st.button("Check and approve", type="primary", icon=":material/fact_check:", key="edit",
                      on_click=lambda: st.session_state.update(view_edit=True))
        st.download_button("Export (CSV)", svc.record_to_csv(record),
                           file_name=f"{svc.display_id(record)}.csv", mime="text/csv",
                           icon=":material/table_view:", key="rec_csv")
        st.download_button("Export (JSON)", svc.record_to_json(record),
                           file_name=f"{svc.display_id(record)}.json", mime="application/json",
                           icon=":material/data_object:", key="rec_json")

    if record.verification_status != "verified":
        md(
            '<div class="notice notice-warn"><b>Not yet verified.</b> This information was read '
            "automatically and has not been approved by a person. Do not rely on it until it has "
            "been checked.</div>"
        )

    left, right = st.columns([6, 5], gap="large")

    with left:
        md('<div class="section-title">Information from the document</div>')
        found = [f for f in record.fields if str(f.get("value") or "").strip()]
        missing = [f for f in record.fields if not str(f.get("value") or "").strip()]
        rows = []
        for field in found:
            status = field.get("status")
            badge = ""
            if status in ("uncertain", "corrected", "added") and not (
                status == "uncertain" and record.verification_status == "verified"
            ):
                text, kind = FIELD_CHIPS[status]
                badge = f'<div style="margin-top:.25rem">{chip(text, kind)}</div>'
            value = field["value"]
            if field.get("kind") == "date":
                from app.structuring import parse_date
                parsed = parse_date(str(value))
                value = fmt_date(parsed) if parsed else value
            was = ""
            if field.get("status") == "corrected" and field.get("extracted_value"):
                was = f'<div class="was">Read as “{esc(field["extracted_value"])}”</div>'
            rows.append(
                f"<tr><td>{esc(field['label'])}</td><td>{esc(value)}{was}{badge}</td></tr>"
            )
        if rows:
            md(f'<div class="panel"><table class="kv">{"".join(rows)}</table></div>')
        else:
            md('<div class="panel muted">No details have been recorded yet.</div>')
        if missing:
            md(
                '<div class="small muted" style="margin-top:.5rem">Not found in the document: '
                + ", ".join(esc(f["label"]) for f in missing) + "</div>"
            )

        for table in record.tables or []:
            md(f'<div class="section-title">{esc(table.get("title") or "Table")}</div>')
            if table.get("flags"):
                md('<div class="small muted">Highlighted values were read with low certainty.</div>')
            st.dataframe(styled_table(table), hide_index=True, width="stretch")
            st.download_button("Download this table (CSV)", svc.table_to_csv(table),
                               file_name=f"{svc.display_id(record)}_{(table.get('title') or 'table').replace(' ', '_')}.csv",
                               mime="text/csv", key=f"tbl_{table.get('title')}")

        if record.notes:
            md('<div class="section-title">Notes</div>')
            md(f'<div class="panel">{esc(record.notes)}</div>')

        md('<div class="section-title">Record details</div>')
        details = [
            ("Status", status_chip(record.verification_status)),
            ("Verified by", esc(record.verified_by) or "—"),
            ("Verified on", fmt_date(record.verified_at)),
            ("Document date", fmt_date(record.document_date)),
            ("Person", esc(record.operator_name) or "—"),
            ("Department or facility", esc(record.department) or "—"),
            ("Equipment", esc(record.equipment_ref) or "—"),
            ("Original file", esc(record.original_filename)),
            ("Added", f"{fmt_date(record.uploaded_at)}" + (f" by {esc(record.uploaded_by)}" if record.uploaded_by else "")),
            ("How it was added", {"camera": "Camera photograph", "upload": "File upload"}.get(record.capture_method, "—")),
            ("Pages", str(record.page_count or 1)),
            ("How the text was read", {
                "ocr:easyocr": "Text recognition (EasyOCR)", "ocr:tesseract": "Text recognition (Tesseract)",
                "pdf_text": "Text inside the PDF", "docx_text": "Text inside the Word file",
                "not_read": "Not read",
            }.get(record.reading_method, esc(record.reading_method))),
            ("Record ID", f'<span class="mono">{svc.display_id(record)}</span>'),
        ]
        md('<div class="panel"><table class="kv">' + "".join(
            f"<tr><td>{label}</td><td>{value}</td></tr>" for label, value in details
        ) + "</table></div>")

        with st.expander("History of changes"):
            events = svc.get_history(record.id)
            names = {"created": "Added", "approved": "Approved", "saved_for_review": "Saved for later review",
                     "type_changed": "Document type changed", "discarded": "Discarded"}
            for event in events:
                changes = (event.after_data or {}).get("changes") or {}
                detail = ""
                if changes:
                    detail = "<br>" + "<br>".join(
                        f"&nbsp;&nbsp;{esc(label)}: "
                        + (f"“{esc(change.get('from'))}” → “{esc(change.get('to'))}”"
                           if "to" in change else f"{change.get('cells_changed', 0)} cell(s) changed")
                        for label, change in changes.items()
                    )
                if event.action == "type_changed":
                    detail = (f" — {esc(type_label((event.before_data or {}).get('document_type')))} → "
                              f"{esc(type_label((event.after_data or {}).get('document_type')))}")
                md(
                    f'<div class="small" style="margin-bottom:.6rem"><b>{names.get(event.action, esc(event.action))}</b> · '
                    f'{fmt_date(event.created_at)}{" · " + esc(event.actor) if event.actor else ""}{detail}</div>'
                )

    with right:
        md('<div class="section-title">Original document</div>')
        document_viewer(record, f"view_{record.id}")
        with st.expander("Text read from the document"):
            md(f'<div class="doc-text">{esc(record.extracted_text) or "No text was found."}</div>')


# =========================================================
# MAIN
# =========================================================

md(CSS)
try:
    _prepare_database()
except Exception as exc:  # the address itself is never shown: it holds a password
    st.error(
        "LogIntel could not connect to its database. Check the DATABASE_URL "
        "setting: it should be the full connection string from your database "
        "provider, starting with postgresql:// and containing the real host "
        f"name. (Problem type: {type(exc).__name__})"
    )
    st.stop()
state_defaults()
brand_and_nav()

area = st.session_state["area"]
if area == "find":
    page_find()
elif area == "view":
    page_view()
else:
    page_add()
