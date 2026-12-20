"""Matched ten-year scenarios for a temporary shock, rollover and reserve planning."""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from itertools import product
from pathlib import Path

from policylab.society.law import compile_law
from policylab.society.service import DEFAULTS, SAVED, calculate
from policylab.society.settings import Conditions, model_id
from policylab.society.series import validate
from policylab.state.agents import Experiment
from policylab.state.policy import BASE
from policylab.state.production import MONETARY
from policylab.state.regions import ACTIVE
from policylab.state.library import digest, write_json
from tools.society_families import opening

NORMAL = dict(hiringCycle=2,funding=1,resolution=1)
SLUMP = dict(NORMAL,shockDepth=65,shockYear=2030,shockYears=2)
FREEZE = dict(SLUMP,rollover=10)
CASES = {"control":NORMAL,"slump":SLUMP,"freeze":FREEZE,
         "rescue":dict(FREEZE,resolution=2,safetyFund=100),"plans":dict(FREEZE,planning=1)}
BILL = dict(version=1,clauses=[dict(key="dividend",value=500)])
SEEDS = range(42,47)
YEARS = range(2027,2037)
SIZE = 3000
KEYS = ("shock","rolloverRate","noteOpening","publicDraw","publicRepaid","publicDebt","stateDefault",
        "localWriteoff","externalWriteoff","aid","aidDenied","bankFailures","banksClosed","recapitalized",
        "safetyOpening","safetyLeft","stressed","employees","joblessMonths","plantClosures","income",
        "plans","plansDue","plansMet","plansMissed","planChoices","planExtra","investment","sectorError")
STOCKS = {"publicDebt","banksClosed","stressed","employees","plans","plansMet","investment","safetyLeft"}


def sample(seed):
    run = opening(SIZE,seed)
    proposal = compile_law(BILL,run.layout)
    rows = []
    for case,options in CASES.items():
        out = calculate(run,proposal,years=len(YEARS),follow=1,branch=0,channels=DEFAULTS["channels"],
                        details=False,conditions=Conditions(**options))
        for r in out["paths"]["law"]["rows"][1:]:
            rows.append(dict(seed=seed,case=case,year=r["year"],**{k:r[k] for k in KEYS},
                             aidCents=sum(b["injection"] for b in r["lenders"]),
                             creditCents=sum(b["advances"] for b in r["lenders"])))
    return rows


def comparisons():
    """Import directly into the series editor. The first variant is always the freeze."""
    baseline = Experiment(SIZE,SEEDS.start,start=1,**MONETARY)
    return {case:validate(dict(version=1,model=model_id(),region=ACTIVE.code,config=asdict(baseline),
             branch=0,policy=asdict(BASE),program="",mode="assumptions",years=len(YEARS),count=len(SEEDS),
             follow=1,plans=[dict(draft=dict(law=BILL),conditions=CASES[k]) for k in ("freeze",case)]))
            for case in ("rescue","plans")}


def summarize(rows):
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=list(product(SEEDS,CASES,YEARS)):
        raise ValueError("Incomplete crisis study")
    control = {}
    for r in rows:
        year,case = r["year"],r["case"]
        options = CASES[case]
        shock = 2030<=year<=2031
        backstop = SIZE*10000 if case=="rescue" else 0
        if year==YEARS.start:
            remaining = backstop
            closed = 0
        if (r["sectorError"] or r["shock"]!=(options.get("shockDepth",0) if shock else 0)
                or r["rolloverRate"]!=(options.get("rollover",100) if shock else 100)
                or (r["rolloverRate"]==100 and r["stateDefault"])
                or r["stateDefault"]!=r["localWriteoff"]+r["externalWriteoff"]
                or not 0<=r["stateDefault"]<=r["noteOpening"]
                or r["publicDebt"]!=r["noteOpening"]+r["publicDraw"]-r["publicRepaid"]-r["stateDefault"]
                or r["safetyOpening"]!=remaining or not 0<=r["safetyLeft"]==remaining-r["aidCents"]
                or r["banksClosed"]!=closed+r["bankFailures"]-r["recapitalized"]
                or not 0<=r["banksClosed"]<=3 or not 0<=r["recapitalized"]<=r["bankFailures"]
                or (case!="plans" and (r["plans"] or r["planExtra"] or r["planChoices"]))
                or not 0<=r["plansMissed"]<=r["plansDue"]<=r["plans"]
                or not 0<=r["plansMet"]<=r["plans"]-r["plansMissed"]):
            raise ValueError(f"Inconsistent crisis accounts in {year} ({case})")
        closed,remaining = r["banksClosed"],r["safetyLeft"]
        if year<2030 and case!="plans":
            before = {k:v for k,v in r.items() if k not in ("case","safetyOpening","safetyLeft")}
            if control.setdefault((r["seed"],year),before)!=before:
                raise ValueError("Outcomes diverged before the shock")
    summary = {}
    for case in CASES:
        group = [r for r in rows if r["case"]==case]
        metrics = {k:sum(r[k] for r in group if k not in STOCKS or r["year"]==YEARS.stop-1)/len(SEEDS)
                   for k in (*KEYS,"creditCents","aidCents")
                   if k not in ("shock","rolloverRate","noteOpening","safetyOpening","sectorError")}
        metrics["defaults"] = sum(r["stateDefault"]>0 for r in group)/len(SEEDS)
        metrics["affected"] = len({r["seed"] for r in group if r["bankFailures"]})
        summary[case] = metrics
    return dict(model=model_id(),generator=digest(Path(__file__)),law=BILL,design=CASES,
                seeds=list(SEEDS),years=list(YEARS),size=SIZE,branch="law",summary=summary,pairs=comparisons())


def verify(folder=SAVED):
    with (folder/"crisis.csv").open(encoding="utf-8") as file:
        rows = [{k:(v if k=="case" else int(v)) for k,v in row.items()} for row in csv.DictReader(file)]
    report = summarize(rows)
    if report!=json.loads((folder/"crisis.json").read_text(encoding="utf-8")):
        raise ValueError("Regenerate crisis study")
    return report


def build(jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for block in pool.map(sample,SEEDS) for r in block]
    report = summarize(rows)
    if signature!=report["model"]:
        raise RuntimeError("The simulation changed")
    SAVED.mkdir(parents=True,exist_ok=True)
    with (SAVED/"crisis.csv").open("w",encoding="utf-8",newline="") as output:
        writer = csv.DictWriter(output,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(SAVED/"crisis.json",report)
    verify()
    print(len(rows),"matched crisis years")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if args.verify:
        verify()
    else:
        build(args.jobs)
