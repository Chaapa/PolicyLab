"""Opt-in public Colorado headlines. No query or bill text ever leaves the machine."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import threading
import time
from urllib.parse import urlsplit
from xml.etree import ElementTree

import requests

FEEDS = {"The Colorado Sun": "https://coloradosun.com/feed/",
         "Colorado Public Radio": "https://www.cpr.org/feed/"}
LIMIT = 2_500_000
_lock = threading.Lock()
_cache = {}
_last = None


def parse_feed(source, body):
    if len(body)>LIMIT or b"<!DOCTYPE" in body.upper() or b"\0" in body:
        raise ValueError("Invalid feed")
    root = ElementTree.fromstring(body)
    result = []
    for item in root.findall("./channel/item")[:40]:
        url = (item.findtext("link") or "").strip()
        title = " ".join((item.findtext("title") or "").split())[:220]
        parts = urlsplit(url)
        if not title or parts.scheme!="https" or parts.netloc!=urlsplit(FEEDS[source]).netloc:
            continue
        try:
            date = parsedate_to_datetime(item.findtext("pubDate") or "").astimezone(timezone.utc)
        except (ValueError,TypeError,OverflowError):
            continue
        result.append(dict(source=source,title=title,date=date.isoformat(),url=url))
    if not result:
        raise ValueError("No current headlines")
    return result


def fetch(source):
    try:
        with requests.get(FEEDS[source],timeout=(2,4),allow_redirects=False,stream=True,
                          headers={"User-Agent":"PolicyLab/0.6 Colorado RSS reader"}) as response:
            if response.status_code != 200:
                return None
            body = bytearray()
            for chunk in response.iter_content(16384):
                body.extend(chunk)
                if len(body)>LIMIT:
                    return None
        return parse_feed(source,bytes(body))
    except (requests.RequestException,ValueError,ElementTree.ParseError):
        return None


def headlines(refresh=False):
    global _last
    with _lock:
        now = time.monotonic()
        if _last is None or now-_last >= (60 if refresh else 900):
            with ThreadPoolExecutor(max_workers=2) as pool:
                for source,items in zip(FEEDS,pool.map(fetch,FEEDS)):
                    if items:
                        _cache[source] = dict(items=items,at=datetime.now(timezone.utc).isoformat(),stale=False)
                    else:
                        _cache.setdefault(source,dict(items=[],at=None))["stale"] = True
            _last = now
        rows = {r["url"]:r for block in _cache.values() for r in block["items"]}
        return dict(items=sorted(rows.values(),key=lambda r:r["date"],reverse=True),
                    feeds=[dict(source=s,url=FEEDS[s],at=b["at"],stale=b["stale"]) for s,b in _cache.items()])
