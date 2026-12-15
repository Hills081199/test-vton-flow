#!/usr/bin/env python3
"""Download a few freely licensed garment photos (Wikimedia Commons) into data/samples/ for testing.
  python scripts/fetch_samples.py [--out data/samples]

Only CC0 / CC BY-SA images of clothes. Nothing is committed (data/ is git-ignored); SOURCES.md records
page URL + licence per file. Please keep the attribution if you redistribute any of them.
"""
import argparse
import os
import time
import urllib.parse

import requests

UA = {"User-Agent": "von-tryon-sample-fetcher/0.1 (python-requests)"}
SAMPLES = [  # (local name, Commons file title, licence, note)
    ("polo_wp_cc0.jpg", "WP polo shirt FRONT Merchandise shots-24 cropped.jpg", "CC0", "worn by a model -> photo_type=model"),
    ("top_hoodie_cc0.jpg", "Hoodie m7agar.jpg", "CC0", "flat-lay"),
    ("top_blouse_met_cc0.jpg", "Blouse MET CI63.38.3 F.jpg", "CC0", "vintage blouse on a mannequin"),
    ("pants_chino_ccbysa.jpg", "Chino pants.jpg", "CC BY-SA 3.0", "flat-lay"),
    ("pants_jeans_met_cc0.jpg", "Jeans MET 1978.175.3 B.jpg", "CC0", "brown trousers, BACK view"),
    ("onepiece_skirtsuit_cc0.jpg", "Skirt Suit.jpg", "CC0", "vintage dress suit on a mannequin"),
]


def fetch(title: str, width: int = 960) -> bytes:
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(title) + f"?width={width}"
    for attempt in range(6):
        r = requests.get(url, headers=UA, timeout=60)
        if r.status_code == 200:
            return r.content
        time.sleep(8 * (attempt + 1))  # 429 = rate limited: back off
    raise RuntimeError(f"cannot download {title}: HTTP {r.status_code}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "data", "samples"))
    ap.add_argument("--only", help="download just this local name (for a quick check)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    lines = ["# data/samples - source & licence (Wikimedia Commons)\n"]
    for name, title, lic, note in SAMPLES:
        if a.only and a.only != name:
            continue
        data = fetch(title)
        with open(os.path.join(a.out, name), "wb") as f:
            f.write(data)
        page = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(title.replace(" ", "_"))
        lines.append(f"- `{name}` - {page} - {lic} - {note}\n")
        print("ok", name, len(data), "bytes")
        time.sleep(3)
    with open(os.path.join(a.out, "SOURCES.md"), "w", encoding="utf-8") as f:
        f.writelines(lines)


if __name__ == "__main__":
    main()
