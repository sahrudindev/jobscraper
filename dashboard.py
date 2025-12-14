"""
Data Engineer Job Dashboard
Streamlit visualization for scraped job data
"""

import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="🔍 Data Engineer Jobs Dashboard",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# CUSTOM STYLING
# ============================================================================

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    
    /* Global Styling */
    * {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    
    /* Main background with subtle gradient */
    .main {
        background: linear-gradient(135deg, #f8fafe 0%, #f0f4fd 100%);
    }
    
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1400px;
    }
    
    /* Header styling with premium gradient */
    h1 {
        background: linear-gradient(120deg, #06b6d4 0%, #8b5cf6 50%, #d946ef 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 800 !important;
        font-size: 3rem !important;
        letter-spacing: -0.02em;
        margin-bottom: 0.5rem !important;
    }
    
    h2 {
        color: #1e293b;
        font-weight: 700 !important;
        font-size: 1.875rem !important;
        margin-top: 2rem !important;
        margin-bottom: 1rem !important;
    }
    
    h3 {
        color: #334155;
        font-weight: 600 !important;
        font-size: 1.25rem !important;
    }
    
    h4 {
        color: #475569;
        font-weight: 500 !important;
    }
    
    /* Metric Cards - Premium gradient design */
    .metric-card {
        background: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 100%);
        padding: 1.75rem 1.5rem;
        border-radius: 20px;
        color: white;
        text-align: center;
        box-shadow: 0 10px 40px -10px rgba(139, 92, 246, 0.3);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        border: 1px solid rgba(255, 255, 255, 0.1);
        position: relative;
        overflow: hidden;
    }
    
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0) 100%);
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-5px) scale(1.02);
        box-shadow: 0 20px 60px -10px rgba(139, 92, 246, 0.4);
    }
    
    .metric-card:hover::before {
        opacity: 1;
    }
    
    .metric-card h3 {
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        margin-bottom: 0.5rem !important;
        opacity: 0.95;
        color: white !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    .metric-card h1 {
        font-size: 2.5rem !important;
        font-weight: 800 !important;
        margin: 0 !important;
        background: white !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
        background-clip: text !important;
    }
    
    /* Job Card - Modern glassmorphism style */
    .job-card {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        padding: 2rem;
        border-radius: 24px;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(139, 92, 246, 0.1);
        box-shadow: 0 8px 32px rgba(6, 182, 212, 0.08);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .job-card::before {
        content: '';
        position: absolute;
        left: 0;
        top: 0;
        bottom: 0;
        width: 5px;
        background: linear-gradient(180deg, #06b6d4 0%, #8b5cf6 100%);
        border-radius: 24px 0 0 24px;
    }
    
    .job-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 16px 48px rgba(6, 182, 212, 0.15);
        border-color: rgba(139, 92, 246, 0.3);
    }
    
    .job-card h2 {
        color: #0f172a !important;
        font-weight: 700 !important;
        margin-bottom: 0.75rem !important;
        font-size: 1.75rem !important;
    }
    
    .job-card h4 {
        color: #475569 !important;
        font-weight: 600 !important;
        margin-bottom: 0.5rem !important;
    }
    
    .job-card p {
        color: #64748b !important;
        font-size: 0.95rem !important;
    }
    
    /* Info Section Cards */
    .info-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        padding: 1.5rem;
        border-radius: 16px;
        border-left: 4px solid #06b6d4;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
    }
    
    .info-card h4 {
        color: #0f172a !important;
        font-weight: 700 !important;
        margin-bottom: 1rem !important;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .info-card ul {
        margin: 0;
        padding-left: 1.5rem;
    }
    
    .info-card li {
        color: #334155;
        margin-bottom: 0.5rem;
        line-height: 1.6;
    }
    
    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        border-right: 1px solid #e2e8f0;
    }
    
    [data-testid="stSidebar"] .stMarkdown h2 {
        color: #0f172a !important;
        font-size: 1.25rem !important;
        font-weight: 700 !important;
    }
    
    /* Table Styling */
    .dataframe {
        border-radius: 16px !important;
        overflow: hidden !important;
        border: 1px solid #e2e8f0 !important;
    }
    
    .dataframe thead tr th {
        background: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 100%) !important;
        color: white !important;
        font-weight: 600 !important;
        padding: 1rem !important;
        font-size: 0.875rem !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    .dataframe tbody tr {
        transition: all 0.2s ease;
    }
    
    .dataframe tbody tr:hover {
        background-color: #f8fafc !important;
        transform: scale(1.01);
    }
    
    .dataframe tbody tr td {
        padding: 1rem !important;
        color: #334155 !important;
        border-bottom: 1px solid #f1f5f9 !important;
    }
    
    /* Button Styling */
    .stButton > button {
        background: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 4px 16px rgba(6, 182, 212, 0.2);
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(6, 182, 212, 0.3);
    }
    
    /* Tabs Styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background-color: #f8fafc;
        padding: 0.5rem;
        border-radius: 16px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        border-radius: 12px;
        padding: 0.75rem 1.5rem;
        color: #64748b;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background-color: rgba(6, 182, 212, 0.1);
        color: #06b6d4;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 100%) !important;
        color: white !important;
        box-shadow: 0 4px 12px rgba(6, 182, 212, 0.3);
    }
    
    /* Input Fields */
    .stSelectbox > div > div,
    .stTextInput > div > div,
    .stDateInput > div > div {
        border-radius: 12px !important;
        border-color: #e2e8f0 !important;
        transition: all 0.2s ease !important;
    }
    
    .stSelectbox > div > div:focus-within,
    .stTextInput > div > div:focus-within,
    .stDateInput > div > div:focus-within {
        border-color: #06b6d4 !important;
        box-shadow: 0 0 0 3px rgba(6, 182, 212, 0.1) !important;
    }
    
    /* Expander Styling */
    .streamlit-expanderHeader {
        background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%) !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        color: #1e293b !important;
        border: 1px solid #e2e8f0 !important;
    }
    
    .streamlit-expanderHeader:hover {
        border-color: #06b6d4 !important;
        background: linear-gradient(135deg, #e0f2fe 0%, #ede9fe 100%) !important;
    }
    
    /* Metric in Sidebar */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        padding: 1rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }
    
    [data-testid="stMetric"] label {
        color: #64748b !important;
        font-weight: 600 !important;
        font-size: 0.875rem !important;
    }
    
    [data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #0f172a !important;
        font-weight: 700 !important;
        font-size: 1.5rem !important;
    }
    
    /* Scrollbar Styling */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f5f9;
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(135deg, #06b6d4 0%, #8b5cf6 100%);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(135deg, #0891b2 0%, #7c3aed 100%);
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# DATA LOADING
# ============================================================================

@st.cache_data
def load_data():
    """Load job data from JSON file."""
    data_file = "data/jobs_data.json"
    
    if not os.path.exists(data_file):
        # Try alternative path (for local dev)
        if os.path.exists("jobs_data.json"):
            data_file = "jobs_data.json"
        else:
            return None
    
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return pd.DataFrame(data)
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None


# ============================================================================
# MAIN DASHBOARD
# ============================================================================

def main():
    # Header
    st.markdown("# 💼 Data Engineer Jobs Dashboard")
    st.markdown("### 🇮🇩 Indonesian Job Market Explorer")
    st.markdown("---")
    
    # Load data
    df = load_data()
    
    if df is None or df.empty:
        st.warning("⚠️ No job data found. Please run the scraper first:")
        st.code("docker-compose run scraper", language="bash")
        st.markdown("Or locally:")
        st.code("python scraper.py", language="bash")
        return
    
    # ========================================================================
    # SIDEBAR - FILTERS
    # ========================================================================
    
    with st.sidebar:
        st.markdown("## 🎛️ Filters")
        st.markdown("---")
        
        # Source filter
        sources = ["All"] + sorted(df['source'].unique().tolist())
        selected_source = st.selectbox(
            "📍 Source",
            sources,
            index=0
        )
        
        # Date range filter
        if 'posted_date' in df.columns:
            df['posted_date'] = pd.to_datetime(df['posted_date'], errors='coerce')
            min_date = df['posted_date'].min()
            max_date = df['posted_date'].max()
            
            if pd.notna(min_date) and pd.notna(max_date):
                date_range = st.date_input(
                    "📅 Date Range",
                    value=(min_date.date(), max_date.date()),
                    min_value=min_date.date(),
                    max_value=max_date.date()
                )
            else:
                date_range = None
        else:
            date_range = None
        
        # Search filter
        search_query = st.text_input(
            "🔎 Search Title/Company",
            placeholder="e.g., Senior, Gojek..."
        )
        
        st.markdown("---")
        
        # Statistics
        st.markdown("## 📊 Statistics")
        st.metric("Total Jobs", len(df))
        
        for source in df['source'].unique():
            count = len(df[df['source'] == source])
            st.metric(source, count)
    
    # ========================================================================
    # APPLY FILTERS
    # ========================================================================
    
    filtered_df = df.copy()
    
    # Apply source filter
    if selected_source != "All":
        filtered_df = filtered_df[filtered_df['source'] == selected_source]
    
    # Apply date filter
    if date_range and len(date_range) == 2:
        start_date, end_date = date_range
        filtered_df = filtered_df[
            (filtered_df['posted_date'].dt.date >= start_date) &
            (filtered_df['posted_date'].dt.date <= end_date)
        ]
    
    # Apply search filter
    if search_query:
        mask = (
            filtered_df['job_title'].str.contains(search_query, case=False, na=False) |
            filtered_df['company_name'].str.contains(search_query, case=False, na=False)
        )
        filtered_df = filtered_df[mask]
    
    # ========================================================================
    # METRICS ROW
    # ========================================================================
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <h3>📋 Total Jobs</h3>
            <h1>{len(filtered_df)}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        jobstreet_count = len(filtered_df[filtered_df['source'] == 'Jobstreet'])
        st.markdown(f"""
        <div class="metric-card">
            <h3>🔵 Jobstreet</h3>
            <h1>{jobstreet_count}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        glints_count = len(filtered_df[filtered_df['source'] == 'Glints'])
        st.markdown(f"""
        <div class="metric-card">
            <h3>🟢 Glints</h3>
            <h1>{glints_count}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        linkedin_count = len(filtered_df[filtered_df['source'] == 'LinkedIn'])
        st.markdown(f"""
        <div class="metric-card">
            <h3>🔷 LinkedIn</h3>
            <h1>{linkedin_count}</h1>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # ========================================================================
    # JOB LISTINGS TABLE
    # ========================================================================
    
    st.markdown("## 📋 Job Listings")
    
    # Prepare display dataframe
    display_df = filtered_df[['job_title', 'company_name', 'posted_date', 'source', 'job_link']].copy()
    display_df['posted_date'] = display_df['posted_date'].dt.strftime('%Y-%m-%d')
    display_df.columns = ['Job Title', 'Company', 'Posted Date', 'Source', 'Link']
    
    # Display interactive table
    st.dataframe(
        display_df,
        column_config={
            "Link": st.column_config.LinkColumn("Apply Link")
        },
        hide_index=True,
        use_container_width=True
    )
    
    # ========================================================================
    # JOB DETAIL VIEW
    # ========================================================================
    
    st.markdown("---")
    st.markdown("## 🔍 Job Details")
    
    # Job selector
    job_options = filtered_df.apply(
        lambda x: f"{x['job_title']} @ {x['company_name']} ({x['source']})",
        axis=1
    ).tolist()
    
    if job_options:
        selected_job_idx = st.selectbox(
            "Select a job to view details:",
            range(len(job_options)),
            format_func=lambda x: job_options[x]
        )
        
        selected_job = filtered_df.iloc[selected_job_idx]
        
        # Job header
        st.markdown(f"""
        <div class="job-card">
            <h2>{selected_job['job_title']}</h2>
            <h4>🏢 {selected_job['company_name']}</h4>
            <p>📍 Source: {selected_job['source']} | 📅 Posted: {selected_job['posted_date'].strftime('%Y-%m-%d') if pd.notna(selected_job['posted_date']) else 'N/A'}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Apply button
        if selected_job['job_link']:
            st.link_button(
                "🚀 Apply Now",
                selected_job['job_link'],
                use_container_width=True
            )
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Enhanced display for responsibilities and qualifications
        col_resp, col_qual = st.columns(2)
        
        with col_resp:
            st.markdown("### 📝 Responsibilities")
            responsibilities = selected_job.get('responsibilities', '')
            if responsibilities and responsibilities.strip():
                st.markdown(f"""
                <div class="info-card">
                    {responsibilities.replace(chr(10), '<br>')}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("No specific responsibilities section found.")
        
        with col_qual:
            st.markdown("### ✅ Qualifications")
            qualifications = selected_job.get('qualifications', '')
            if qualifications and qualifications.strip():
                st.markdown(f"""
                <div class="info-card">
                    {qualifications.replace(chr(10), '<br>')}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.info("No specific qualifications section found.")
        
        # Full description in expander
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("📄 View Full Job Description", expanded=False):
            full_desc = selected_job.get('full_description', '')
            if full_desc:
                st.markdown(full_desc)
            else:
                st.info("Full description not available.")
    else:
        st.info("No jobs found matching your filters.")
    
    # ========================================================================
    # FOOTER
    # ========================================================================
    
    st.markdown("---")
    st.markdown(
        f"<p style='text-align: center; color: #888;'>Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"Data scraped from Jobstreet, Glints, and LinkedIn</p>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
