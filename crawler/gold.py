"""Fetch the current gold spot price (XAU, USD per troy ounce).

Source: gold-api.com free endpoint, no API key needed.
"""

from crawler.http import get_json

API_URL = "https://api.gold-api.com/price/XAU"
HEADERS = {"User-Agent": "daily-crawler/1.0 (personal tracker)"}


def parse_gold_payload(payload):
    return {
        "price_usd": float(payload["price"]),
        "updated_at": payload.get("updatedAt", ""),
    }


def fetch_gold_price():
    return parse_gold_payload(get_json(API_URL, HEADERS))
