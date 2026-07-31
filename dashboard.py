"""
Streamlit dashboard for Riftbound weekly content sourcing report.
UI text in French; code and comments in English.

Run with:
    streamlit run dashboard.py
"""
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

import config
import db

st.set_page_config(
    page_title="Riftbound — Sourcing",
    page_icon="🃏",
    layout="wide",
)

st.markdown("""
<style>
/* ── TOKENS ─────────────────────────────────────────────────── */
:root {
  --bg:           #0f1117;
  --surface:      #161b27;
  --surface-hi:   #1c2333;
  --border:       #2a3045;
  --border-md:    #3a4460;
  --text-1:       #e8eaf0;
  --text-2:       #9ba3b8;
  --text-muted:   #5c6580;
  --accent:       #00d4aa;
  --accent-muted: rgba(0, 212, 170, 0.15);
  --positive:     #22c55e;
  --negative:     #ef4444;
  --used-fg:      #3b82f6;
  --used-bg:      rgba(59, 130, 246, 0.12);
  --skip-fg:      #6b7280;
  --skip-bg:      rgba(107, 114, 128, 0.12);
  --radius:       8px;
  --radius-sm:    4px;
}

/* ── PAGE BACKGROUND ────────────────────────────────────────── */
.stApp {
  background-color: var(--bg);
}
.block-container {
  padding-top: 2rem;
  padding-bottom: 3rem;
}

/* ── TYPOGRAPHY ─────────────────────────────────────────────── */
html, body, [class*="css"] {
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
  color: var(--text-1);
}
h1, .stApp h1 {
  font-size: 1.5rem;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--text-1);
  margin-bottom: 0.25rem;
}
h2, .stApp h2 {
  font-size: 1rem;
  font-weight: 500;
  color: var(--text-2);
  margin-bottom: 0.75rem;
}
h3, .stApp h3 {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text-2);
}
p, li, span {
  font-size: 0.875rem;
  line-height: 1.6;
}
.stCaption {
  color: var(--text-muted) !important;
  font-size: 0.75rem !important;
}

/* ── SIDEBAR ────────────────────────────────────────────────── */
section[data-testid="stSidebar"] {
  background-color: var(--surface) !important;
  border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] label {
  font-size: 0.75rem !important;
  font-weight: 600 !important;
  color: var(--text-2) !important;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}
section[data-testid="stSidebar"] .stSelectbox > div,
section[data-testid="stSidebar"] .stMultiSelect > div {
  background-color: var(--surface-hi) !important;
  border: 1px solid var(--border-md) !important;
  border-radius: var(--radius-sm) !important;
  color: var(--text-1) !important;
}
section[data-testid="stSidebar"] .stSelectbox > div:focus-within,
section[data-testid="stSidebar"] .stMultiSelect > div:focus-within {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 2px var(--accent-muted) !important;
}
section[data-testid="stSidebar"] hr {
  border-color: var(--border) !important;
}
section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {
  background-color: var(--accent-muted) !important;
  color: var(--accent) !important;
  border: 1px solid var(--accent) !important;
  border-radius: 3px !important;
  font-size: 0.7rem !important;
}

/* ── DIVIDER ────────────────────────────────────────────────── */
hr {
  border-color: var(--border) !important;
  margin: 1.25rem 0 !important;
}

/* ── DATA EDITOR ────────────────────────────────────────────── */
.stDataFrame, [data-testid="stDataFrame"],
.stDataEditor, [data-testid="stDataEditor"] {
  border: 1px solid var(--border) !important;
  border-radius: var(--radius) !important;
  overflow: hidden;
  background-color: var(--surface) !important;
}

/* ── KPI CARDS ──────────────────────────────────────────────── */
.kpi-card {
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-left: 3px solid var(--accent);
  border-radius: var(--radius);
  padding: 1.125rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  transition: box-shadow 120ms ease;
}
.kpi-card:hover {
  box-shadow: 0 0 14px var(--accent-muted);
}
.kpi-card.neutral {
  border-left-color: var(--border-md);
}
.kpi-card.neutral:hover {
  box-shadow: none;
}
.kpi-label {
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-2);
  margin: 0;
}
.kpi-value {
  font-size: 2rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: var(--accent);
  line-height: 1;
  margin: 0;
}
.kpi-card.neutral .kpi-value {
  color: var(--text-1);
  font-size: 1.75rem;
}

/* ── ALERTS / TOAST ─────────────────────────────────────────── */
.stAlert {
  background-color: rgba(245, 158, 11, 0.1) !important;
  border: 1px solid rgba(245, 158, 11, 0.3) !important;
  border-radius: var(--radius-sm) !important;
  color: var(--text-1) !important;
}
[data-testid="stToast"] {
  background-color: var(--surface-hi) !important;
  border: 1px solid var(--border-md) !important;
  color: var(--text-1) !important;
  border-radius: var(--radius) !important;
}

/* ── SCROLLBAR ──────────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border-md); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }
</style>
""", unsafe_allow_html=True)


# ── helpers ───────────────────────────────────────────────────────────────────


def kpi_card(label: str, value: str | int, neutral: bool = False) -> str:
    card_class = "kpi-card neutral" if neutral else "kpi-card"
    return f"""
<div class="{card_class}">
  <p class="kpi-label">{label}</p>
  <p class="kpi-value">{value}</p>
</div>
"""


