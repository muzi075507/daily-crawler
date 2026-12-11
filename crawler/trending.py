"""Fetch the most-starred repositories created in the last N days.

Uses GitHub's public search API, no token needed (60 requests/hour
unauthenticated -- one run a day is far below that). This approximates
"trending" without scraping any page.
"""

from datetime import date, timedelta
from urllib.parse import urlencode

from crawler.http import get_json

API_URL = "https://api.github.com/search/repositories"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "daily-crawler/1.0 (personal tracker)",
}


def since_date(days=7, today=None):
    today = today or date.today()
    return (today - timedelta(days=days)).isoformat()


def parse_trending_payload(payload):
    repos = []
    for item in payload.get("items", []):
        repos.append({
            "full_name": item["full_name"],
            "url": item["html_url"],
            "stars": item["stargazers_count"],
            "language": item.get("language") or "",
            "description": (item.get("description") or "").replace("\n", " "),
        })
    return repos


def build_search_url(days=7, per_page=10, today=None):
    """Build the search URL. Query params are URL-encoded: a raw '>' in
    the query breaks some proxies (connection closed, no response)."""
    params = {
        "q": f"created:>{since_date(days, today)}",
        "sort": "stars",
        "order": "desc",
        "per_page": per_page,
    }
    return f"{API_URL}?{urlencode(params)}"


def fetch_trending(days=7, per_page=10):
    return parse_trending_payload(get_json(build_search_url(days, per_page), HEADERS))
