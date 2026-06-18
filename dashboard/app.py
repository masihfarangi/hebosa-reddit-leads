"""
Hebosa Reddit Lead Discovery Dashboard
Built with Streamlit
"""
import os
import sys
import io
from datetime import datetime, timedelta
from typing import List, Optional

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from src.database.models import init_db, get_session_factory
from src.database.repository import LeadRepository
from src.database.models import Lead
from src.exporters.csv_excel_exporter import export_csv, export_excel, leads_to_dataframe
from src.exporters.pdf_exporter import export_pdf
from src.utils.config import config, LEAD_CATEGORIES

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Hebosa — Lead Discovery",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f8fafc; }
    .stMetric { background: white; border-radius: 10px; padding: 12px; border: 1px solid #e2e8f0; }
    .priority-critical { background: #fee2e2; border-left: 4px solid #ef4444; padding: 4px 8px; border-radius: 4px; font-weight: bold; color: #dc2626; }
    .priority-high { background: #fff7ed; border-left: 4px solid #f97316; padding: 4px 8px; border-radius: 4px; font-weight: bold; color: #ea580c; }
    .priority-medium { background: #fefce8; border-left: 4px solid #eab308; padding: 4px 8px; border-radius: 4px; font-weight: bold; color: #ca8a04; }
    .priority-low { background: #f0fdf4; border-left: 4px solid #22c55e; padding: 4px 8px; border-radius: 4px; font-weight: bold; color: #16a34a; }
    .metric-card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); border: 1px solid #e2e8f0; text-align: center; }
    h1, h2, h3 { color: #1a3c5e; }
    .stButton > button { background-color: #1a3c5e; color: white; border: none; border-radius: 8px; }
    .stButton > button:hover { background-color: #2e6da4; }
</style>
""", unsafe_allow_html=True)

# ── DB init ────────────────────────────────────────────────────────────────────
@st.cache_resource
def get_db_session():
    engine = init_db()
    return get_session_factory(engine)

SessionFactory = get_db_session()


def get_repo():
    return LeadRepository(SessionFactory())


# ── Data loading ───────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def load_leads_data():
    session = SessionFactory()
    repo = LeadRepository(session)
    leads = repo.get_all_leads()
    session.close()
    if not leads:
        return pd.DataFrame()
    return leads_to_dataframe(leads)


def load_raw_leads(filters: dict) -> List[Lead]:
    session = SessionFactory()
    repo = LeadRepository(session)
    leads = repo.get_leads(**filters)
    session.close()
    return leads


# ── Sidebar ────────────────────────────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        st.image("https://via.placeholder.com/200x60/1A3C5E/FFFFFF?text=HEBOSA", width=200)
        st.title("Lead Discovery")
        st.divider()

        st.subheader("🔍 Filters")

        # Date range
        date_from = st.date_input("From date", value=datetime.now() - timedelta(days=30))
        date_to = st.date_input("To date", value=datetime.now())

        # Score range
        min_score = st.slider("Minimum score", 0, 100, 60)

        # Category
        category = st.selectbox("Category", ["All"] + LEAD_CATEGORIES)

        # Priority
        priority = st.selectbox("Priority", ["All", "Critical", "High", "Medium", "Low"])

        # Country
        country = st.text_input("Country (contains)")

        # Subreddit
        subreddit_options = ["All"] + config.monitoring.subreddits
        subreddit = st.selectbox("Subreddit", subreddit_options)

        st.divider()

        # Run monitor button
        st.subheader("⚙️ System")
        if st.button("🚀 Run Monitor Now", use_container_width=True):
            with st.spinner("Running monitoring pipeline..."):
                try:
                    from src.monitoring_engine import MonitoringEngine
                    engine = MonitoringEngine()
                    result = engine.run_once()
                    st.success(f"✅ Done! Found {result['leads_found']} leads from {result['posts_fetched']} posts.")
                    st.cache_data.clear()
                except Exception as e:
                    st.error(f"❌ Error: {e}")

        return {
            "date_from": datetime.combine(date_from, datetime.min.time()),
            "date_to": datetime.combine(date_to, datetime.max.time()),
            "min_score": min_score,
            "category": None if category == "All" else category,
            "priority": None if priority == "All" else priority,
            "country": country or None,
            "subreddit": None if subreddit == "All" else subreddit,
        }


# ── KPI cards ──────────────────────────────────────────────────────────────────
def render_kpis(df: pd.DataFrame):
    if df.empty:
        st.info("No leads found. Run the monitor to discover leads.")
        return

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric("Total Leads", len(df), delta=None)
    with col2:
        st.metric("Avg Score", f"{df['Score'].mean():.1f}", delta=None)
    with col3:
        critical = len(df[df["Priority"] == "Critical"])
        st.metric("🔴 Critical", critical)
    with col4:
        high = len(df[df["Priority"] == "High"])
        st.metric("🟠 High", high)
    with col5:
        subreddits_active = df["Subreddit"].nunique()
        st.metric("Subreddits", subreddits_active)


# ── Charts ─────────────────────────────────────────────────────────────────────
def render_charts(df: pd.DataFrame):
    if df.empty:
        return

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Leads by Category")
        cat_counts = df["Category"].value_counts().reset_index()
        cat_counts.columns = ["Category", "Count"]
        fig = px.pie(
            cat_counts, values="Count", names="Category",
            color_discrete_sequence=px.colors.qualitative.Set3,
            hole=0.4,
        )
        fig.update_layout(margin=dict(t=0, b=0, l=0, r=0), height=300)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Leads by Priority")
        pri_counts = df["Priority"].value_counts().reset_index()
        pri_counts.columns = ["Priority", "Count"]
        color_map = {"Critical": "#ef4444", "High": "#f97316", "Medium": "#eab308", "Low": "#22c55e"}
        fig = px.bar(
            pri_counts, x="Priority", y="Count",
            color="Priority", color_discrete_map=color_map,
        )
        fig.update_layout(showlegend=False, margin=dict(t=0, b=0), height=300)
        st.plotly_chart(fig, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Top Cities")
        city_data = df[df["City"] != ""].groupby("City").size().reset_index(name="Count")
        city_data = city_data.sort_values("Count", ascending=False).head(10)
        if not city_data.empty:
            fig = px.bar(city_data, x="Count", y="City", orientation="h",
                         color_discrete_sequence=["#1a3c5e"])
            fig.update_layout(margin=dict(t=0, b=0), height=300, yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig, use_container_width=True)

    with col4:
        st.subheader("Score Distribution")
        fig = px.histogram(df, x="Score", nbins=20,
                           color_discrete_sequence=["#2e6da4"])
        fig.update_layout(margin=dict(t=0, b=0), height=300)
        st.plotly_chart(fig, use_container_width=True)


# ── Leads table ────────────────────────────────────────────────────────────────
def render_leads_table(df: pd.DataFrame):
    if df.empty:
        st.info("No leads match the current filters.")
        return

    st.subheader(f"📋 Leads ({len(df)} total)")

    # Top 20 toggle
    show_all = st.checkbox("Show all leads (not just top 20)")
    display_df = df if show_all else df.head(20)

    # Style the dataframe
    display_cols = ["Priority", "Score", "Category", "Subreddit", "Post Title",
                    "Problem Summary", "Suggested Service", "City", "Country", "Post Date", "Post URL"]
    display_cols = [c for c in display_cols if c in display_df.columns]

    st.dataframe(
        display_df[display_cols],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100),
            "Post URL": st.column_config.LinkColumn("Post URL"),
            "Priority": st.column_config.TextColumn("Priority"),
            "Problem Summary": st.column_config.TextColumn("Problem Summary", width="large"),
        }
    )


# ── Export section ─────────────────────────────────────────────────────────────
def render_exports(filters: dict):
    st.subheader("📤 Export Leads")
    col1, col2, col3 = st.columns(3)

    leads = load_raw_leads(filters)

    if not leads:
        st.warning("No leads to export with current filters.")
        return

    with col1:
        if st.button("📄 Export CSV", use_container_width=True):
            filepath = export_csv(leads)
            with open(filepath, "rb") as f:
                st.download_button(
                    label="⬇️ Download CSV",
                    data=f.read(),
                    file_name=os.path.basename(filepath),
                    mime="text/csv",
                )

    with col2:
        if st.button("📊 Export Excel", use_container_width=True):
            filepath = export_excel(leads)
            with open(filepath, "rb") as f:
                st.download_button(
                    label="⬇️ Download Excel",
                    data=f.read(),
                    file_name=os.path.basename(filepath),
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

    with col3:
        if st.button("📑 Export PDF Report", use_container_width=True):
            with st.spinner("Generating PDF..."):
                filepath = export_pdf(leads)
            with open(filepath, "rb") as f:
                st.download_button(
                    label="⬇️ Download PDF",
                    data=f.read(),
                    file_name=os.path.basename(filepath),
                    mime="application/pdf",
                )


# ── Main app ───────────────────────────────────────────────────────────────────
def main():
    # Header
    st.markdown("""
    <div style="background: linear-gradient(135deg, #1a3c5e, #2e6da4); padding: 20px 30px; border-radius: 12px; margin-bottom: 20px;">
        <h1 style="color: white; margin: 0; font-size: 2rem;">🌍 Hebosa Lead Discovery</h1>
        <p style="color: #b8d4f0; margin: 4px 0 0 0; font-size: 1rem;">Reddit Monitoring Dashboard — Real-time Lead Intelligence</p>
    </div>
    """, unsafe_allow_html=True)

    # Sidebar filters
    filters = render_sidebar()

    # Load filtered data
    session = SessionFactory()
    repo = LeadRepository(session)
    leads = repo.get_leads(
        min_score=filters["min_score"],
        category=filters["category"],
        priority=filters["priority"],
        country=filters["country"],
        subreddit=filters["subreddit"],
        date_from=filters["date_from"],
        date_to=filters["date_to"],
    )
    session.close()

    if leads:
        df = leads_to_dataframe(leads)
    else:
        df = pd.DataFrame()

    # Last run info
    session2 = SessionFactory()
    repo2 = LeadRepository(session2)
    last_run = repo2.get_last_run()
    session2.close()

    if last_run:
        last_time = last_run.started_at.strftime("%Y-%m-%d %H:%M UTC") if last_run.started_at else "N/A"
        st.caption(f"Last monitoring run: {last_time} | Status: {last_run.status} | Posts analyzed: {last_run.posts_analyzed}")

    # Tabs
    tab1, tab2, tab3 = st.tabs(["📊 Overview", "📋 Leads Table", "📤 Export"])

    with tab1:
        render_kpis(df)
        st.divider()
        render_charts(df)

    with tab2:
        render_leads_table(df)

    with tab3:
        render_exports(filters)


if __name__ == "__main__":
    main()
