"""Paired experiments on annual applications for the rent allowance."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import csv
from dataclasses import asdict
import json
from pathlib import Path

from policylab.society.applications import TOTALS as APPLICATION_TOTALS
from policylab.society.audit import application_balances
from policylab.society.bills import APPLICATIONS
from policylab.society.law import compile_law
from policylab.society.rent_aid import TOTALS
from policylab.society.series import validate
from policylab.society.service import calculate, DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.agents import Experiment
from policylab.state.library import digest, write_json
from policylab.state.policy import BASE as POLICY
from policylab.state.production import MONETARY
from tools.society_families import opening
from tools.society_relief import BASE, GROUPS as PREVIOUS, SIZE, STANDARD, YEARS


GROUPS = {"replay":PREVIOUS["fresh"],"fresh":range(842,862)}
CASES = dict(auto=STANDARD,
             instant=dict(STANDARD,applications=dict(APPLICATIONS,delay=0,capacity=1000)),
             delay=dict(STANDARD,applications=dict(APPLICATIONS,capacity=1000)),
             queue=dict(STANDARD,applications=dict(APPLICATIONS,capacity=80)))
PAIRS = dict(filing=("auto","instant"),delay=("instant","delay"),capacity=("delay","queue"))
OFFICE = ("opening","capacity","ready","contract","burden","target","revised","waitYears",
          "oldest","waitingAmount","unfiledAmount","incompleteAmount")


def bill(case):
    return dict(version=1,clauses=[deepcopy(CASES[case])])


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
        out = calculate(run,compile_law(bill(case),run.layout),years=len(YEARS),follow=1,branch=0,
                        conditions=BASE,channels=DEFAULTS["channels"],details=False)
        rows = {k:v["rows"] for k,v in out["paths"].items()}
        for i,year in enumerate(YEARS,1):
            law,base,vote,absent = (rows[k][i] for k in ("law","base","voted","absent"))
            a = law["rentAssessment"]
            office = law.get("rentOffice",{})
            if (not law["active"] or a["maximum"]!=12*STANDARD["value"] or a["share"]!=STANDARD["burden"]
                    or office.get("policy")!=CASES[case].get("applications") or base["rentAid"] or absent["rentAid"]):
                raise ValueError("Wrong rent allowance schedule")
            data.append(dict(seed=seed,case=case,year=year,
                tenants=a["tenants"],burdened=a["burdened"],gap=a["gap"],
                **{k:law[k] for k in TOTALS+APPLICATION_TOTALS},**{k:office.get(k,0) for k in OFFICE},
                homes=law["homes"],stressed=law["stressed"],budget=law["budget"],
                baseHomes=base["homes"],baseStressed=base["stressed"],baseBudget=base["budget"],
                absentStressed=absent["stressed"],absentBudget=absent["budget"],
                approved=out["approved"] or 0,votedActive=int(vote["active"]),
                votedPaid=vote["rentAid"],votedFunded=vote["rentFunded"],votedWaiting=vote["rentWaiting"]))
        del out
    return data


def aggregate(rows):
    identity = [(s,c,y) for seeds in GROUPS.values() for s in seeds for c in CASES for y in YEARS]
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=identity:
        raise ValueError("Missing or repeated application scenario")
    totals,opening,passage,controls = {},{},{},{}
    for r in rows:
        seed,case,year = r["seed"],r["case"],r["year"]
        a = r["approved"]
        policy = CASES[case].get("applications")
        if (a not in (0,*range(2026,YEARS.stop,2)) or passage.setdefault((seed,case),a)!=a
                or r["votedActive"]!=int(0<a<year)
                or not 0<=r["votedFunded"]<=r["votedPaid"]<=12*STANDARD["value"]*r["votedFunded"]
                or (not r["votedActive"] and (r["votedPaid"] or r["votedWaiting"]))):
            raise ValueError("Invalid legislative dates or vote-dependent disbursement")
        if (not 0<=r["rentCovered"]<=r["rentFunded"]<=r["rentEligible"]<=r["rentQualified"]
                <=r["burdened"]<=r["tenants"]<=r["homes"]
                or not 0<=r["rentDenied"]<=r["rentClaim"]==r["rentAid"]+r["rentDenied"]<=r["gap"]
                or not r["rentFunded"]<=r["rentAid"]<=12*STANDARD["value"]*r["rentFunded"]
                or not r["rentEligible"]<=r["rentClaim"]<=12*STANDARD["value"]*r["rentEligible"]
                or not r["rentQualified"]<=r["rentPotential"]<=min(r["gap"],12*STANDARD["value"]*r["rentQualified"])):
            raise ValueError("Unbalanced rent allowance")
        if year==YEARS.start:
            previous = {}
            t = tuple(r[k] for k in ("tenants","burdened","gap","homes","rentPotential","rentQualified"))
            if opening.setdefault(seed,t)!=t:
                raise ValueError("Initial tenant populations differ")
        control = tuple(r[k] for k in ("baseHomes","baseStressed","baseBudget","absentStressed","absentBudget"))
        if controls.setdefault((seed,year),control)!=control:
            raise ValueError("Different control histories across application rules")
        if (not application_balances(previous,dict(r,rentOffice=r if policy else None,rentAssessment=r))
                or (not policy and any(r[k] for k in OFFICE))
                or (policy and (r["capacity"]!=SIZE*policy["capacity"]//1000
                    or r["rentLate"]!=(r["rentReviewed"] if policy["delay"] else 0)
                    or r["ready"]!=(r["opening"]-r["rentDeparted"] if policy["delay"] else r["rentApplicants"])))
                or r["rentCancelled"] or not 0<=r["oldest"]<=year-YEARS.start):
            raise ValueError("Unbalanced application queue")
        previous = r
        group = next(k for k,v in GROUPS.items() if seed in v)
        t = totals.setdefault(group+"."+case,Counter())
        t.update({k:v for k,v in r.items() if k not in (
            "seed","year","case","approved","budget","baseBudget","absentBudget","oldest","opening","rentWaiting","votedWaiting")})
        t["backlogYears"] += r["ready"]-r["rentReviewed"]
        t["waitingYears"] += r["rentWaiting"]
        t["oldest"] = max(t["oldest"],r["oldest"])
        if year==YEARS.stop-1:
            t["adopted"] += a>0
            t["applied"] += r["votedActive"]
            t["closingBudget"] += r["budget"]
            t["closingBase"] += r["baseBudget"]
            t["closingQueue"] += r["rentWaiting"]
            t["closingBacklog"] += r["ready"]-r["rentReviewed"]
            t["closingVoted"] += r["votedWaiting"]
    return {k:dict(v) for k,v in totals.items()}


def read(folder):
    with (folder/"applications.csv").open(newline="",encoding="utf-8") as f:
        return [{k:v if k=="case" else int(v) for k,v in row.items()} for row in csv.DictReader(f)]


def report(folder):
    return dict(model=model_id(),generator=digest(Path(__file__)),csv=digest(folder/"applications.csv"),
                groups={k:list(v) for k,v in GROUPS.items()},size=SIZE,years=list(YEARS),
                conditions=asdict(BASE),cases=CASES,results=aggregate(read(folder)))


def verify(folder):
    data = report(folder)
    if data!=json.loads((folder/"applications.json").read_text(encoding="utf-8")):
        raise ValueError("Rebuild the rent application study")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}.json").read_text(encoding="utf-8")):
            raise ValueError("Application plan differs from the published comparison")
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
    with (folder/"applications.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"applications.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"applications")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,r["rentFunded"],r["rentAid"],r["rentReviewed"],r["closingQueue"])
