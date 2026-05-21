import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from db.schema import get_connection

st.set_page_config(
    page_title="Lead Pipeline",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .main .block-container { padding-top: 1.5rem; }
    .stApp { background: #f8f9fa; }

    .lead-card {
        background: white;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
        border: 1px solid #e9ecef;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        transition: box-shadow 0.2s;
    }
    .lead-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.1); }

    .lead-card h4 {
        margin: 0 0 4px 0;
        color: #212529;
        font-size: 15px;
    }
    .lead-card .meta {
        color: #6c757d;
        font-size: 12px;
        margin-bottom: 8px;
    }
    .lead-card .stars {
        color: #f59e0b;
        font-size: 13px;
        margin-bottom: 6px;
    }
    .lead-card .contact-row {
        font-size: 13px;
        margin-bottom: 4px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .lead-card .contact-row .label {
        color: #6c757d;
        font-size: 11px;
        min-width: 55px;
    }
    .lead-card .contact-row a {
        color: #2563eb;
        text-decoration: none;
        font-weight: 500;
    }
    .lead-card .contact-row .missing {
        color: #9ca3af;
        font-style: italic;
    }

    .col-header {
        font-size: 13px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        padding: 8px 12px;
        border-radius: 8px;
        margin-bottom: 12px;
        text-align: center;
    }
    .col-header.ready { background: #dbeafe; color: #1e40af; }
    .col-header.contacted { background: #fef3c7; color: #92400e; }
    .col-header.won { background: #d1fae5; color: #065f46; }
    .col-header.lost { background: #fee2e2; color: #991b1b; }

    .stat-box {
        background: white;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        border: 1px solid #e9ecef;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
    }
    .stat-box .value {
        font-size: 32px;
        font-weight: 700;
        color: #111827;
    }
    .stat-box .label {
        font-size: 12px;
        color: #6c757d;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 4px;
    }

    .copy-btn button {
        font-size: 11px !important;
        padding: 2px 10px !important;
        border-radius: 6px !important;
    }

    .status-select .stSelectbox label { display: none; }
    div[data-testid="stHorizontalBlock"] { gap: 8px !important; }
</style>
""", unsafe_allow_html=True)

STATUS_OPTIONS = ["Discovered", "Enriched", "Ready", "Contacted", "Closed Won", "Closed Lost"]


def load_leads():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM leads ORDER BY updated_at DESC", conn)
    conn.close()
    return df


def update_lead_status(lead_id, new_status, notes):
    conn = get_connection()
    if new_status == "Contacted":
        conn.execute(
            "UPDATE leads SET status = ?, notes = ?, contacted_at = datetime('now'), updated_at = datetime('now') WHERE id = ?",
            (new_status, notes, lead_id),
        )
    else:
        conn.execute(
            "UPDATE leads SET status = ?, notes = ?, updated_at = datetime('now') WHERE id = ?",
            (new_status, notes, lead_id),
        )
    conn.commit()
    conn.close()


def lead_card(lead):
    with st.container():
        st.markdown(f"""
        <div class="lead-card">
            <h4>{lead['business_name']}</h4>
            <div class="meta">{lead['city'] or '—'} · {lead['category'] or '—'}</div>
            <div class="stars">⭐ {lead['rating'] or '—'} · {lead['review_count'] or 0} reviews</div>
        """, unsafe_allow_html=True)

        email = lead.get("email") or ""
        if email:
            st.markdown(f"""
            <div class="contact-row">
                <span class="label">Email</span>
                <a href="mailto:{email}">{email}</a>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="contact-row"><span class="label">Email</span><span class="missing">No email found</span></div>', unsafe_allow_html=True)

        instagram_url = lead.get("instagram_url") or ""
        instagram_handle = lead.get("instagram_handle") or ""
        if instagram_url:
            st.markdown(f"""
            <div class="contact-row">
                <span class="label">Instagram</span>
                <a href="{instagram_url}" target="_blank">@{instagram_handle} ↗</a>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown('<div class="contact-row"><span class="label">Instagram</span><span class="missing">No Instagram</span></div>', unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

        col1, col2, col3 = st.columns([1, 1, 1])
        with col1:
            if lead.get("email_message"):
                if st.button("📧 Copy Email", key=f"copy_email_{lead['id']}", use_container_width=True):
                    subject = f"Website idea for {lead['business_name']}"
                    st.code(f"Subject: {subject}\n\n{lead['email_message']}", language=None)
                    st.toast("Email copied — send it manually from your email client", icon="📧")
        with col2:
            if lead.get("dm_message"):
                if st.button("💬 Copy DM", key=f"copy_dm_{lead['id']}", use_container_width=True):
                    st.code(lead["dm_message"], language=None)
                    st.toast("DM copied — paste it on Instagram", icon="💬")
        with col3:
            current_status = lead["status"]
            current_idx = STATUS_OPTIONS.index(current_status) if current_status in STATUS_OPTIONS else 0
            new_status = st.selectbox(
                "Status",
                STATUS_OPTIONS,
                index=current_idx,
                key=f"status_{lead['id']}",
                label_visibility="collapsed",
            )
            if new_status != current_status:
                update_lead_status(lead["id"], new_status, lead.get("notes") or "")
                st.rerun()

        notes = st.text_input(
            "Notes",
            value=lead.get("notes") or "",
            key=f"notes_{lead['id']}",
            placeholder="Add a note...",
            label_visibility="collapsed",
        )
        current_notes = lead.get("notes") or ""
        if notes != current_notes:
            conn = get_connection()
            conn.execute("UPDATE leads SET notes = ?, updated_at = datetime('now') WHERE id = ?", (notes, lead["id"]))
            conn.commit()
            conn.close()


def pipeline_view(df):
    st.markdown("### Pipeline")

    ready = df[df["status"] == "Ready"]
    contacted = df[df["status"] == "Contacted"]
    won = df[df["status"] == "Closed Won"]
    lost = df[df["status"] == "Closed Lost"]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown('<div class="col-header ready">🟦 Ready ({})</div>'.format(len(ready)), unsafe_allow_html=True)
        if ready.empty:
            st.info("No ready leads")
        for _, lead in ready.iterrows():
            lead_card(lead)

    with col2:
        st.markdown('<div class="col-header contacted">🟨 Contacted ({})</div>'.format(len(contacted)), unsafe_allow_html=True)
        if contacted.empty:
            st.info("No contacted leads")
        for _, lead in contacted.iterrows():
            lead_card(lead)

    with col3:
        st.markdown('<div class="col-header won">🟩 Closed Won ({})</div>'.format(len(won)), unsafe_allow_html=True)
        if won.empty:
            st.info("No won leads")
        for _, lead in won.iterrows():
            lead_card(lead)

    with col4:
        st.markdown('<div class="col-header lost">🟥 Closed Lost ({})</div>'.format(len(lost)), unsafe_allow_html=True)
        if lost.empty:
            st.info("No lost leads")
        for _, lead in lost.iterrows():
            lead_card(lead)


def table_view(df):
    st.markdown("### All Leads")

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        city_filter = st.selectbox("City", ["All"] + sorted(df["city"].dropna().unique().tolist()), key="tv_city")
    with col2:
        niche_filter = st.selectbox("Niche", ["All"] + sorted(df["category"].dropna().unique().tolist()), key="tv_niche")
    with col3:
        status_filter = st.selectbox("Status", ["All"] + STATUS_OPTIONS, key="tv_status")
    with col4:
        email_filter = st.selectbox("Has Email", ["All", "Yes", "No"], key="tv_email")
    with col5:
        ig_filter = st.selectbox("Has Instagram", ["All", "Yes", "No"], key="tv_ig")

    filtered = df.copy()
    if city_filter != "All":
        filtered = filtered[filtered["city"] == city_filter]
    if niche_filter != "All":
        filtered = filtered[filtered["category"] == niche_filter]
    if status_filter != "All":
        filtered = filtered[filtered["status"] == status_filter]
    if email_filter == "Yes":
        filtered = filtered[filtered["email"].notna() & (filtered["email"] != "")]
    elif email_filter == "No":
        filtered = filtered[filtered["email"].isna() | (filtered["email"] == "")]
    if ig_filter == "Yes":
        filtered = filtered[filtered["instagram_handle"].notna() & (filtered["instagram_handle"] != "")]
    elif ig_filter == "No":
        filtered = filtered[filtered["instagram_handle"].isna() | (filtered["instagram_handle"] == "")]

    display_cols = {
        "Name": "business_name",
        "City": "city",
        "Niche": "category",
        "Rating": "rating",
        "Reviews": "review_count",
        "Email": "email",
        "Instagram": "instagram_handle",
        "Status": "status",
        "Contacted": "contacted_at",
    }
    display_df = filtered[list(display_cols.values())].copy()
    display_df.columns = list(display_cols.keys())

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Name": st.column_config.TextColumn(width="medium"),
            "Email": st.column_config.TextColumn(width="medium"),
            "Rating": st.column_config.NumberColumn(format="%.1f"),
        },
        height=500,
    )

    csv = filtered.to_csv(index=False)
    st.download_button(
        "📥 Export CSV",
        csv,
        "leads_export.csv",
        "text/csv",
        key="csv_export",
    )


def stats_view(df):
    st.markdown("### Stats")

    total = len(df)
    ready = len(df[df["status"] == "Ready"])
    contacted = len(df[df["status"] == "Contacted"])
    won = len(df[df["status"] == "Closed Won"])
    lost = len(df[df["status"] == "Closed Lost"])

    with_email = len(df[df["email"].notna() & (df["email"] != "")])
    with_ig = len(df[df["instagram_handle"].notna() & (df["instagram_handle"] != "")])
    enriched = len(df[df["status"].isin(["Enriched", "Ready", "Contacted", "Closed Won", "Closed Lost"])])

    email_rate = round(with_email / max(total, 1) * 100, 1)
    ig_rate = round(with_ig / max(total, 1) * 100, 1)
    ready_enriched = enriched - (ready + contacted + won + lost)
    contact_rate = round(contacted / max(ready + contacted, 1) * 100, 1)

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f'<div class="stat-box"><div class="value">{total}</div><div class="label">Total Leads</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="stat-box"><div class="value">{ready}</div><div class="label">Ready</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="stat-box"><div class="value">{email_rate}%</div><div class="label">Email Found</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="stat-box"><div class="value">{ig_rate}%</div><div class="label">Instagram Found</div></div>', unsafe_allow_html=True)
    with c5:
        st.markdown(f'<div class="stat-box"><div class="value">{contact_rate}%</div><div class="label">Contact Rate</div></div>', unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("#### Funnel")
    funnel_data = {
        "Stage": ["Discovered", "Enriched", "Ready", "Contacted", "Closed Won"],
        "Count": [
            len(df[df["status"] == "Discovered"]),
            ready_enriched,
            ready,
            contacted,
            won,
        ],
    }
    st.bar_chart(pd.DataFrame(funnel_data).set_index("Stage"), use_container_width=True)

    st.markdown("#### Leads by City")
    city_counts = df["city"].value_counts().head(10)
    if not city_counts.empty:
        st.bar_chart(city_counts, use_container_width=True)

    st.markdown("#### Leads by Niche")
    niche_counts = df["category"].value_counts().head(10)
    if not niche_counts.empty:
        st.bar_chart(niche_counts, use_container_width=True)


def main():
    st.title("📊 Lead Pipeline")

    df = load_leads()

    if df.empty:
        st.info("No leads yet. Run the pipeline first:\n\n```bash\npython main.py --city \"Scottsdale, AZ\" --niche \"nail salon\" --limit 15\n```")
        return

    tab1, tab2, tab3 = st.tabs(["📋 Pipeline", "📊 Table", "📈 Stats"])

    with tab1:
        pipeline_view(df)
    with tab2:
        table_view(df)
    with tab3:
        stats_view(df)


if __name__ == "__main__":
    main()
