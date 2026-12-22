"""Week 3: the Sentiment Analyst's tools, served over MCP.

Same rules as technical_server.py: no print() in here, use log().
"""
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

sys.path.append(str(Path(__file__).resolve().parent))
from news import fetch_headlines  # noqa: E402

mcp = FastMCP("sentiment")


def log(*args):
    print(*args, file=sys.stderr)


@mcp.tool()
def get_news_headlines(company_name: str, days: int = 7) -> dict:
    """Get recent news headlines (max 25, newest first) about a company from Google News.
    Use the company's full name, e.g. 'Tata Consultancy Services' or 'HDFC Bank', not the ticker.
    days is how far back to look, between 1 and 30."""
    try:
        items = fetch_headlines(company_name, days=days)
    except Exception as e:
        return {"error": f"News fetch failed: {e}"}
    log(f"[sentiment] {company_name}: {len(items)} headlines")
    if not items:
        return {"company": company_name, "headlines": [],
                "note": "No headlines found. Try a different name or a longer window."}
    return {"company": company_name, "days": days, "count": len(items),
            "headlines": [{"date": h["published"], "source": h["source"], "title": h["title"]} for h in items]}


if __name__ == "__main__":
    mcp.run()
