import feedparser
import pandas as pd
from datetime import datetime, timedelta
import time
from bs4 import BeautifulSoup
import re
import urllib.parse

# Extended list of major biotech/life science companies
COMPANIES = [
    "Thermo Fisher Scientific",
    "Qiagen",
    "Takara Bio",
    "Roche Diagnostics",
    "Illumina",
    "Agilent Technologies",
    "Danaher Corporation",
    "Merck KGaA Life Science",  # MilliporeSigma
    "Bio-Rad Laboratories",
    "10x Genomics"
]

def get_google_news_rss(query):
    # Fetch news from the last 7 days (when:7d)
    encoded_query = urllib.parse.quote(query)
    base = "https://news.google.com/rss/search"
    return f"{base}?q={encoded_query}+when:7d&hl=en-US&gl=US&ceid=US:en"

def extract_image_from_summary(html_content):
    """Extracts the first image source from HTML summary."""
    try:
        if not html_content:
            return None
        soup = BeautifulSoup(html_content, 'html.parser')
        img = soup.find('img')
        if img and img.get('src'):
            return img['src']
        return None
    except:
        return None

def clean_summary(html_content):
    """Cleans up the Google News summary (which is often just links)."""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        # Google News RSS summaries are mainly links. We might just return the text
        # or keep the HTML if it contains a snippet.
        # Often it's better to just show the title for Google News as the summary is messy.
        return soup.get_text()
    except:
        return html_content

def fetch_company_news(company_name):
    """Fetches news for a specific company."""
    url = get_google_news_rss(company_name)
    print(f"Fetching {company_name}...")
    try:
        feed = feedparser.parse(url)
        entries = []
        for entry in feed.entries:
            title = entry.get('title', 'No Title')
            link = entry.get('link', '#')
            # Description often contains the image
            description = entry.get('description', '')
            published = entry.get('published', '')
            
            # Extract Image
            image_url = extract_image_from_summary(description)
            
            # Parse Date for filtering/sorting
            try:
                # Common Google News format: "Mon, 09 Feb 2026 04:38:00 GMT"
                pub_date_obj = datetime(*entry.published_parsed[:6])
            except:
                pub_date_obj = datetime.now()

            entries.append({
                "Company": company_name,
                "Title": title,
                "Link": link,
                "Image": image_url,
                "Published": published,
                "DateObj": pub_date_obj,
                "Source": entry.get('source', {}).get('title', 'Google News')
            })
        return entries
    except Exception as e:
        print(f"Error fetching {company_name}: {e}")
        return []

def get_all_news():
    """Aggregates news from all companies."""
    all_news = []
    for company in COMPANIES:
        news_items = fetch_company_news(company)
        all_news.extend(news_items)
        time.sleep(0.5) # Be nice to Google
    
    df = pd.DataFrame(all_news)
    return df
