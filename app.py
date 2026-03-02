import streamlit as st
import pandas as pd
from news_fetcher import get_all_news, fetch_open_access_journals, get_full_text_from_url, COMPANIES
from datetime import datetime
import time

# Page Configuration
st.set_page_config(
    page_title="Biotech Weekly",
    page_icon="🧬",
    layout="wide"
)

# Initialize Session State
if 'selected_articles' not in st.session_state:
    st.session_state['selected_articles'] = {}

def toggle_item(link, row_dict):
    if link in st.session_state['selected_articles']:
        del st.session_state['selected_articles'][link]
    else:
        st.session_state['selected_articles'][link] = row_dict

def clear_selection():
    st.session_state['selected_articles'] = {}

# Title
st.title("🧬 Biotech Industry News & Product Updates")
st.markdown("Latest updates from major life science companies, open access journals, and full-text export for NotebookLLM.")

# Sidebar Settings
st.sidebar.header("Navigation")
view_mode = st.sidebar.radio("Select View", [
    "General News (No Paywalls)", 
    "Product Updates Library", 
    "Open Access Journals & Pubs"
])

st.sidebar.header("Filter Topics/Companies")
selected_companies = st.sidebar.multiselect(
    "Select Companies/Journals",
    options=COMPANIES + ["PNAS", "PLOS Biology", "eLife", "Genome Biology"],
    default=COMPANIES
)

refresh_button = st.sidebar.button("Refresh Feeds")

# Cache Data Fetching
if 'industry_news' not in st.session_state or refresh_button:
    with st.spinner("Fetching latest general news..."):
        st.session_state['industry_news'] = get_all_news(is_product=False)
if 'product_news' not in st.session_state or refresh_button:
    with st.spinner("Fetching latest product updates..."):
        st.session_state['product_news'] = get_all_news(is_product=True)
if 'oa_news' not in st.session_state or refresh_button:
    with st.spinner("Fetching Open Access Journals..."):
        st.session_state['oa_news'] = fetch_open_access_journals()

# Export Logic in Sidebar
st.sidebar.markdown("---")
st.sidebar.header("📤 Export to NotebookLLM")
st.sidebar.write(f"Selected Items: {len(st.session_state['selected_articles'])}")
st.sidebar.button("Clear Selection", on_click=clear_selection)

def build_export_text():
    export_text = "# Biotech Open Knowledge Export\n\n"
    for link, article in st.session_state['selected_articles'].items():
        export_text += f"## {article['Title']}\n"
        export_text += f"**Category/Company:** {article['Company']} | **Source:** {article['Source']} | **Date:** {article['Published']}\n\n"
        export_text += f"### Abstract/Summary\n{article.get('Summary', '')}\n\n"
        
        # --- NEW FULL TEXT ACQUISITION ---
        if article.get('Type') == "Open Access Journal" or "news.google.com" not in link:
            # Safely attempt full extraction
            full_text = get_full_text_from_url(link)
            if full_text and "failed" not in full_text.lower() and len(full_text) > 100:
                export_text += f"### Full Text Extract\n{full_text}\n\n"
            else:
                 export_text += f"-- Full text fallback --\n{full_text}\n\n"
        else:
            export_text += f"*(Full text requires manual visit: [Read more]({link}))*\n\n"
        
        export_text += f"---\n\n"
    return export_text

if st.session_state['selected_articles']:
    st.sidebar.download_button(
        label="Download Full-Text Markdown (.md)",
        data=build_export_text(),
        file_name=f"biotech_export_full_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
        mime="text/markdown"
    )

# Display Logic
if view_mode.startswith("General News"):
    df = st.session_state['industry_news']
    st.header("📰 General Industry News")
    st.info("Filtered for freely accessible sources. Extracted without requiring login.")
elif view_mode.startswith("Product Updates"):
    df = st.session_state['product_news']
    st.header("🆕 Product Updates Library")
else:
    df = st.session_state['oa_news']
    st.header("🔬 Open Access Journals & Pubs")
    st.info("Academic papers and research news from PNAS, PLOS Biology, eLife, etc. Full text easily scannable!")

if not df.empty:
    df_display = df[df['Company'].isin(selected_companies)]
    df_display = df_display.sort_values(by='DateObj', ascending=False)
    
    unique_companies = df_display['Company'].unique()
    if unique_companies.size > 0:
        tabs = st.tabs(unique_companies.tolist())
        for i, company in enumerate(unique_companies):
            with tabs[i]:
                company_news = df_display[df_display['Company'] == company]
                if company_news.empty:
                    st.info("No recent items found.")
                else:
                    for index, row in company_news.iterrows():
                        with st.container():
                            col1, col2 = st.columns([1, 4])
                            with col1:
                                if row.get('Image'):
                                    st.image(row['Image'], use_container_width=True)
                                else:
                                    st.markdown("📷 *No Image*")
                            
                            with col2:
                                st.markdown(f"### [{row['Title']}]({row['Link']})")
                                st.caption(f"Source: {row['Source']} | {row['Published']}")
                                
                                st.checkbox(
                                    "Select for NotebookLLM Analysis (Full Text Extraction)", 
                                    value=row['Link'] in st.session_state['selected_articles'],
                                    key=f"chk_{index}_{row.get('Type', 'News')}",
                                    on_change=toggle_item,
                                    kwargs={"link": row['Link'], "row_dict": row.to_dict()}
                                )
                            st.divider()
    else:
        st.info("No results match the selected filter.")
else:
    st.warning("No information found. Check your internet connection or try refreshing.")

# Footer
st.sidebar.markdown("---")
st.sidebar.caption("Data: Google News RSS + Open Access FEEDS | Built with Streamlit")
