import requests
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)

CLUB_ID = "CKM1Q4Y"
URL = f"https://api.nevobo.nl/export/vereniging/{CLUB_ID}/programma.rss"

headers = {
    "User-Agent": "Mozilla/5.0"
}

try:
    response = requests.get(URL, headers=headers, timeout=30)
    response.raise_for_status()

    xml = ET.fromstring(response.content)
    matches = []

    for item in xml.findall(".//item"):
        match = {
            "title": item.findtext("title", default=""),
            "description": item.findtext("description", default=""),
            "date": item.findtext("pubDate", default=""),
            "link": item.findtext("link", default="")
        }
        matches.append(match)

    data = {
        "updated": datetime.now(ZoneInfo("Europe/Amsterdam")).isoformat(),
        "matches": matches
    }

    (OUT / "program.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"{len(matches)} wedstrijden opgehaald.")

except Exception as e:
    print("Fout bij ophalen programma:", e)
    raise
