#!/usr/bin/env python3
"""Fetch latest MRK1 Steam Community Announcements and update mrk1/index.html."""

from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import re
import sys
import urllib.request

APP_ID = 5623420
COUNT = 5
API_URL = (
    f"https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
    f"?appid={APP_ID}&count={COUNT}&maxlength=0&feeds=steam_community_announcements"
)
STEAM_NEWS_BASE = f"https://store.steampowered.com/news/app/{APP_ID}/view"
START_MARKER = "<!-- STEAM_NEWS_START -->"
END_MARKER = "<!-- STEAM_NEWS_END -->"
TARGET_FILE = pathlib.Path(__file__).resolve().parent.parent / "mrk1" / "index.html"


def fetch_news() -> list[dict]:
    req = urllib.request.Request(
        API_URL,
        headers={"User-Agent": "trunorthinteractive.github.io-news-sync/1.0"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    items = data.get("appnews", {}).get("newsitems", [])
    return items[:COUNT]


def render_items(items: list[dict]) -> str:
    if not items:
        return '        <li class="news-empty">No updates yet.</li>'

    lines: list[str] = []
    for item in items:
        gid = str(int(item["gid"]))
        title = html.escape(item["title"].strip(), quote=False)
        ts = int(item["date"])
        date_obj = dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc)
        iso_date = date_obj.strftime("%Y-%m-%d")
        display_date = f"{date_obj.strftime('%b')} {date_obj.day}, {date_obj.year}"
        url = f"{STEAM_NEWS_BASE}/{gid}"
        lines.append(
            f'        <li>'
            f'<a href="{url}" target="_blank" rel="noopener">'
            f'<time datetime="{iso_date}">{display_date}</time>'
            f'<span class="news-title">{title}</span>'
            f'</a></li>'
        )
    return "\n".join(lines)


def update_html(path: pathlib.Path, rendered: str) -> bool:
    original = path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)([ \t]*{re.escape(END_MARKER)})",
        re.DOTALL,
    )
    if not pattern.search(original):
        raise RuntimeError(
            f"Could not find {START_MARKER} / {END_MARKER} markers in {path}"
        )
    updated = pattern.sub(rf"\g<1>\n{rendered}\n\g<3>", original, count=1)
    if updated == original:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    items = fetch_news()
    rendered = render_items(items)
    changed = update_html(TARGET_FILE, rendered)
    print(f"Fetched {len(items)} Steam news items; updated={changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
