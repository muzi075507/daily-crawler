"""Run all three daily crawlers and save results under data/.

- Fund NAVs (funds.json) -> data/navs.csv (append, dedup by date+code)
- Gold spot price          -> data/gold.csv (append one row per run day)
- GitHub trending repos    -> data/trending-YYYY-MM-DD.md (one file per day)

Run locally with:  python -m crawler.run_all
"""

import csv
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.funds import collect_navs  # noqa: E402
from crawler.gold import fetch_gold_price  # noqa: E402
from crawler.trending import fetch_trending  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")

NAV_FIELDS = ["date", "code", "name", "nav", "change_pct"]
GOLD_FIELDS = ["date", "price_usd", "updated_at"]


def append_csv(path, fields, rows, dedup_keys):
    """Append rows to a CSV, skipping rows whose dedup key already exists."""
    existing = set()
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                existing.add(tuple(row[k] for k in dedup_keys))
    new_rows = [r for r in rows
                if tuple(str(r[k]) for k in dedup_keys) not in existing]
    write_header = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if write_header:
            writer.writeheader()
        writer.writerows(new_rows)
    return len(new_rows)


def save_fund_navs(today):
    with open(os.path.join(ROOT, "funds.json"), encoding="utf-8") as f:
        funds = json.load(f)
    rows, errors = collect_navs(funds)
    for code, err in errors:
        print(f"  ! fund {code} failed: {err}", file=sys.stderr)
    path = os.path.join(DATA_DIR, "navs.csv")
    added = append_csv(path, NAV_FIELDS, rows, dedup_keys=["date", "code"])
    print(f"fund NAVs: {len(rows)} fetched, {added} new rows -> {path}")
    return added


def save_gold_price(today):
    gold = fetch_gold_price()
    row = {"date": today, "price_usd": gold["price_usd"],
           "updated_at": gold["updated_at"]}
    path = os.path.join(DATA_DIR, "gold.csv")
    added = append_csv(path, GOLD_FIELDS, [row], dedup_keys=["date"])
    print(f"gold: ${gold['price_usd']:.2f}/oz, {added} new row -> {path}")
    return added


def save_trending(today):
    repos = fetch_trending(days=7, per_page=10)
    path = os.path.join(DATA_DIR, f"trending-{today}.md")
    lines = [f"# GitHub trending (repos created in the last 7 days)",
             f"",
             f"Date: {today}  |  Source: GitHub search API, sorted by stars",
             f""]
    for i, r in enumerate(repos, 1):
        lang = f" · {r['language']}" if r["language"] else ""
        lines.append(f"{i}. [{r['full_name']}]({r['url']}) "
                     f"★ {r['stars']:,}{lang}")
        if r["description"]:
            lines.append(f"   {r['description']}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"trending: {len(repos)} repos -> {path}")
    return len(repos)


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    today = date.today().isoformat()
    print(f"daily crawl {today}")
    failures = []
    for name, fn in [("fund NAVs", save_fund_navs),
                     ("gold", save_gold_price),
                     ("trending", save_trending)]:
        try:
            fn(today)
        except Exception as e:  # noqa: BLE001 - one collector must not kill the others
            print(f"  ! {name} failed: {e}", file=sys.stderr)
            failures.append(name)
    if failures:
        print(f"failed collectors: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
