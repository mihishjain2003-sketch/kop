# stock_news_app.py
# Streamlit app — Google Stock News from Last Week

import streamlit as st
import feedparser
import pandas as pd
from datetime import datetime, timedelta, timezone
from dateutil import parser as dateparser
import urllib.parse
import requests

# ---------------- Helper functions ----------------

def google_rss_url(query: str):
    """Return Google News RSS URL for a given query"""
    return f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}"

def fetch_feed(query):
    """Fetch RSS feed entries for a search query"""
    url = google_rss_url(query)
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
    feed = feedparser.parse(resp.content)
    return feed.entries

def parse_entry(e):
    """Extract useful fields from an RSS entry"""
    title = e.get("title", "")
    link = e.get("link", "")
    published = e.get("published", "")
    try:
        published_dt = dateparser.parse(published)
    except Exception:
        published_dt = None
    source = ""
    if " - " in title:
        parts = title.rsplit(" - ", 1)
        title, source = parts[0], parts[1]
    summary = e.get("summary", "")
    return {
        "title": title.strip(),
        "source": source.strip(),
        "link": link,
        "summary": summary,
        "published": published_dt
    }

def filter_last_days(df, days=7):
    """Filter news articles published within last N days"""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    return df[df["published"].notnull() & (df["published"] >= cutoff)]

# ---------------- Streamlit App UI ----------------

st.set_page_config(page_title="Google Stock News", layout="wide")
st.title("📰 Google Stock News — Last Week")

mode = st.radio("Choose Mode:", ["All Market News", "Search by Company/Ticker"])
keywords = st.text_input("Enter stock tickers or company names (comma-separated):", "AAPL, Tesla, Nifty 50")
days = st.slider("Show news from last N days:", 1, 14, 7)
max_articles = st.slider("Max articles per keyword:", 5, 100, 50)

if st.button("Fetch News"):
    # Prepare search queries
    if mode == "All Market News":
        queries = ["stock market", "share market", "financial news", "Nifty 50", "Sensex"]
    else:
        queries = [k.strip() + " stock" for k in keywords.split(",") if k.strip()]

    all_rows = []

    # Fetch news for each query
    with st.spinner("Fetching latest news..."):
        for q in queries:
            entries = fetch_feed(q)
            for e in entries[:max_articles]:
                row = parse_entry(e)
                row["query"] = q
                all_rows.append(row)

    # Display results
    if not all_rows:
        st.warning("No news articles found.")
    else:
        df = pd.DataFrame(all_rows)
        df["published"] = pd.to_datetime(df["published"], utc=True)
        df = filter_last_days(df, days)
        df = df.sort_values("published", ascending=False).reset_index(drop=True)

        st.success(f"Fetched {len(df)} articles from the last {days} days")

        for _, r in df.iterrows():
            st.markdown(f"**[{r['title']}]({r['link']})**")
            if r['source']:
                st.caption(f"Source: {r['source']} | {r['published'].strftime('%Y-%m-%d %H:%M')}")
            else:
                st.caption(f"Published: {r['published'].strftime('%Y-%m-%d %H:%M')}")
            st.write(r['summary'])
            st.write("---")

        # Download button
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("💾 Download as CSV", csv, "stock_news.csv", "text/csv")
