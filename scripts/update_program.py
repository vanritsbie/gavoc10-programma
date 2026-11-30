
import requests
import json
import re
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "programma.json"

CLUB_ID = "CKM1Q4Y"
URL = f"https://api.nevobo.nl/export/vereniging/{CLUB_ID}/programma.rss"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*"
}

def clean_text(value):
    if not value:
        return ""
    return BeautifulSoup(value, "html.parser").get_text(" ", strip=True)

def parse_datetime(item):
    pubdate = item.findtext("pubDate", default="")

    if pubdate:
        try:
            dt = parsedate_to_datetime(pubdate)
            return dt.astimezone(
                ZoneInfo("Europe/Amsterdam")
            )
        except Exception:
            pass

    description = clean_text(
        item.findtext("description", default="")
    )

    patterns = [
        r"(\d{2}-\d{2}-\d{4})[^\d]*(\d{1,2}:\d{2})",
        r"(\d{4}-\d{2}-\d{2})[^\d]*(\d{1,2}:\d{2})"
    ]

    for pattern in patterns:
        match = re.search(pattern, description)

        if match:
            date_part = match.group(1)
            time_part = match.group(2)

            for fmt in [
                "%d-%m-%Y %H:%M",
                "%Y-%m-%d %H:%M"
            ]:
                try:
                    return datetime.strptime(
                        date_part + " " + time_part,
                        fmt
                    ).replace(
                        tzinfo=ZoneInfo("Europe/Amsterdam")
                    )
                except ValueError:
                    pass

    return None

def split_teams(title):
    separators = [
        " - ",
        " – ",
        " — ",
        " vs ",
        " versus "
    ]

    for separator in separators:
        if separator in title:
            parts = title.split(separator, 1)

            if len(parts) == 2:
                return parts[0].strip(), parts[1].strip()

    return title.strip(), ""

def main():
    response = requests.get(
        URL,
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()

    xml = ET.fromstring(response.content)

    matches = []

    for item in xml.findall(".//item"):
        title = clean_text(
            item.findtext("title", default="")
        )

        description = clean_text(
            item.findtext("description", default="")
        )

        link = item.findtext("link", default="")

        dt = parse_datetime(item)

        home, away = split_teams(title)

        # Alleen wedstrijden waarbij GAVOC'10 betrokken is
        if "gavoc" not in title.lower():
            continue

        if dt is None:
            print("Datum niet herkend:", title)
            continue

        matches.append({
            "date": dt.strftime("%Y-%m-%d"),
            "time": dt.strftime("%H:%M"),
            "home": home,
            "away": away,
            "description": description,
            "link": link
        })

    matches.sort(
        key=lambda m: (m["date"], m["time"])
    )

    data = {
        "updated": datetime.now(
            ZoneInfo("Europe/Amsterdam")
        ).strftime("%d-%m-%Y %H:%M"),
        "matches": matches
    }

    OUT.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print(f"{len(matches)} wedstrijden opgeslagen.")
    print(f"Bestand: {OUT}")

if __name__ == "__main__":
    main()
