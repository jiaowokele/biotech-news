import streamlit as st
import pandas as pd
from news_fetcher import get_all_news, COMPANIES
from datetime import datetime
import time

# Page Configuration
st.set_page_config(
    page_title="Biotech Weekly",
    page_icon="🧬",
    layout="wide"
)

# Title
st.title("🧬 Biotech Industry News - Weekly Update")
st.markdown("Latest updates from major life science companies (Last 7 Days).")

# Sidebar
st.sidebar.header("Filter Companies")
selected_companies = st.sidebar.multiselect(
    "Select Companies",
    options=COMPANIES,
    default=COMPANIES
)

refresh_button = st.sidebar.button("Refresh News")

if 'industry_news' not in st.session_state or refresh_button:
    with st.spinner("Fetching latest industry updates..."):
        # We fetch all companies for now to build the full dataset
        # In a real app, we might optimize query based on selection
        # But here efficiency is fine for 10 RSS feeds.
        # Actually, let's filter inside get_all_news if we wanted, 
        # but the current implementation fetches all defined in fetcher.
        # Let's adjust filtering in display.
        st.session_state['industry_news'] = get_all_news()

df = st.session_state['industry_news']

if not df.empty:
    # filter
    df_display = df[df['Company'].isin(selected_companies)]
    
    # Sort by date (newest first)
    df_display = df_display.sort_values(by='DateObj', ascending=False)
    
    # Layout: Tabs for Top Companies or All in one timeline?
    # User asked for "each company to have a separate summary/section"
    # Let's use Tabs for the selected companies
    
    # 1. Weekly Overview (All combined)
    st.header("📅 Weekly Headlines")
    
    for index, row in df_display.head(5).iterrows():
        st.markdown(f"**{row['Company']}**: [{row['Title']}]({row['Link']})")
    
    st.markdown("---")
    
    # 2. Company Sections
    # Create tabs for selected companies
    if selected_companies:
        tabs = st.tabs(selected_companies)
        
        for i, company in enumerate(selected_companies):
            with tabs[i]:
                st.subheader(f"{company} News")
                
                # Filter for this company
                company_news = df_display[df_display['Company'] == company]
                
                if company_news.empty:
                    st.info("No recent news found in the last 7 days.")
                else:
                    # Grid Layout for cards
                    # Streamlit doesn't have a native grid, but we can use cols
                    for _, row in company_news.iterrows():
                        with st.container():
                            col1, col2 = st.columns([1, 4])
                            
                            with col1:
                                if row['Image']:
                                    st.image(row['Image'], use_container_width=True)
                                else:
                                    st.markdown("📷 *No Image*")
                            
                            with col2:
                                st.markdown(f"### [{row['Title']}]({row['Link']})")
                                st.caption(f"Source: {row['Source']} | {row['Published']}")
                                # st.markdown(row['Summary']) # Summary is usually just title in Google News
                            
                            st.divider()

else:
    st.warning("No news found. Check your internet connection.")

# Footer
st.sidebar.markdown("---")
st.sidebar.caption("Data: Google News RSS | Updates Weekly")
