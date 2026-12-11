"""Fetch the latest published NAV for a fund from Eastmoney's public API.

The API returns the most recently published net value (FSRQ = NAV date,
DWJZ = unit NAV, JZZZL = daily change %). QDII funds publish with a lag,
so the returned date is usually one or two days before today -- that is
the latest published value, recorded as-is.
"""

import time

from crawler.http import get_json

API_URL = ("https://api.fund.eastmoney.com/f10/lsjz"
           "?fundCode={code}&pageIndex=1&pageSize=1")
HEADERS = {
    "Referer": "https://fund.eastmoney.com/",
    "User-Agent": "daily-crawler/1.0 (personal tracker)",
}


def parse_nav_payload(payload):
    """Parse one lsjz API response into (nav_date, nav, change_pct)."""
    items = (payload.get("Data") or {}).get("LSJZList") or []
    if not items:
        return None
    row = items[0]
    change = row.get("JZZZL")
    return {
        "date": row["FSRQ"],
        "nav": float(row["DWJZ"]),
        "change_pct": float(change) if change not in (None, "") else None,
    }


def fetch_nav(code):
    """Fetch the latest NAV for one fund code. Returns None on no data."""
    payload = get_json(API_URL.format(code=code), HEADERS)
    return parse_nav_payload(payload)


def collect_navs(funds, delay=0.2):
    """Fetch NAVs for a list of {"code", "name"} funds.

    Returns (rows, errors): rows is a list of dicts with code, name, date,
    nav, change_pct; errors is a list of (code, error message) for funds
    that failed, so one failure never stops the whole run.
    """
    rows, errors = [], []
    for fund in funds:
        try:
            nav = fetch_nav(fund["code"])
            if nav is None:
                errors.append((fund["code"], "no NAV data returned"))
                continue
            rows.append({"code": fund["code"], "name": fund["name"], **nav})
        except Exception as e:  # noqa: BLE001 - keep the daily run going
            errors.append((fund["code"], str(e)))
        if delay:
            time.sleep(delay)
    return rows, errors
