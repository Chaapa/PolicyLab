"""Matched trials of local childcare staffing, expansion and fee support."""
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
from policylab.society.politics import Politics
from policylab.society.property import SELF, FREE
from policylab.society.series import validate
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import FOUNDATION, model_id
from policylab.state.library import ROOT, digest, write_json
from tools.society_contracts import plans as income_plans
from tools.society_families import opening

SIZE = 10000
YEARS = range(2027,2030)
GROUPS = {"replay":range(242,262),"fresh":range(342,362)}
CASES = {name:replace(FOUNDATION,incomeLink=100,careMode=i) for i,name in
         enumerate(("fixed","staff","places","half","gap"))}
PAIRS = dict(staff=("fixed","staff"),places=("staff","places"),half=("staff","half"),
             gap=("staff","gap"),priority=("places","gap"),targeting=("half","gap"))
ARCHIVE = ROOT/"docs/review-0.31.1/care-access.csv"
KEYS = ("homes","employees","stressed","payroll","workHours","careNeeded","careUsed","timeShort",
        "nurseryUsed","nannyUsed","nurseryPaid","nannyPaid","careReceipts","careBuyers","careWaiting",
        "careShortHomes","careNoRequest","careStaff","careStaffHours","carePayroll","careInputs",
        "careSurplus","careBudget","careAuthorized","carePublic","careUnused","careDiscount",
        "careExpansion","careAdded","careHelped","aidDenied","publicDebt","sectorError","budgetError","wealthError")


def plans():
    result = {}
    seeds = GROUPS["fresh"]
    for name,pair in PAIRS.items():
        spec = income_plans()["combined"]
        spec["config"].update(seed=seeds.start,households=SIZE)
        spec.update(years=len(YEARS),count=len(seeds))
        for plan,case in zip(spec["plans"],pair,strict=True):
            plan["conditions"] = asdict(CASES[case])
        result[name] = validate(spec)
    return result


