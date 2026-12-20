"""Create small display geometry from Natural Earth public domain data."""
from pathlib import Path
import hashlib
import json
import math
import requests

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_"
sources = []


def read(name):
    file = ROOT/"runs"/(name+".geojson")
    url=BASE+file.name
    if not file.exists():
        r=requests.get(url,timeout=60)
        r.raise_for_status()
        file.parent.mkdir(exist_ok=True,parents=True)
        file.write_bytes(r.content)
    sources.append(dict(url=url,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    return json.loads(file.read_bytes())["features"]


def polygons(feature):
    geo=feature["geometry"]
    coords=geo["coordinates"]
    return coords if geo["type"]=="MultiPolygon" else [coords]


def project(lon,lat,code):
    if code=="AK":
        if lon>0:
            lon-=360
        return 121+(lon+151)*3.25,529-(lat-62)*5.7
    if code=="HI":
        return 250+(lon+157)*13,563-(lat-20)*13
    n=.602837
    radius=1040*math.sqrt(1.34918-2*n*math.sin(math.radians(lat)))/n
    t=n*math.radians(lon+96)
    return 514+1.12*radius*math.sin(t),radius*math.cos(t)-1026


def draw(feature,transform):
    paths=[]
    for polygon in polygons(feature):
        for ring in polygon:
            points=[]
            for x,y in ring:
                pt=tuple(round(v,1) for v in transform(x,y))
                if not points or math.dist(pt,points[-1])>.72:
                    points.append(pt)
            if len(points)>2:
                paths.append("M"+" ".join(f"{x:g},{y:g}" for x,y in points)+"Z")
    return "".join(paths)


def build():
    states=[]
    countries=[]
    for f in read("50m_admin_1_states_provinces"):
        p=f["properties"]
        if p["adm0_a3"]!="USA":
            continue
        key=p["postal"]
        x,y=project(p["longitude"],p["latitude"],key)
        states.append(dict(code=key,name=p["name"],x=round(x),y=round(y),
                           path=draw(f,lambda x,y:project(x,y,key))))
    for f in read("110m_admin_0_countries"):
        p=f["properties"]
        countries.append(dict(name=p["ADMIN"],code=p["ADM0_A3"],
                         path=draw(f,lambda x,y:((x+180)*2.7+14,280-y*2.7))))
    assert len(states)==51 and all(s["path"] for s in states)
    data=dict(states=states,world=countries,sources=sources)
    (ROOT/"web"/"map.json").write_text(json.dumps(data,separators=(",",":")),encoding="utf-8")
    print([(s["code"],s["x"],s["y"]) for s in states if s["code"] in ("FL","ME","CO","WA","HI","CA","TX","MA","ND","AK")])


if __name__=="__main__":
    build()
