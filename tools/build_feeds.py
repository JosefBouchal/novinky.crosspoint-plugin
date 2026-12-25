#!/usr/bin/env python3
"""Roztřídí RSS Novinky.cz do JSON seznamů podle rubrik (jen titulek, perex, odkaz)."""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

RSS = "https://www.novinky.cz/rss"
NS = "{https://www.seznam.cz}"
OUT = Path(__file__).resolve().parent.parent / "feeds"
SKIP = "/clanek/vtipy-"  # obrázkové vtipy nemají žádný text ke čtení
KEEP = 60  # článků na rubriku; starší se zahodí
# soubor -> štítky z <szn:sections>; None = vše
FEEDS = {
    "vse": None,
    "domaci": {"Domácí"},
    "zahranicni": {"Zahraniční", "Válka na Ukrajině"},
    "krimi": {"Krimi"},
    "ekonomika": {"Ekonomika"},
    "kultura": {"Kultura"},
    "lifestyle": {"Lifestyle", "Koktejl"},
    "technika": {"Internet a PC", "Věda a školy"},
}


def parse(data):
    rows = []
    for item in ET.fromstring(data).iter("item"):
        title, url = item.findtext("title"), item.findtext("link")
        date = item.findtext("pubDate")
        if not (title and url and date):
            continue
        when = parsedate_to_datetime(date).astimezone(timezone.utc)
        if SKIP in url:
            continue
        rows.append({
            "id": item.findtext("guid") or url,
            "title": title.strip(),
            "perex": (item.findtext("description") or "").strip()[:200],
            "url": url.strip(),
            "date": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sections": [v.text for v in item.findall(f"{NS}sections/value") if v.text],
        })
    return rows


def main():
    if len(sys.argv) > 1:
        data = Path(sys.argv[1]).read_bytes()
    else:
        with urllib.request.urlopen(RSS, timeout=30) as r:
            data = r.read()
    rows = parse(data)
    if not rows:
        sys.exit("RSS neobsahuje žádné články, seznamy nechávám beze změny")
    OUT.mkdir(exist_ok=True)
    for name, tags in FEEDS.items():
        path = OUT / f"{name}.json"
        old = json.loads(path.read_text("utf-8"))["items"] if path.exists() else []
        merged = {r["id"]: r for r in old if SKIP not in r["url"]}
        merged.update({r["id"]: r for r in rows if tags is None or tags & set(r["sections"])})
        items = sorted(merged.values(), key=lambda r: r["date"], reverse=True)[:KEEP]
        path.write_text(json.dumps({"items": items}, ensure_ascii=False, indent=1) + "\n", "utf-8")
        print(f"{name}: {len(items)}")


if __name__ == "__main__":
    main()
