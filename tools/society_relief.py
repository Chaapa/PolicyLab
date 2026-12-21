"""Paired simulations of the annual rent allowance, in whole 2026 dollars."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np

from policylab.society.law import compile_law
from policylab.society.rent_aid import TOTALS
from policylab.society.series import validate
from policylab.society.service import calculate, DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.agents import Experiment
from policylab.state.library import digest, write_json
from policylab.state.policy import BASE as POLICY
from policylab.state.production import MONETARY
from tools.society_debate import BASE, GROUPS as PREVIOUS, SIZE, YEARS
from tools.society_families import opening

GROUPS = {"replay":PREVIOUS["fresh"],"fresh":range(742,762)}
STANDARD = dict(key="rent_aid",value=300,burden=30,start=2027)
CASES = dict(standard=STANDARD,higher=dict(STANDARD,value=600),
             targeted=dict(STANDARD,below=4500,taper=2500))
PAIRS = dict(ceiling=("standard","higher"),targeting=("standard","targeted"))


def bill(case):
    return dict(version=1,clauses=[CASES[case].copy()])


def plans():
    seeds = GROUPS["fresh"]
    spec = dict(version=1,model=model_id(),region="US-CO",branch=0,mode="laws",count=len(seeds),
                years=len(YEARS),follow=1,program="",policy=asdict(POLICY),
                config=asdict(Experiment(SIZE,seeds.start,start=1,**MONETARY)))
    return {name:validate(dict(spec,plans=[dict(draft=dict(law=bill(case)),conditions=asdict(BASE))
                                           for case in pair])) for name,pair in PAIRS.items()}


def sample(seed):
    run = opening(SIZE,seed)
    data = []
    for case in CASES:
        baseline,paired = {},{}

        def observe(path,f,row):
            year = row["year"]
            if year==2026 or path not in ("base","law"):
                return
            # Keep only households present at opening, never substitute new families.
            h = f.h
            if path=="base":
                baseline[year] = (h.key[:SIZE].copy(),h.live[:SIZE].copy(),h.stress[:SIZE].copy())
                return
            ids,live,stress = baseline[year]
            same = (ids==h.key[:SIZE]) & live & h.live[:SIZE]
            paid = same & (f.rent_paid_aid[:SIZE]>0)
            before,after = stress[paid],h.stress[:SIZE][paid]
            paired[year] = dict(matched=int(same.sum()),matchedPaid=int(paid.sum()),
                                stressedBefore=int(before.sum()),stressedAfter=int(after.sum()),
                                relieved=int((before&~after).sum()),worsened=int((~before&after).sum()))

        out = calculate(run,compile_law(bill(case),run.layout),years=len(YEARS),follow=1,branch=0,
                        conditions=BASE,channels=DEFAULTS["channels"],details=False,observe=observe)
        rows = {k:v["rows"] for k,v in out["paths"].items()}
        for i,year in enumerate(YEARS,1):
            law,base,vote = (rows[k][i] for k in ("law","base","voted"))
            a = law["rentAssessment"]
            if (not law["active"] or a["maximum"]!=12*CASES[case]["value"] or a["share"]!=30
                    or any(rows[k][i]["rentAid"] for k in ("absent","base"))):
                raise ValueError("Wrong rent allowance schedule")
            data.append(dict(seed=seed,case=case,year=year,
                tenants=a["tenants"],burdened=a["burdened"],gap=a["gap"],
                **{k:law[k] for k in TOTALS},**paired[year],
                homes=law["homes"],stressed=law["stressed"],budget=law["budget"],
                baseHomes=base["homes"],baseStressed=base["stressed"],baseBudget=base["budget"],
                approved=out["approved"] or 0,votedActive=int(vote["active"]),
                votedPaid=vote["rentAid"],votedFunded=vote["rentFunded"]))
        del out
    return data


def aggregate(rows):
    identity = [(s,c,y) for seeds in GROUPS.values() for s in seeds for c in CASES for y in YEARS]
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=identity:
        raise ValueError("Missing or repeated household study")
    totals,opening,passage = {},{},{}
    for r in rows:
        seed,case,year = r["seed"],r["case"],r["year"]
        a = r["approved"]
        if (a not in (0,*range(2026,YEARS.stop,2)) or passage.setdefault((seed,case),a)!=a
                or r["votedActive"]!=int(0<a<year)
                or not 0<=r["votedFunded"]<=r["votedPaid"]<=12*CASES[case]["value"]*r["votedFunded"]
                or (not r["votedActive"] and r["votedPaid"])):
            raise ValueError("Invalid legislative dates or vote-dependent disbursement")
        if (not 0<=r["rentCovered"]<=r["rentFunded"]<=r["rentEligible"]<=r["burdened"]<=r["tenants"]<=r["homes"]
                or not 0<=r["rentDenied"]<=r["rentClaim"]==r["rentAid"]+r["rentDenied"]<=r["gap"]
                or not r["rentFunded"]<=r["rentAid"]<=12*CASES[case]["value"]*r["rentFunded"]
                or not r["rentEligible"]<=r["rentClaim"]<=12*CASES[case]["value"]*r["rentEligible"]):
            raise ValueError("Unbalanced rent allowance")
        if (not 0<=r["matchedPaid"]<=min(r["matched"],r["rentFunded"])
                or not r["matched"]<=min(SIZE,r["homes"],r["baseHomes"])
                or not 0<=r["relieved"]<=r["stressedBefore"]<=r["baseStressed"]<=r["baseHomes"]
                or not 0<=r["worsened"]<=r["stressedAfter"]<=r["stressed"]<=r["homes"]
                or r["stressedBefore"]-r["relieved"]!=r["stressedAfter"]-r["worsened"]
                or r["stressedAfter"]+r["relieved"]>r["matchedPaid"]):
            raise ValueError("Unbalanced matched outcomes")
        if year==YEARS.start:
            t = tuple(r[k] for k in ("tenants","burdened","gap","homes"))
            if opening.setdefault(seed,t)!=t:
                raise ValueError("Initial tenant populations differ")
        group = next(k for k,v in GROUPS.items() if seed in v)
        t = totals.setdefault(group+"."+case,Counter())
        t.update({k:v for k,v in r.items() if k not in ("seed","year","case","approved","budget","baseBudget")})
        if year==YEARS.stop-1:
            t["adopted"] += a>0
            t["applied"] += r["votedActive"]
            t["closingBudget"] += r["budget"]
            t["closingBase"] += r["baseBudget"]
    return {k:dict(v) for k,v in totals.items()}

def divergent_controls(rows):
    # The proposal can change who is elected before the first payment.
    scenarios = {}
    for r in rows:
        if r["year"]==YEARS.start:
            scenarios.setdefault(r["seed"],set()).add((r["baseBudget"],r["baseStressed"]))
    return [seed for seed,pairs in scenarios.items() if len(pairs)>1]


CONTROL_FIELDS = ("budget","stressed","publicLoss","embezzlement","corruption","tax","aid","rentAid")


def trace_controls(seed):
    """Repeat the opening year, holding the no-proposal branch fixed across drafts."""
    run = opening(SIZE,seed)
    data = {}
    for case in CASES:
        out = calculate(run,compile_law(bill(case),run.layout),years=1,follow=1,branch=0,
                        conditions=BASE,channels=DEFAULTS["channels"],details=False)
        data[case] = {}
        for path in ("base","absent"):
            row = out["paths"][path]["rows"][1]
            data[case][path] = {k:row[k] for k in CONTROL_FIELDS}
    return dict(seed=seed,year=YEARS.start,paths=data)


def check_controls(rows,controls):
    if [v["seed"] for v in controls]!=divergent_controls(rows):
        raise ValueError("Missing discussion control")
    opening = {(r["seed"],r["case"]):r for r in rows if r["year"]==YEARS.start}
    for v in controls:
        if v["year"]!=YEARS.start or set(v["paths"])!=set(CASES):
            raise ValueError("Missing draft or year in discussion control")
        for case,paths in v["paths"].items():
            row = opening[v["seed"],case]
            if (set(paths)!={"base","absent"} or any(set(p)!=set(CONTROL_FIELDS) or p["rentAid"]
                                                    for p in paths.values())
                    or paths["absent"]!=v["paths"]["standard"]["absent"]
                    or paths["base"]["budget"]!=row["baseBudget"]
                    or paths["base"]["stressed"]!=row["baseStressed"]):
                raise ValueError("Different no-proposal history or wrong discussion control")


def read(folder):
    with (folder/"relief.csv").open(newline="",encoding="utf-8") as f:
        return [{k:v if k=="case" else int(v) for k,v in row.items()} for row in csv.DictReader(f)]


def report(folder):
    rows = read(folder)
    controls = json.loads((folder/"controls.json").read_text(encoding="utf-8"))
    check_controls(rows,controls)
    return dict(model=model_id(),generator=digest(Path(__file__)),csv=digest(folder/"relief.csv"),
                controls=digest(folder/"controls.json"),differentControls=divergent_controls(rows),
                groups={k:list(v) for k,v in GROUPS.items()},size=SIZE,years=list(YEARS),
                conditions=asdict(BASE),cases=CASES,results=aggregate(rows))


def verify(folder):
    data = report(folder)
    if data!=json.loads((folder/"relief.json").read_text(encoding="utf-8")):
        raise ValueError("Rebuild the rent allowance study")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}.json").read_text(encoding="utf-8")):
            raise ValueError("Rent allowance plan differs from the published comparison")
    return data


def build(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    rows = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for batch in pool.map(sample,[s for seeds in GROUPS.values() for s in seeds]):
            rows.extend(batch)
            print("Population",batch[0]["seed"],flush=True)
    if signature!=model_id():
        raise ValueError("Model changed during simulation")
    aggregate(rows)
    with (folder/"relief.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"controls.json",[trace_controls(seed) for seed in divergent_controls(rows)])
    write_json(folder/"relief.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"relief")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,r["rentFunded"],r["rentAid"],r["relieved"],r["worsened"])
