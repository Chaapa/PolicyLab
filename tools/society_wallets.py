"""Personal deposits and competing household goals on a matched population."""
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

from tools.society_crisis import BILL, SIZE, SEEDS, YEARS

BASELINE = dict(hiringCycle=2,funding=1,shockDepth=65,shockYear=2030,shockYears=2,rollover=66,
                resolution=1,planning=1)
CALM = dict(BASELINE,accountLimit=2000,panic=0,insuredLimit=0,insurancePool=60)
RUSH = dict(CALM,panic=100)
COVER = dict(RUSH,insuredLimit=500)
CASES = {"control":BASELINE,"calm":CALM,"run":RUSH,"insured":COVER,
         "goals":dict(COVER,planning=2),"rescue":dict(COVER,resolution=2,safetyFund=100)}
KEYS = ("depositors","placed","rushPeople","rushClaims","rushPaid","rushQueued","waiting",
        "matured","depositLoss","claimedCover","coverPaid","coverStart","coverLeft","uninsuredLoss",
        "saversHit","depositYield","stateDefault","banksClosed","bankFailures","recapitalized","stressed",
        "investment","employees","owners","trainees","lifeBudget","goalSpent","reserved","schoolSpent",
        "homeSpent","bufferSpent","goalShort","goalSwitches","sectorError")
END = {"banksClosed","stressed","investment","employees","owners","coverLeft","goalShort","depositors"}
PAIRS = {"panic":("calm","run"),"insurance":("run","insured"),"goals":("insured","goals"),
         "rescue":("insured","rescue")}


def sample(seed):
    run = opening(SIZE,seed)
    proposal = compile_law(BILL,run.layout)
    rows = []
    for case,options in CASES.items():
        out = calculate(run,proposal,years=len(YEARS),follow=1,branch=0,channels=DEFAULTS["channels"],
                        details=False,conditions=Conditions(**options))
        for r in out["paths"]["law"]["rows"][1:]:
            rows.append(dict(seed=seed,case=case,year=r["year"],**{k:r.get(k,0) for k in KEYS},
                             aidCents=sum(b["injection"] for b in r["lenders"]),
                             creditCents=sum(b["advances"] for b in r["lenders"])))
    return rows


def comparisons():
    baseline = Experiment(SIZE,SEEDS.start,start=1,**MONETARY)
    return {key:validate(dict(version=1,model=model_id(),region=ACTIVE.code,config=asdict(baseline),
             branch=0,policy=asdict(BASE),program="",mode="assumptions",years=len(YEARS),count=len(SEEDS),
             follow=1,plans=[dict(draft=dict(law=BILL),conditions=CASES[k]) for k in pair]))
            for key,pair in PAIRS.items()}


def summarize(rows):
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=list(product(SEEDS,CASES,YEARS)):
        raise ValueError("Incomplete wallet study")
    reference = {}
    for r in rows:
        case,year = r["case"],r["year"]
        if year==YEARS.start:
            remaining = SIZE*CASES[case].get("insurancePool",0)
        if (r["sectorError"] or min(v for k,v in r.items() if k!="case")<0
                or r["placed"]!=r["rushPaid"]+r["matured"]+r["depositLoss"]
                or r["rushPaid"]+r["rushQueued"]!=r["rushClaims"] or r["rushClaims"]>r["placed"]
                or not r["waiting"]<=r["rushPeople"]<=r["depositors"] or r["saversHit"]>r["depositors"]
                or r["depositLoss"]!=r["uninsuredLoss"]+r["coverPaid"]
                or not r["coverPaid"]<=r["claimedCover"]<=r["depositLoss"]
                or r["coverStart"]!=remaining or r["coverLeft"]!=remaining-r["coverPaid"]
                or r["coverPaid"]!=min(remaining,r["claimedCover"])
                or (case in ("control","calm") and r["rushClaims"])
                or (case in ("control","calm","run") and r["coverPaid"])
                or (case!="goals" and r["lifeBudget"])
                or not r["goalSpent"]<=r["reserved"]<=r["lifeBudget"]
                or r["goalSpent"]!=r["homeSpent"]+r["schoolSpent"]+r["bufferSpent"]):
            raise ValueError(f"Inconsistent accounts in {year} ({case})")
        remaining = r["coverLeft"]
        if year<2030 and case not in ("control","goals"):
            comparable = {k:v for k,v in r.items() if k!="case"}
            if reference.setdefault((r["seed"],year),comparable)!=comparable:
                raise ValueError("Anticipated run or payment")
    summary = {}
    for case in CASES:
        group = [r for r in rows if r["case"]==case]
        metrics = {k:sum(r[k] for r in group if k not in END or r["year"]==YEARS.stop-1)/len(SEEDS)
                   for k in (*KEYS,"creditCents","aidCents") if k not in ("coverStart","sectorError")}
        metrics["exhausted"] = sum(r["year"]==YEARS.stop-1 and r["coverLeft"]==0 for r in group
                                   if CASES[case].get("insuredLimit"))
        metrics["openingClients"] = sum(r["depositors"] for r in group if r["year"]==2030)/len(SEEDS)
        summary[case] = metrics
    return dict(model=model_id(),generator=digest(Path(__file__)),law=BILL,design=CASES,seeds=list(SEEDS),
                years=list(YEARS),size=SIZE,branch="law",summary=summary,pairs=comparisons())


def verify(folder=SAVED):
    with (folder/"wallets.csv").open(encoding="utf-8") as file:
        rows = [{k:(v if k=="case" else int(v)) for k,v in row.items()} for row in csv.DictReader(file)]
    report = summarize(rows)
    if report!=json.loads((folder/"wallets.json").read_text(encoding="utf-8")):
        raise ValueError("Regenerate wallet study")
    return report


def build(jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = [r for block in pool.map(sample,SEEDS) for r in block]
    report = summarize(rows)
    if signature!=report["model"]:
        raise RuntimeError("The simulation changed")
    SAVED.mkdir(parents=True,exist_ok=True)
    with (SAVED/"wallets.csv").open("w",encoding="utf-8",newline="") as output:
        writer = csv.DictWriter(output,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(SAVED/"wallets.json",report)
    verify()
    print(len(rows),"matched deposit years")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if args.verify:
        verify()
    else:
        build(args.jobs)