def observe(run,seed,name):
    family = Families(run,conditions=CASES[name])
    p,h,b = family.p,family.h,family.units
    # Compare the same 2026 adults who lived with children, independent of provider use.
    idx = np.flatnonzero(p.alive & (p.age>=18) & (p.age<65) & (h.kids[p.home]>0))
    opening = p.id[idx].copy()
    assembly = Politics()
    data = {}
    for year in (2026,*YEARS):
        if year!=2026:
            family.year(year,assembly.laws(year))
        r = family.history[-1]
        r["active"] = False
        vote = assembly.session(family,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        vote.update(vote=False,execution=[])
        r["politics"] = vote
        if year==2026:
            continue
        tenant = h.live & ~np.isin(b.title(h),[SELF,FREE])
        single = tenant & (h.adults==1) & (h.kids>0) & (h.gross>0)
        high = 120*b.rent[h.unit]>=3*h.gross
        t = family.calendar
        record = dict(seed=seed,case=name,year=year,**{k:int(r.get(k,0)) for k in KEYS},
                      singleTenants=int(single.sum()),highRent=int((single & high).sum()),
                      shortSingle=int(((h.adults==1)&(t.short>0)).sum()),
                      singleUnmet=int(t.short[h.adults==1].sum())*12)
        hours = t.worked[:,idx].sum(axis=0)+12*(t.site[idx]+getattr(t,"shift",np.zeros_like(p.id))[idx])
        data[year] = (record,p.alive[idx].copy(),hours,p.wage[idx].copy(),p.work[idx].copy())
    review(family.history,run.layout)
    return opening,data


def sample(seed):
    run = opening(SIZE,seed)
    data = {name:observe(run,seed,name) for name in CASES}
    if not all(np.array_equal(ids,data["fixed"][0]) for ids,_ in data.values()):
        raise ValueError("Different opening residents")
    same = np.logical_and.reduce([d[y][1] for _,d in data.values() for y in YEARS])
    rows = []
    for _,d in data.values():
        for year in YEARS:
            row,_,hours,pay,jobs = d[year]
            rows.append(dict(**row,tracked=int(same.sum()),trackedHours=int(hours[same].sum()),
                             trackedPay=int(pay[same].sum()),trackedJobs=int(jobs[same].sum())))
    return rows

def summary(rows):
    expected = [(s,k,y) for group in GROUPS.values() for s in group for k in CASES for y in YEARS]
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=expected:
        raise ValueError("Incomplete care comparison")
    with ARCHIVE.open(encoding="utf-8",newline="") as file:
        archive = {int(r["seed"]):r for r in csv.DictReader(file) if r["mode"]=="current"}
    panels = {}
    for r in rows:
        seed,case = r["seed"],r["case"]
        c = CASES[case]
        if (r["sectorError"] or r["wealthError"] or r["budgetError"]
                or not 0<=r["careNoRequest"]<=r["careShortHomes"]<=r["homes"]
                or not 0<=r["shortSingle"]<=r["careShortHomes"] or not 0<=r["singleUnmet"]<=r["timeShort"]
                or not 0<=r["highRent"]<=r["singleTenants"]<=r["homes"]
                or not 0<=r["trackedJobs"]<=r["tracked"]==panels.setdefault(seed,r["tracked"])
                or r["careNeeded"]!=r["careUsed"]+r["nurseryUsed"]+r["nannyUsed"]+r["timeShort"]
                or r["careReceipts"]!=r["nurseryPaid"]+r["nannyPaid"]+r["carePublic"]
                or not 0<=r["careUnused"]==r["careAuthorized"]-r["carePublic"]<=r["careAuthorized"]<=r["careBudget"]
                or r["careBudget"]!=(c.careBudget*SIZE if c.careMode>=2 else 0)
                or r["carePublic"]!=r["careDiscount"]+r["careExpansion"]
                or r["careExpansion"]!=r["careAdded"]*c.careOverhead):
            raise ValueError("Mismatched care, cohort or funding totals")
        if case!="fixed":
            if (r["careReceipts"]!=r["carePayroll"]+r["careInputs"]+r["careSurplus"]
                    or r["careStaffHours"]*5!=r["nurseryUsed"]+5*r["nannyUsed"]
                    or not 0<=r["careStaffHours"]<=r["workHours"] or r["careSurplus"]<0
                    or r["careInputs"]!=c.careOverhead*(r["nurseryUsed"]+r["nannyUsed"]+r["careAdded"])):
                raise ValueError("Inconsistent provider production")
        elif r["year"]==2027 and seed in GROUPS["replay"]:
            for key,prior in (("careShortHomes","shortHomes"),("careNoRequest","shortNoRequest"),
                              ("singleTenants","singlePositive"),("highRent","singleBurden"),
                              *((k,k) for k in ("employees","stressed","careReceipts","workHours",
                                  "nurseryUsed","nannyUsed","careWaiting","careBuyers","timeShort","payroll"))):
                if r[key]!=int(archive[seed][prior]):
                    raise ValueError(f"Failed to reproduce 0.31.1 for {key}")
    output = {}
    for group,seeds in GROUPS.items():
        for year in YEARS:
            sub = [r for r in rows if r["seed"] in seeds and r["year"]==year]
            control = [r for r in sub if r["case"]=="staff"]
            for name in CASES:
                batch = [r for r in sub if r["case"]==name]
                totals = {k:sum(r[k] for r in batch) for k in batch[0] if k not in ("case","year","seed")}
                output[f"{group}.{name}.{year}"] = dict(**totals,
                    singleRentPct=mean(100*r["highRent"]/r["singleTenants"] for r in batch),
                    fewerShortages=sum(r["timeShort"]<b["timeShort"] for r,b in zip(batch,control,strict=True)),
                    trackedMeanHours=totals["trackedHours"]/totals["tracked"],
                    trackedMeanPay=totals["trackedPay"]/totals["tracked"])
    return output


def report(folder):
    path = folder/"care.csv"
    with path.open(encoding="utf-8",newline="") as file:
        rows = [{k:v if k=="case" else int(v) for k,v in r.items()} for r in csv.DictReader(file)]
    return dict(model=model_id(),csv=digest(path),generator=digest(Path(__file__)),archive=digest(ARCHIVE),
                groups={k:list(v) for k,v in GROUPS.items()},size=SIZE,years=list(YEARS),
                conditions={k:asdict(c) for k,c in CASES.items()},results=summary(rows))


def verify(folder):
    result = report(folder)
    if result!=json.loads((folder/"care.json").read_text(encoding="utf-8")):
        raise ValueError("Rebuild the care study")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}.json").read_text(encoding="utf-8")):
            raise ValueError("Rebuild the care plans")
    return result


def build(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample,[s for group in GROUPS.values() for s in group]):
            print("Population",batch[0]["seed"],flush=True)
            rows.extend(batch)
    if model_id()!=signature:
        raise ValueError("Model changed during simulation")
    with (folder/"care.csv").open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"care.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"care")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,r["timeShort"],r["carePublic"],r["careStaff"],r["fewerShortages"])