@st.cache_resource
def get_conn():
    conn = db.get_connection()
    db.init_schema(conn)
    return conn


def load_statuses(conn) -> dict[tuple, str]:
    rows = conn.execute(
        "SELECT product_id, sub_type_name, status FROM card_status"
    ).fetchall()
    return {(r["product_id"], r["sub_type_name"]): r["status"] for r in rows}


def save_status(conn, product_id: int, sub_type_name: str, status: str) -> None:
    with conn:
        conn.execute(
            """
            INSERT INTO card_status (product_id, sub_type_name, status, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(product_id, sub_type_name)
            DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at
            """,
            (product_id, sub_type_name, status, datetime.now().isoformat()),
        )


def latest_csv() -> Path | None:
    files = sorted(Path(config.OUTPUT_DIR).glob("sourcing_*.csv"), reverse=True)
    return files[0] if files else None


def build_dataframe(csv_path: Path, statuses: dict) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["product_id"] = df["product_id"].astype(int)
    df["statut"] = df.apply(
        lambda r: statuses.get((r["product_id"], r["sub_type_name"]), "—"), axis=1
    )
    return df


# ── sidebar ───────────────────────────────────────────────────────────────────

conn = get_conn()

with st.sidebar:
    st.title("🃏 Riftbound Sourcing")
    st.caption("Tableau de bord personnel · Phase 1 (TCGPlayer uniquement)")
    st.divider()

    _category_map = {
        "Tout afficher": None,
        "Mouvements de prix": "price_mover",
        "Pics inhabituels": "spike",
    }
    selected_label = st.selectbox("Catégorie", list(_category_map.keys()))
    category_filter = _category_map[selected_label]

    status_filter = st.multiselect(
        "Statut",
        options=["—", "used", "skip"],
        default=["—", "used", "skip"],
    )

    st.divider()
    csv_path = latest_csv()
    if csv_path:
        report_date = csv_path.stem.replace("sourcing_", "")
        st.caption(f"Rapport du **{report_date}**")
    else:
        st.caption("Aucun rapport trouvé")

# ── main area ─────────────────────────────────────────────────────────────────

st.header("Rapport de sourcing — Riftbound")

if csv_path is None:
    st.warning(
        "Aucun rapport disponible. "
        "Lance d'abord `fetch_tcgcsv.py` puis `sourcing_report.py`."
    )
    st.stop()

statuses = load_statuses(conn)
full_df = build_dataframe(csv_path, statuses)

# ── KPI cards ─────────────────────────────────────────────────────────────────

price_mover_count = int((full_df["category"] == "price_mover").sum())
spike_count       = int((full_df["category"] == "spike").sum())
used_count        = int((full_df["statut"] == "used").sum())
skip_count        = int((full_df["statut"] == "skip").sum())

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi_card("Mouvements de prix", price_mover_count), unsafe_allow_html=True)
k2.markdown(kpi_card("Pics détectés", spike_count), unsafe_allow_html=True)
k3.markdown(kpi_card("Marqués « utilisé »", used_count, neutral=True), unsafe_allow_html=True)
k4.markdown(kpi_card("Ignorés", skip_count, neutral=True), unsafe_allow_html=True)

st.divider()

# ── filtered table ────────────────────────────────────────────────────────────

df = full_df.copy()
if category_filter:
    df = df[df["category"] == category_filter]
if status_filter:
    df = df[df["statut"].isin(status_filter)]

display_cols = [
    "product_id",
    "product_name",
    "sub_type_name",
    "category",
    "price_before",
    "price_after",
    "pct_change",
    "z_score",
    "eu_price",
    "gap_pct",
    "statut",
]

col_config = {
    "product_id":   st.column_config.NumberColumn("ID", width="small"),
    "product_name": st.column_config.TextColumn("Carte"),
    "sub_type_name": st.column_config.TextColumn("Type"),
    "category":     st.column_config.TextColumn("Catégorie"),
    "price_before": st.column_config.NumberColumn("Prix avant", format="$%.2f"),
    "price_after":  st.column_config.NumberColumn("Prix après", format="$%.2f"),
    "pct_change":   st.column_config.NumberColumn("Variation", format="%.1f%%"),
    "z_score":      st.column_config.NumberColumn("Z-score", format="%.2f"),
    "eu_price":     st.column_config.TextColumn("· Prix EU (€)", help="Phase 2 — non disponible", width="small"),
    "gap_pct":      st.column_config.TextColumn("· Écart EU/US (%)", help="Phase 2 — non disponible", width="small"),
    "statut": st.column_config.SelectboxColumn(
        "Statut",
        options=["—", "used", "skip"],
        width="small",
    ),
}

disabled_cols = [c for c in display_cols if c != "statut"]

st.subheader(f"{len(df)} résultat(s)")
edited = st.data_editor(
    df[display_cols].reset_index(drop=True),
    column_config=col_config,
    disabled=disabled_cols,
    hide_index=True,
    use_container_width=True,
    key="main_table",
)

# ── persist status changes ────────────────────────────────────────────────────

for _, row in edited.iterrows():
    pid = int(row["product_id"])
    sub = row["sub_type_name"]
    new_status = row["statut"]
    original = statuses.get((pid, sub), "—")
    if new_status != original and new_status in ("used", "skip"):
        save_status(conn, pid, sub, new_status)
        st.toast(f"« {row['product_name']} » marqué comme **{new_status}**")
