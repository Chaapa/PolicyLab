"""Paired experiments with deposit duration, study time and childcare."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
import json
from pathlib import Path

from policylab.society.law import compile_law
from policylab.society.series import validate
from policylab.society.service import DEFAULTS, SAVED, calculate
from policylab.society.settings import Conditions, model_id
from policylab.state.library import digest, write_json
from tools.society_families import opening
from tools.society_wallets import BILL, SIZE, SEEDS, YEARS, CASES as SAVINGS, comparisons as prior_plans

TERM = dict(SAVINGS["goals"],depositYears=3)
JOINT = dict(TERM,timeHours=180,studyHours=40,careHours=30)
CASES = dict(annual=SAVINGS["goals"],term=TERM,joint=JOINT,
             short=dict(JOINT,studyHours=20),care=dict(JOINT,careHours=60))
PAIRS = dict(term=("annual","term"),time=("term","joint"),
             course=("joint","short"),care=("joint","care"))
STOCKS = ("locked","endWealth","owners","negative","stressed","employees","banksClosed")
FLOWS = ("releasedEarly","newDeposits","retainedSavers","rushQueued","depositYield","uninsuredLoss",
         "trainees","workStudents","timeRefused","careUsed","timeShort","studyUsed","workHours",
         "freeHours","timeBudget","income","newNegative","wealthChange")
CHECK = ("depositOpening","placed","rushPaid","matured","depositLoss","coverPaid","startWealth",
         "wealthError","sectorError","siteHours","awayHours","careNeeded","matchedHomes",
         "gained","fell","unchanged","payroll","pensions")


def plans():
    template = prior_plans()["goals"]
    out = {}
    for key,pair in PAIRS.items():
        spec = deepcopy(template)
        for plan,name in zip(spec["plans"],pair,strict=True):
            plan["conditions"] = CASES[name]
        out[key] = validate(spec)
    return out


def sample(seed):
    run = opening(SIZE,seed)
    proposal = compile_law(BILL,run.layout)
    rows = []
    for case,options in CASES.items():
        out = calculate(run,proposal,years=len(YEARS),follow=1,branch=0,channels=DEFAULTS["channels"],
                        details=False,conditions=Conditions(**options))
        for r in out["paths"]["law"]["rows"][1:]:
            rows.append(dict(seed=seed,case=case,year=r["year"],
                             **{k:r.get(k,0) for k in (*STOCKS,*FLOWS,*CHECK)}))
    return rows


def summarize(rows):
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=list(product(SEEDS,CASES,YEARS)):
        raise ValueError("Incomplete life study")
    for r in rows:
        case,year = r["case"],r["year"]
        cfg = Conditions(**CASES[case])
        if year==YEARS.start:
            opening_balance,opening_wealth = 0,r["startWealth"]
        if (r["sectorError"] or r["wealthError"] or r["depositOpening"]!=opening_balance
                or r["startWealth"]!=opening_wealth or r["startWealth"]+r["wealthChange"]!=r["endWealth"]
                or r["placed"]!=r["depositOpening"]-r["releasedEarly"]+r["newDeposits"]
                or r["placed"]!=r["rushPaid"]+r["matured"]+r["locked"]+r["depositLoss"]
                or r["depositLoss"]!=r["uninsuredLoss"]+r["coverPaid"]
                or r["timeBudget"]!=sum(r[k] for k in ("studyUsed","workHours","careUsed","awayHours","siteHours","freeHours"))
                or r["studyUsed"]!=(12*cfg.studyHours*r["trainees"] if cfg.timeHours else 0)
                or r["careNeeded"]!=r["careUsed"]+r["timeShort"]
                or r["workStudents"]>r["trainees"] or r["income"]!=r["payroll"]+r["pensions"]
                or r["matchedHomes"]!=r["gained"]+r["fell"]+r["unchanged"]
                or (case=="annual" and r["locked"])):
            raise ValueError(f"Inconsistent accounts in {year} ({case})")
        opening_balance,opening_wealth = r["locked"],r["endWealth"]
    summary = {}
    for case in CASES:
        group = [r for r in rows if r["case"]==case]
        summary[case] = {k:sum(r[k] for r in group if k in FLOWS or r["year"]==YEARS.stop-1)/len(SEEDS)
                         for k in (*STOCKS,*FLOWS)}
        summary[case]["heldFirst"] = sum(r["locked"] for r in group if r["year"]==YEARS.start)/len(SEEDS)
    return dict(model=model_id(),generator=digest(Path(__file__)),law=BILL,design=CASES,seeds=list(SEEDS),
                years=list(YEARS),size=SIZE,branch="law",summary=summary,pairs=plans())


def verify(folder=SAVED):
    with (folder/"life.csv").open(encoding="utf-8") as file:
        rows = [{k:(v if k=="case" else int(v)) for k,v in row.items()} for row in csv.DictReader(file)]
    result = summarize(rows)
    if result!=json.loads((folder/"life.json").read_text(encoding="utf-8")):
        raise ValueError("Regenerate life study")
    return result


def build(jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for block in pool.map(sample,SEEDS) for r in block]
    result = summarize(rows)
    if signature!=result["model"]:
        raise RuntimeError("The simulation changed")
    SAVED.mkdir(parents=True,exist_ok=True)
    with (SAVED/"life.csv").open("w",encoding="utf-8",newline="") as output:
        writer = csv.DictWriter(output,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(SAVED/"life.json",result)
    verify()
    print(len(rows),"matched annual records")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    verify() if args.verify else build(args.jobs)
