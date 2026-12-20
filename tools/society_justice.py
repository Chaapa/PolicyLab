"""Audit judicial finality, appeals and collections under one enforcement budget."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path

from policylab.society.audit import docket_balances, review
from policylab.society.court import FIELDS as COURT
from policylab.society.families import Families
from policylab.society.politics import Politics
from policylab.society.series import validate
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.library import ROOT, digest, write_json
from tools import society_outlook as outlook
from tools.society_contracts import plans as income_plans
from tools.society_families import opening

SIZE = outlook.SIZE
YEARS = range(2027,2033)
GROUPS = {"replay":outlook.GROUPS["fresh"],"fresh":range(542,562)}
BASE = outlook.CASES["joint"]
APPEAL = replace(BASE,courtMode=2)
CASES = dict(immediate=BASE,trial=replace(BASE,courtMode=1),appeal=APPEAL,
             share=replace(APPEAL,courtShare=75),all=replace(APPEAL,appealRate=100),
             identity=replace(APPEAL,wrongSuspect=0))
PAIRS = dict(trials=("immediate","trial"),appeals=("trial","appeal"),capacity=("appeal","share"),
             universal=("appeal","all"),identity=("appeal","identity"))
ARCHIVE = ROOT/"docs/review-0.33/outlook.csv"
CHECK = ("payroll","employees","workHours","timeShort","carePublic","trainees","careUsed","careWaiting","skillGain")
STOCKS = ("pendingCases","trialPending","appealPending")
CLOSED = ("expiredCases","unavailableCases","trialExpired","trialUnavailable","appealExpired","appealUnavailable")
FIELDS = (*CHECK,"courtMode","crimes","casesReported","investigated","lateInvestigated","convicted",
          "lateConvicted","auditCost","auditAvailable","pendingCases","oldestCase","expiredCases","unavailableCases",
          "restored","publicRestored","fines","lateRestored","latePublicRestored","lateFines","newBans",
          "removed","lateRemoved","publicLoss","justiceNet","budgetError","wealthError","sectorError","crimeError",*COURT)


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


def trace(run,seed,name):
    f = Families(run,conditions=CASES[name])
    council = Politics()
    rows = []
    for year in (2026,*YEARS):
        if year!=2026:
            f.year(year,council.laws(year))
        r = f.history[-1]
        r["active"] = False
        vote = council.session(f,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        vote.update(vote=False,execution=[])
        r["politics"] = vote
        if year==2026:
            continue
        rows.append(dict(seed=seed,case=name,year=year,**{k:int(r.get(k,0) or 0) for k in FIELDS}))
    review(f.history,run.layout)
    return rows


def sample(seed):
    run = opening(SIZE,seed)
    return [row for name in CASES for row in trace(run,seed,name)]


def summary(rows):
    expected = [(s,c,y) for seeds in GROUPS.values() for s in seeds for c in CASES for y in YEARS]
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=expected:
        raise ValueError("Incomplete justice panel")
    with ARCHIVE.open(encoding="utf-8",newline="") as stream:
        old = {(int(r["seed"]),int(r["year"])):r for r in csv.DictReader(stream) if r["case"]=="joint"}
    index = {(r["seed"],r["case"],r["year"]):r for r in rows}
    for r in rows:
        s,c,y = r["seed"],r["case"],r["year"]
        cfg = CASES[c]
        prior = index.get((s,c,y-1),{})
        if (r["courtMode"]!=cfg.courtMode or r["auditAvailable"]<r["auditCost"]
                or not docket_balances(prior,dict(r,oldestCase=r["oldestCase"] or None,courtCases=[]))
                or any(r[k] for k in ("budgetError","wealthError","sectorError","crimeError"))
                or (cfg.courtMode and r["courtLimit"]!=r["auditAvailable"]*cfg.courtShare//100)
                or (not cfg.courtMode and any(r[k] for k in COURT))
                or (c=="identity" and any(r[k] for k in ("mistakenFiled","wrongFirst","wrongFinal")))
                or (c=="all" and r["appealFiled"]!=r["trialHeard"])):
            raise ValueError(f"Unbalanced judicial year {s} {c} {y}")
        if c=="immediate" and s in GROUPS["replay"] and y in outlook.YEARS:
            if any(r[k]!=int(old[s,y][k]) for k in CHECK):
                raise ValueError("Control no longer matches the 0.33 joint experiment")
        if y==YEARS.start:
            if any(r[k]!=index[s,"immediate",y][k] for k in ("crimes","casesReported","investigated","auditAvailable")):
                raise ValueError("First investigations must match before a hearing can occur")
        if y==YEARS.start+1 and c in ("trial","all"):
            if any(r[k]!=index[s,"appeal",y][k] for k in ("trialHeard","firstConvicted","wrongFirst","firstErrors")):
                raise ValueError("First judgments differ before review")
    result = {}
    for group,seeds in GROUPS.items():
        for name,cfg in CASES.items():
            batch = [index[s,name,y] for s in seeds for y in YEARS]
            # Count flows over the whole interval and stocks only at the cutoff.
            totals = {k:sum(r[k] for r in batch if k not in STOCKS or r["year"]==YEARS.stop-1)
                      for k in FIELDS if k not in ("courtMode","oldestCase")}
            total = totals["finalCases"] if cfg.courtMode else totals["investigated"]+totals["lateInvestigated"]
            if totals["casesReported"]!=total+sum(totals[k] for k in CLOSED+STOCKS):
                raise ValueError("A reported case was lost or counted twice")
            result[f"{group}.{name}"] = totals
    return result


def report(folder):
    path = folder/"justice.csv"
    with path.open(encoding="utf-8",newline="") as stream:
        rows = [{k:v if k=="case" else int(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    return dict(model=model_id(),csv=digest(path),generator=digest(Path(__file__)),archive=digest(ARCHIVE),
                groups={k:list(v) for k,v in GROUPS.items()},size=SIZE,years=list(YEARS),
                conditions={k:asdict(c) for k,c in CASES.items()},results=summary(rows))


def verify(folder):
    data = report(folder)
    if data!=json.loads((folder/"justice.json").read_text(encoding="utf-8")):
        raise ValueError("Justice report differs from the published tables")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}.json").read_text(encoding="utf-8")):
            raise ValueError("Rebuild the justice plans")
    return data


def build(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample,[s for seeds in GROUPS.values() for s in seeds]):
            print("Population",batch[0]["seed"],flush=True)
            rows.extend(batch)
    if signature!=model_id():
        raise ValueError("Model changed during simulation")
    with (folder/"justice.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"justice.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"justice")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,r["finalCases"],r["appealHeard"],r["corrected"],r["introduced"],r["uncollected"])
