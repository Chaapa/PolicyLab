"""Paired trials of bank restarts, childcare supply and hours of training."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import numpy as np

from policylab.society.law import compile_law
from policylab.society.series import validate
from policylab.society.service import DEFAULTS, SAVED, calculate
from policylab.society.settings import Conditions, model_id
from policylab.state.library import digest, write_json
from tools.society_families import opening
from tools.society_life import BILL, SIZE, SEEDS, YEARS, CASES as LIFE, plans as previous_plans

BASE = LIFE["care"]
RESTART = dict(BASE,reopenYears=1)
NURSERY = dict(RESTART,nurseryHours=750)
BOTH = dict(NURSERY,nannyHours=300)
SHORT = dict(BOTH,studyHours=20)
CASES = dict(base=BASE,restart=RESTART,nursery=NURSERY,both=BOTH,short=SHORT,
             scaled=dict(SHORT,courseScale=1))
PAIRS = dict(restart=("base","restart"),nursery=("restart","nursery"),nanny=("nursery","both"),
             hours=("both","short"),scale=("short","scaled"))
STOCKS = ("banksClosed","returnBase","returnEver","returnSavers","returnPresent","safetyLeft",
          "stressed","negative","endWealth","tracked","depositors")
FLOWS = ("banksReopened","reopenDenied","spentCents","newDeposits","uninsuredLoss","depositYield",
         "careBuyers","careWaiting","nurseryUsed","nannyUsed","nurseryPaid","nannyPaid",
         "careUsed","timeShort","workHours","workStudents","trainees","skillGain","skilled",
         "panelWages","panelCare","panelHours","panelSkill")
CHECK = ("safetyOpening","returnYear","bankFailures","careReceipts","careNeeded",
         "timeBudget","siteHours","awayHours","studyUsed","freeHours","wealthError","sectorError")


def plans():
    example = previous_plans()["care"]
    result = {}
    for key,pair in PAIRS.items():
        spec = deepcopy(example)
        for plan,name in zip(spec["plans"],pair,strict=True):
            plan["conditions"] = CASES[name]
        result[key] = validate(spec)
    return result


def sample(seed):
    run = opening(SIZE,seed)
    proposal = compile_law(BILL,run.layout)
    results,people = {},{}
    # Fixed 2026 residents aged 18–64 in households with children. Parents are
    # not inferred from co-residence. Retain the same IDs in all cases and years.
    reference = None
    def capture(path,f,r):
        nonlocal reference
        if path!="law":
            return
        p,t = f.p,f.calendar
        if r["year"]==2026:
            idx = np.flatnonzero(p.alive & (p.age>=18)&(p.age<65)&(f.h.kids[p.home]>0))
            if reference is None:
                reference = idx,p.id[idx].copy()
            if not np.array_equal(idx,reference[0]):
                raise ValueError("Unmatched adults in initial population")
            return
        idx,ids = reference
        if not np.array_equal(p.id[idx],ids):
            raise ValueError("Resident changed identity")
        people[name,r["year"]] = (p.alive[idx],p.wage[idx],12*t.care[idx],
                                  t.worked[:,idx].sum(axis=0)+12*t.site[idx],t.gain[idx])

    for name,cfg in CASES.items():
        out = calculate(run,proposal,years=len(YEARS),follow=1,branch=0,channels=DEFAULTS["channels"],
                        details=False,conditions=Conditions(**cfg),observe=capture)
        for r in out["paths"]["law"]["rows"][1:]:
            results[name,r["year"]] = dict(seed=seed,case=name,year=r["year"],
                spentCents=round(r["reopenSpent"]*100),
                **{k:r[k] for k in (*STOCKS,*FLOWS,*CHECK) if k in r})
    common = np.logical_and.reduce([item[0] for item in people.values()])
    for key,row in results.items():
        row["tracked"] = int(common.sum())
        for field,v in zip(("panelWages","panelCare","panelHours","panelSkill"),people[key][1:],strict=True):
            row[field] = int(v[common].sum())
    print("Seed",seed,"matched",int(common.sum()),"adults",flush=True)
    return list(results.values())


def summarize(rows):
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=list(product(SEEDS,CASES,YEARS)):
        raise ValueError("Incomplete recovery trials")
    panel = {}
    for r in rows:
        seed,case,year = r["seed"],r["case"],r["year"]
        cfg = Conditions(**CASES[case])
        if year==YEARS.start:
            fund = SIZE*cfg.safetyFund*100 if cfg.reopenYears else 0
            closed = ever = shutdown = clients = 0
        if (r["sectorError"] or r["wealthError"] or r["safetyOpening"]!=fund
                or r["spentCents"]!=fund-r["safetyLeft"] or not 0<=r["safetyLeft"]<=fund
                or not 0<=r["banksClosed"]==closed+r["bankFailures"]-r["banksReopened"]<=3
                or not ever<=r["returnEver"]<=r["returnBase"] or r["returnEver"]>ever+r["returnSavers"]
                or not 0<=r["returnSavers"]<=r["returnPresent"]<=r["returnBase"]
                or not 0<=r["returnSavers"]<=min(r["returnEver"],r["depositors"])
                or (shutdown and (r["returnBase"]!=clients or r["returnYear"]!=shutdown))
                or (not shutdown and r["returnYear"]!=(year if r["banksClosed"]==3 else 0))
                or (not r["returnYear"] and r["returnBase"])
                or r["nurseryUsed"]*cfg.nurseryRate!=r["nurseryPaid"]
                or r["nannyUsed"]*cfg.nannyRate!=r["nannyPaid"]
                or r["careReceipts"]!=r["nurseryPaid"]+r["nannyPaid"]
                or not 0<=r["nurseryUsed"]<=12*SIZE*cfg.nurseryHours//100
                or not 0<=r["nannyUsed"]<=12*SIZE*cfg.nannyHours//100
                or r["careNeeded"]!=r["timeShort"]+r["careUsed"]+r["nurseryUsed"]+r["nannyUsed"]
                or r["timeBudget"]!=sum(r[k] for k in ("studyUsed","workHours","careUsed","awayHours","siteHours","freeHours"))
                or r["studyUsed"]!=12*cfg.studyHours*r["trainees"]
                or not 0<=r["skilled"]<=r["trainees"] or not r["skilled"]<=r["skillGain"]<=r["skilled"]*(3 if cfg.courseScale else 6)
                or not 0<r["tracked"]==panel.setdefault(seed,r["tracked"])
                or not 0<=r["panelSkill"]<=r["skillGain"] or not 0<=r["panelCare"]<=r["careUsed"]
                or not 0<=r["panelHours"]<=r["workHours"]+r["siteHours"]):
            raise ValueError(f"Inconsistent annual records in {seed} {case} {year}")
        fund,closed,ever = r["safetyLeft"],r["banksClosed"],r["returnEver"]
        shutdown,clients = r["returnYear"],r["returnBase"]
    summary = {}
    for case in CASES:
        group = [r for r in rows if r["case"]==case]
        a = {k:sum(r[k] for r in group if k in FLOWS or r["year"]==YEARS.stop-1)/len(SEEDS)
             for k in (*STOCKS,*FLOWS)}
        a["returnedPct"] = 100*a["returnEver"]/a["returnBase"] if a["returnBase"] else None
        a["pointsPerCourse"] = a["skillGain"]/a["trainees"] if a["trainees"] else None
        summary[case] = a
    return dict(model=model_id(),generator=digest(Path(__file__)),law=BILL,design=CASES,seeds=list(SEEDS),
                years=list(YEARS),size=SIZE,branch="law",summary=summary,panel=sum(panel.values()),pairs=plans())


def verify(folder=SAVED):
    with (folder/"recovery.csv").open(encoding="utf-8") as file:
        rows = [{k:(v if k=="case" else int(v)) for k,v in row.items()} for row in csv.DictReader(file)]
    result = summarize(rows)
    if result!=json.loads((folder/"recovery.json").read_text(encoding="utf-8")):
        raise ValueError("Regenerate recovery trials")
    return result


def build(jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for batch in pool.map(sample,SEEDS) for r in batch]
    result = summarize(rows)
    if signature!=result["model"]:
        raise RuntimeError("The simulation changed")
    SAVED.mkdir(parents=True,exist_ok=True)
    with (SAVED/"recovery.csv").open("w",encoding="utf-8",newline="") as output:
        writer = csv.DictWriter(output,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(SAVED/"recovery.json",result)
    verify()
    print(len(rows),"matched annual records")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    verify() if args.verify else build(args.jobs)
