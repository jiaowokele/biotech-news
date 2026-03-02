import feedparser
import pandas as pd
from datetime import datetime, timedelta
import time
from bs4 import BeautifulSoup
import base64
import re
import urllib.parse
import requests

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

# Full text and Open Access tracking
PAYWALL_SOURCES = [
    "Bloomberg", "The Wall Street Journal", "Financial Times", 
    "STAT", "Endpoints News", "The New York Times", "Forbes", 
    "Barron's", "Seeking Alpha", "Harvard Business Review"
]

OPEN_ACCESS_FEEDS = {
    "PNAS": "http://www.pnas.org/action/showFeed?type=etoc&feed=rss&jc=pnas",
    "PLOS Biology": "https://journals.plos.org/plosbiology/feed/atom", 
    "eLife": "https://elifesciences.org/rss/recent.xml",
    "Genome Biology": "https://genomebiology.biomedcentral.com/articles/most-recent/rss"
}

def get_google_news_rss(query):
    # Fetch news from the last 7 days (when:7d)
    encoded_query = urllib.parse.quote(query)
    base = "https://news.google.com/rss/search"
    return f"{base}?q={encoded_query}+when:7d&hl=en-US&gl=US&ceid=US:en"

def get_google_product_news_rss(company_name):
    # Fetch product related news from the last 30 days
    query = f'"{company_name}" AND ("product" OR "launch" OR "release" OR "approval" OR "FDA")'
    encoded_query = urllib.parse.quote(query)
    base = "https://news.google.com/rss/search"
    return f"{base}?q={encoded_query}+when:30d&hl=en-US&gl=US&ceid=US:en"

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

def fetch_company_news(company_name, is_product=False):
    """Fetches news or product updates for a specific company."""
    if is_product:
        url = get_google_product_news_rss(company_name)
        print(f"Fetching Product Updates for {company_name}...")
    else:
        url = get_google_news_rss(company_name)
        print(f"Fetching News for {company_name}...")
        
    try:
        feed = feedparser.parse(url)
        entries = []
        for entry in feed.entries:
            title = entry.get('title', 'No Title')
            link = entry.get('link', '#')
            source_name = entry.get('source', {}).get('title', 'Google News')
            
            # Filter out Paywalled Sources (No Login Requirement)
            if any(pw in source_name for pw in PAYWALL_SOURCES):
                continue
            
            description = entry.get('description', '')
            published = entry.get('published', '')

            # Extract Image
            image_url = extract_image_from_summary(description)
            text_summary = clean_summary(description)
            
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
                "Summary": text_summary,
                "Published": published,
                "DateObj": pub_date_obj,
                "Source": source_name,
                "Type": "Product" if is_product else "News"
            })
        return entries
    except Exception as e:
        print(f"Error fetching {company_name}: {e}")
        return []

def get_all_news(is_product=False):
    """Aggregates news or products from all companies."""
    all_news = []
    for company in COMPANIES:
        news_items = fetch_company_news(company, is_product=is_product)
        all_news.extend(news_items)
        time.sleep(0.5) # Be nice to Google
    
    df = pd.DataFrame(all_news)
    return df

def fetch_open_access_journals():
    """Fetches purely academic open access full-text available journals."""
    print("Fetching Open Access Journals...")
    all_news = []
    for journal_name, url in OPEN_ACCESS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]: # Get top 15 recent
                pub_date_obj = datetime.now()
                if entry.get('published_parsed'):
                    pub_date_obj = datetime(*entry.published_parsed[:6])
                
                # Cleanup description/abstract
                description = entry.get('description', '')
                soup = BeautifulSoup(description, 'html.parser')
                text_summary = soup.get_text()[:500] + "..." if len(soup.get_text()) > 500 else soup.get_text()

                all_news.append({
                    "Company": journal_name, # Use journal name as category
                    "Title": entry.get('title', 'No Title'),
                    "Link": entry.get('link', '#'),
                    "Image": None,
                    "Summary": text_summary,
                    "Published": entry.get('published', ''),
                    "DateObj": pub_date_obj,
                    "Source": journal_name,
                    "Type": "Open Access Journal"
                })
        except Exception as e:
            print(f"Error fetching {journal_name}: {e}")
    return pd.DataFrame(all_news)

def get_full_text_from_url(url):
    """Attempts to scrape the full paragraph text from a URL for NotebookLLM export."""
    # Note: Google News RSS URLs use a redirect that blocks programmatic requests without JS.
    # For direct Open Access links, this will perfectly capture the full text!
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, headers=headers, timeout=8)
        if r.status_code == 200:
            soup = BeautifulSoup(r.text, 'html.parser')
            # Simply extract all paragraph texts
            paragraphs = soup.find_all('p')
            text = [p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 20]
            if text:
                return "\n\n".join(text)
        return "Full text extraction failed or blocked by source (No Login / Paywall). Please click link to read."
    except Exception as e:
        return f"Could not fetch full text: {str(e)}"


