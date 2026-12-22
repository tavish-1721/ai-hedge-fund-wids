"""Week 3: free news headlines from Google News RSS. No API key needed."""
import calendar
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

import feedparser

RSS = "https://news.google.com/rss/search?q={q}+when:{days}d&hl=en-IN&gl=IN&ceid=IN:en"


def fetch_headlines(company: str, days: int = 7, max_items: int = 25) -> list[dict]:
    """Return recent headlines about a company, newest first.

    Each item: {"title", "source", "published" (YYYY-MM-DD), "link"}.
    Search with the company NAME ("Tata Consultancy Services"), not the ticker.
    """
    days = max(1, min(int(days), 30))
    feed = feedparser.parse(RSS.format(q=quote_plus(f'"{company}"'), days=days))
    if getattr(feed, "bozo", False) and not feed.entries:
        raise ConnectionError(f"Could not read Google News: {getattr(feed, 'bozo_exception', 'unknown error')}")

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    items, seen = [], set()
    for e in feed.entries:
        title = e.get("title", "")
        source = e.get("source", {}).get("title", "") if isinstance(e.get("source"), dict) else ""
        if source and title.endswith(" - " + source):  # Google appends " - Source" to titles
            title = title[: -len(" - " + source)]
        key = title.lower()[:80]
        if not title or key in seen:  # same story from many outlets: keep one
            continue
        seen.add(key)
        published = None
        if e.get("published_parsed"):
            published = datetime.fromtimestamp(calendar.timegm(e.get("published_parsed")), tz=timezone.utc)
            if published < cutoff:
                continue
        items.append({
            "title": title,
            "source": source,
            "published": published.strftime("%Y-%m-%d") if published else "unknown",
            "link": e.get("link", ""),
        })
    items.sort(key=lambda x: x["published"], reverse=True)
    return items[:max_items]


if __name__ == "__main__":
    import sys
    name = sys.argv[1] if len(sys.argv) > 1 else "Tata Consultancy Services"
    for h in fetch_headlines(name):
        print(f"{h['published']}  {h['source'][:20]:20s}  {h['title']}")
