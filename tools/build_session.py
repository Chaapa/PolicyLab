"""Rebuild Colorado 2025 bill topic outcomes from official public search results."""
from collections import Counter
import html
import json
from pathlib import Path
import re
import time

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/regions/US/CO/laws/session-2025.json"
SOURCE = "https://leg.colorado.gov/bills/bill-search?sessions%5B%5D=2025+Regular+Session"


def fetch():
    results = {}
    with requests.Session() as session:
        for page in range(1,31):
            response = session.get(SOURCE+"&page="+str(page),timeout=15)
            response.raise_for_status()
            parts = response.text.split('all-bills-data-heading" href="/bills/')[1:]
            if not parts:
                raise ValueError(f"No bills on page {page}")
            for part in parts:
                bid = part.partition('"')[0]
                if not re.fullmatch(r"[SH]B25-\d+",bid):
                    continue
                m = re.search(r'LAST ACTION:\s*</span>\s*(\d\d/\d\d/\d{4})\s*\|\s*([^<>]+)',part)
                if not m:
                    raise ValueError(bid)
                sub = re.findall(r'<li class="p-0 border-0">([^<>]+)</li>',part.partition("SPONSORS:")[0])
                results[bid] = dict(date=m[1],action=html.unescape(m[2].strip()),
                                    topics=[html.unescape(item.strip()) for item in sub])
            time.sleep(.3)
    return results


def write(data):
    # HB25-104 duplicates the title, date, action and topic of HB25-1040.
    if "HB25-104" in data and data.pop("HB25-104")!=data["HB25-1040"]:
        raise ValueError("Check the duplicate bill")
    expected = {f"HB25-{i}" for i in range(1001,1336)} | {f"SB25-{i:03d}" for i in range(1,323)}
    if set(data)!=expected:
        raise ValueError("Unexpected bill identifiers")
    rows = []
    for bid,item in sorted(data.items()):
        # Last actions can miss final dispositions. Use the individual bill pages.
        status = "stopped"
        if item["action"]=="Governor Signed" or bid=="SB25-050":
            status = "law"
        if item["action"]=="Governor Vetoed" or bid=="SB25-086":
            status = "veto"
        if not item["topics"]:
            raise ValueError(bid)
        rows.append(dict(id=bid,status=status,topics=item["topics"]))
    # Cross-check against the legislative statistical summary in the 2025 Digest.
    counts=Counter(r["status"] for r in rows)
    by_origin=Counter(r["id"][0] for r in rows if r["status"]!="stopped")
    if counts!={"law":476,"veto":11,"stopped":170} or by_origin!={"H":216,"S":271}:
        raise ValueError("Reconcile totals with the official Digest")
    OUT.write_text(json.dumps(dict(source=SOURCE,bills=rows),ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
    print(len(rows),counts,by_origin)


if __name__=="__main__":
    write(fetch())
