"""Paired 0.31.1 employment checks on fixed households, including zero-income tenants."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path
from statistics import mean

import numpy as np

from policylab.society.audit import review
from policylab.society.families import Families
from policylab.society.ownership import count
from policylab.society.politics import Politics
from policylab.society.property import FREE, SELF
from policylab.society.series import validate
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.library import ROOT, digest, write_json
from tools.income_continuity import SIZE, SEEDS, SCENARIOS, large_change
from tools.society_families import opening
from tools.society_transition import plans as income_plans
from tools.transition_panel import VALIDATION

FRESH = range(242,262)
SAMPLES = {"original":SEEDS,"replication":VALIDATION,"fresh":FRESH}
ALL = (*SEEDS,*VALIDATION,*FRESH)
ORIGINAL = ROOT/"docs/review-0.31/changes.json"
STEPS = range(4)


def trajectory(run,cfg):
    f = Families(run,conditions=cfg)
    start,assembly = f.opening_income,Politics()
    origin,n = start["home"],f.original
    length = len(origin)
    stable = np.ones(n,bool)
    gross = [start["gross"]]
    result = {}
    for year in (2026,2027,2028):
        if year!=2026:
            f.year(year,assembly.laws(year))
            p,h,b = f.p,f.h,f.units
            same = (p.alive[:length] & (p.home[:length]==origin)
                    & (p.work[:length]==start["working"]))
            stable &= ((count(origin[same],n)==start["people"]) & h.live[:n]
                       & ((h.adults+h.kids)[:n]==start["people"]))
            gross.append(h.gross[:n].copy())
            if year==2027:
                result["external"] = f.plants.external[:length]>0
                tenants = h.live & ~np.isin(b.title(h),[SELF,FREE])
                burden = 120*b.rent[h.unit]>=3*h.gross
                result.update(tenants=tenants[:n].copy(),burden=burden[:n].copy(),
                              total=int(tenants.sum()),zero=int((tenants & (h.gross==0)).sum()),
                              high=int((tenants & burden & (h.gross>0)).sum()))
            else:
                changed = result["external"] & (p.employer[:length]>=0)
                result["switch"] = count(origin[changed],n)>0
        row = f.history[-1]
        row["active"] = False
        vote = assembly.session(f,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        vote.update(vote=False,execution=[])
        row["politics"] = vote
    review(f.history,run.layout)
    first,second = f.history[1:]
    result.update(stable=stable,gross=gross,working=start["working"],home=origin,
                  error=max(abs(r["sectorError"]) for r in (first,second)),
                  workHours=first["workHours"],care=first["careUsed"],unmet=first["timeShort"],
                  stressed=first["stressed"],homes=first["homes"],jobs=first["employees"],
                  externalPay=first["outsidePay"],income=first["income"])
    return result


def compare(seed,case,panels):
    first = panels[0]
    for p in panels[1:]:
        if (not np.array_equal(first["gross"][0],p["gross"][0]) or
                not all(np.array_equal(first[k],p[k]) for k in ("working","home"))):
            raise ValueError("Different opening population")
    same = np.logical_and.reduce([p["stable"] for p in panels]) & (first["gross"][0]>0)
    comparable = same & np.logical_and.reduce([p["gross"][1]>0 for p in panels])
    tenants = np.logical_and.reduce([p["tenants"] & (p["gross"][1]>0) for p in panels])
    out = []
    for step,p in enumerate(panels):
        a,b,c = p["gross"]
        j1 = large_change(a,b) & same
        j2 = large_change(b,c) & comparable
        switch = p["switch"] & comparable
        shared = ("total","zero","high","error","workHours","care","unmet","stressed","homes",
                  "jobs","externalPay","income")
        out.append(dict(seed=seed,case=case,step=step,same=int(same.sum()),first=int(j1.sum()),
                        firstZero=int((same & (b==0)).sum()),comparable=int(comparable.sum()),
                        second=int(j2.sum()),secondZero=int((comparable & (c==0)).sum()),
                        switch=int(switch.sum()),switchJump=int((j2 & switch).sum()),
                        matched=int(tenants.sum()),matchedHigh=int((tenants & p["burden"]).sum()),
                        **{k:p[k] for k in shared}))
    return out


def sample(seed):
    run = opening(SIZE,seed)
    out = []
    for case,base in SCENARIOS.items():
        panels = []
        for step in STEPS:
            if step==3 and not base.timeHours:
                panels.append(panels[-1])
            else:
                panels.append(trajectory(run,replace(base,incomeLink=100,incomeCycle=step)))
        out.extend(compare(seed,case,panels))
    return out


def plans():
    result = income_plans()
    for case,spec in result.items():
        spec["config"].update(seed=FRESH.start)
        spec["count"] = len(FRESH)
        for step,plan in zip((0,3),spec["plans"],strict=True):
            plan["conditions"] = asdict(replace(SCENARIOS[case],incomeLink=100,incomeCycle=step))
        result[case] = validate(spec)
    return result


def summary(rows,previous):
    expected = [(s,c,k) for s in ALL for c in SCENARIOS for k in STEPS]
    if [(r["seed"],r["case"],r["step"]) for r in rows]!=expected:
        raise ValueError("Incomplete paired series")
    groups = {}
    for r in rows:
        key = r["seed"],r["case"]
        matched = r["same"],r["comparable"],r["matched"]
        if (groups.setdefault(key,matched)!=matched or r["error"]
                or not 0<=r["firstZero"]<=r["first"]<=r["same"]<=SIZE
                or not 0<=r["switchJump"]<=r["switch"]<=r["comparable"]<=r["same"]-r["firstZero"]
                or not 0<=r["secondZero"]<=r["second"]<=r["comparable"]
                or r["switchJump"]>r["second"] or not 0<=r["zero"]<r["total"]
                or not 0<=r["matchedHigh"]<=r["matched"]<=r["total"]-r["zero"]
                or not r["matchedHigh"]<=r["high"]<=r["total"]-r["zero"]
                or not 0<=r["externalPay"]<=r["income"]):
            raise ValueError("Mismatched cohorts or payments")
        if key in previous and r["step"]==0:
            rent = 100*(r["high"]/(r["total"]-r["zero"]))
            if abs(rent-previous[key])>1e-10:
                raise ValueError("0.31 rent burden failed to replay")
    result = {}
    for name,seeds in SAMPLES.items():
        for case in SCENARIOS:
            panel = [r for r in rows if r["seed"] in seeds and r["case"]==case]
            control = panel[::len(STEPS)]
            for step in STEPS:
                sub = panel[step::len(STEPS)]
                sums = {k:sum(r[k] for r in sub) for k in sub[0] if k not in ("seed","case","step")}
                def pct(k,base):
                    return 100*sums[k]/sums[base]
                def rent(r):
                    return 100*r["high"]/(r["total"]-r["zero"])
                result[f"{name}.{case}.{step}"] = dict(**sums,firstPct=pct("first","same"),
                    secondPct=pct("second","comparable"),sameTenantPct=pct("matchedHigh","matched"),
                    rentPct=mean(rent(r) for r in sub),
                    allTenantPct=mean(100*(r["high"]+r["zero"])/r["total"] for r in sub),
                    outsidePct=pct("externalPay","income"),stressPct=pct("stressed","homes"),
                    lowerSecond=sum(b["second"]<a["second"] for a,b in zip(control,sub,strict=True)),
                    lowerRent=sum(rent(b)<rent(a) for a,b in zip(control,sub,strict=True)))
    return result


def report(folder):
    with (folder/"contracts.csv").open(encoding="utf-8",newline="") as file:
        rows = [{k:v if k=="case" else int(v) for k,v in r.items()} for r in csv.DictReader(file)]
    archive = json.loads(ORIGINAL.read_text(encoding="utf-8"))
    previous = {(r["seed"],r["case"]):r["closing"]["rentBurden"]
                for r in archive["changes"] if r["weight"]==100}
    if set(previous)!={(s,c) for s in (*SEEDS,*VALIDATION) for c in SCENARIOS}:
        raise ValueError("Restore the published 0.31 comparison")
    return dict(model=model_id(),previous=archive["model"],archive=digest(ORIGINAL),
                generator=digest(Path(__file__)),csv=digest(folder/"contracts.csv"),
                samples={k:list(v) for k,v in SAMPLES.items()},size=SIZE,steps=list(STEPS),
                results=summary(rows,previous))


def verify(folder):
    data = report(folder)
    if data!=json.loads((folder/"contracts.json").read_text(encoding="utf-8")):
        raise ValueError("Stored contract comparison differs")
    for case,spec in plans().items():
        if spec!=json.loads((folder/f"contracts-{case}.json").read_text(encoding="utf-8")):
            raise ValueError("Rebuild paired contract plans")
    return data


def build(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample,ALL):
            print("Population",batch[0]["seed"],flush=True)
            rows.extend(batch)
    if model_id()!=signature:
        raise ValueError("Model changed during simulation")
    with (folder/"contracts.csv").open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"contracts.json",report(folder))
    for case,spec in plans().items():
        write_json(folder/f"contracts-{case}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"transition")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,round(r["firstPct"],3),round(r["secondPct"],3),round(r["rentPct"],3))
