"""Trace the first-year rent and care gaps before assuming more paid places are sufficient."""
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
from policylab.society.property import FREE, SELF
from policylab.society.series import validate
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import INITIAL, FOUNDATION, model_id
from policylab.state.library import digest, write_json
from tools.society_contracts import FRESH, SEEDS, SIZE, plans as contract_plans
from tools.society_families import opening

BASE = replace(INITIAL,incomeLink=100)
FULL = replace(FOUNDATION,incomeLink=100)
UNPAID = replace(FULL,nurseryHours=0,nannyHours=0)
NO_CARE = replace(UNPAID,careHours=0)
MODES = dict(reference=BASE,monthly=replace(BASE,hiringCycle=2),
             policies=replace(NO_CARE,timeHours=0,courseScale=0),calendar=NO_CARE,
             unpaid=UNPAID,current=FULL,capacity=replace(FULL,nurseryHours=30000,nannyHours=30000))
SAMPLES = {"original":SEEDS,"fresh":FRESH}


def observe(run,seed,name,cfg):
    f = Families(run,conditions=cfg)
    assembly = Politics()
    for year in (2026,2027):
        if year==2027:
            f.year(year,assembly.laws(year))
        row = f.history[-1]
        vote = assembly.session(f,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        vote.update(vote=False,execution=[])
        row.update(politics=vote,active=False)
    review(f.history,run.layout)
    h,b,t = f.h,f.units,f.calendar
    tenants = h.live & ~np.isin(b.title(h),[SELF,FREE])
    burden = (120*b.rent[h.unit]>=3*h.gross)
    record = dict(seed=seed,mode=name,sectorError=row["sectorError"],
                  **{k:row[k] for k in ("employees","homes","stressed","careReceipts","workHours",
                    "nurseryUsed","nannyUsed","nurseryPaid","nannyPaid","careBuyers","careWaiting",
                    "careUsed","timeShort","payroll","outsidePay")})
    record["need"] = int(12*t.need.sum()) if t else 0
    record["shortHomes"] = int((t.short>0).sum()) if t else 0
    # Separate households that submitted no requests from those in districts with spare hours.
    record["shortNoRequest"] = record["shortWithOfferLeft"] = 0
    if t and t.services:
        requested = sum(x[2] for x in t.services.values())
        record["shortNoRequest"] = int(((t.short>0)&(requested==0)).sum())
        book = t.providers["nanny"]
        spare = (np.array(book["capacity"])-np.array(book["used"]))[h.region]
        record["shortWithOfferLeft"] = int(((t.short>0)&(spare>0)).sum())
    for key,mask in (("all",tenants),("single",tenants & (h.kids>0) & (h.adults==1)),
                     ("multiple",tenants & (h.kids>0) & (h.adults>=2))):
        positive = mask & (h.gross>0)
        record[key+"Tenants"] = int(mask.sum())
        record[key+"Positive"] = int(positive.sum())
        record[key+"Burden"] = int((positive & burden).sum())
    return record


def sample(seed):
    run = opening(SIZE,seed)
    return [observe(run,seed,name,cfg) for name,cfg in MODES.items()]


def plan():
    spec = contract_plans()["combined"]
    spec.update(years=1)
    for proposal,mode in zip(spec["plans"],("current","capacity"),strict=True):
        proposal["conditions"] = asdict(MODES[mode])
    return validate(spec)


def report(folder):
    path = folder/"care-access.csv"
    with path.open(encoding="utf-8",newline="") as stream:
        rows = [{k:v if k=="mode" else int(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    if [(r["seed"],r["mode"]) for r in rows]!=[(s,m) for s in (*SEEDS,*FRESH) for m in MODES]:
        raise ValueError("Incomplete care comparison")
    with (folder/"contracts.csv").open(encoding="utf-8",newline="") as stream:
        checks = {(int(r["seed"]),r["case"]):r for r in csv.DictReader(stream) if r["step"]=="3"}
    for r in rows:
        cfg = MODES[r["mode"]]
        if (r["sectorError"] or r["need"]!=r["careUsed"]+r["nurseryUsed"]+r["nannyUsed"]+r["timeShort"]
                or r["nurseryPaid"]!=cfg.nurseryRate*r["nurseryUsed"]
                or r["nannyPaid"]!=cfg.nannyRate*r["nannyUsed"]
                or r["careReceipts"]!=r["nurseryPaid"]+r["nannyPaid"]
                or not 0<=r["shortNoRequest"]<=r["shortHomes"]<=r["homes"]
                or not 0<=r["shortWithOfferLeft"]<=r["shortHomes"]
                or any(not 0<=r[k+"Burden"]<=r[k+"Positive"]<=r[k+"Tenants"] for k in ("all","single","multiple"))):
            raise ValueError("Mismatched care or rent totals")
        if r["mode"] in ("current","reference"):
            c = checks[r["seed"],"combined" if r["mode"]=="current" else "reference"]
            if (r["allTenants"]!=int(c["total"]) or r["allBurden"]!=int(c["high"])
                    or r["allPositive"]!=int(c["total"])-int(c["zero"]) or r["timeShort"]!=int(c["unmet"])):
                raise ValueError("Household accounts do not match the paired comparison")
    results = {}
    for split,seeds in SAMPLES.items():
        for name in MODES:
            batch = [r for r in rows if r["mode"]==name and r["seed"] in seeds]
            sums = {k:sum(r[k] for r in batch) for k in batch[0] if k not in ("seed","mode")}
            for k in ("all","single","multiple"):
                sums[k+"Pct"] = mean(100*r[k+"Burden"]/r[k+"Positive"] for r in batch)
            results[f"{split}.{name}"] = sums
    return dict(model=model_id(),csv=digest(path),generator=digest(Path(__file__)),size=SIZE,
                samples={k:list(v) for k,v in SAMPLES.items()},
                settings={k:asdict(v) for k,v in MODES.items()},results=results)


def verify(folder):
    result = report(folder)
    if (result!=json.loads((folder/"care-access.json").read_text(encoding="utf-8"))
            or plan()!=json.loads((folder/"care-plan.json").read_text(encoding="utf-8"))):
        raise ValueError("Rebuild care comparison")
    return result


def measure(folder,jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample,(*SEEDS,*FRESH)):
            print("Population",batch[0]["seed"],flush=True)
            rows.extend(batch)
    if model_id()!=signature:
        raise ValueError("Model changed during simulation")
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/"care-access.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(folder,jobs):
    measure(folder,jobs)
    write_json(folder/"care-access.json",report(folder))
    write_json(folder/"care-plan.json",plan())


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"transition")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,round(r["allPct"],2),r["shortHomes"])
