"""Build the single, zoomable Natural Earth map used by both offline and live pages."""
from pathlib import Path
import hashlib
import json
import math
import requests

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_"


def read(name, sources):
    file = ROOT / "runs" / (name + ".geojson")
    url = BASE + file.name
    if not file.exists():
        r = requests.get(url, timeout=60)
        r.raise_for_status()
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(r.content)
    raw = file.read_bytes()
    sources.append(dict(url=url, sha256=hashlib.sha256(raw).hexdigest()))
    return json.loads(raw)["features"]


def project(lon, lat):
    """Web Mercator on a 1000-unit square. Every layer uses the same coordinates."""
    phi = math.radians(max(-85.05112878, min(85.05112878, lat)))
    return (round((lon + 180) * 1000 / 360, 3),
            round(500 - 500 * math.asinh(math.tan(phi)) / math.pi, 3))


def geometry(feature, center, *, alaska=False):
    geom = feature["geometry"]
    polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    paths, islands = [], []
    for polygon in polygons:
        for i, ring in enumerate(polygon):
            points = []
            for lon, lat in ring:
                if alaska and lon > 0:
                    lon -= 360
                pt = project(lon, lat)
                if not points or points[-1] != pt:
                    points.append(pt)
            if points and points[0] == points[-1]:
                points.pop()
            if len(points) < 3:
                continue
            paths.append("M" + " ".join(f"{x},{y}" for x, y in points) + "Z")
            if i == 0:
                x, y = zip(*points)
                islands.append((min(x), min(y), max(x), max(y)))
    if not paths:
        raise ValueError(f"No map outline for {center}")
    # Exclude remote overseas territories from the initial zoom to a country.
    x, y = project(*center)
    target = max(islands, key=lambda a: (a[2]-a[0])*(a[3]-a[1]))
    span = max(target[2]-target[0], target[3]-target[1], 0.1)
    near = [a for a in islands if a[0] <= target[2] + span*.36 and a[2] >= target[0] - span*.36
            and a[1] <= target[3] + span*.36 and a[3] >= target[1] - span*.36]
    bounds = [min(a[0] for a in near), min(a[1] for a in near),
              max(a[2] for a in near), max(a[3] for a in near)]
    return dict(x=x, y=y, bounds=bounds, path="".join(paths))


def build():
    states, countries, sources = [], [], []
    for f in read("50m_admin_1_states_provinces", sources):
        p = f["properties"]
        if p["adm0_a3"] != "USA":
            continue
        key = p["postal"]
        geo = geometry(f, (p["longitude"], p["latitude"]), alaska=key == "AK")
        states.append(dict(code=key, id="US-"+key, parent="USA", name=p["name"],
                           local=p.get("name_ru") or "", **geo))
    for f in read("110m_admin_0_countries", sources):
        p = f["properties"]
        key = p["ADM0_A3"]
        geo = geometry(f, (p["LABEL_X"], p["LABEL_Y"]))
        name = "United States" if key == "USA" else p["ADMIN"]
        countries.append(dict(name=name, code=key, id=key, local=p.get("NAME_RU") or "",
                              short=p["ISO_A2"], **geo))
    assert len(states) == 51 and len({s["id"] for s in states + countries}) == len(states+countries)
    data = dict(states=states, world=countries, sources=sources,
                views={"world": [*project(-180, 84), *project(180, -58)],
                       "USA": [*project(-125, 49.5), *project(-66.5, 24.3)]})
    target = ROOT / "web" / "map.json"
    target.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"{len(countries)} countries and territories, {len(states)} US regions, {target.stat().st_size} bytes")


if __name__ == "__main__":
    build()

