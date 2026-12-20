"""Matched first-year income and ten-year employment and lending experiments."""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from policylab.society.audit import credit, payroll
from policylab.society.families import Families
from policylab.society.law import compile_law
from policylab.society.ownership import count, totals
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS, SAVED, calculate
from policylab.society.settings import Conditions, model_id
from policylab.state.library import digest, write_json
from tools.society_families import opening
from tools.society_rent import sample

MODES = ("reset","contracts","monthly")
STRESS = dict(exports=65,imports=150)
CRISIS = dict(hiringCycle=2,creditSupply=0)
CASES = {
    "annual": ("absent",dict(STRESS,hiringCycle=1)),
    "monthly": ("absent",dict(STRESS,hiringCycle=2)),
    "unlimited": ("law",CRISIS),
    "limited": ("law",dict(CRISIS,funding=1)),
    "noNotes": ("law",dict(CRISIS,funding=1,publicLimit=0)),
}
BILL = dict(version=1,clauses=[dict(key="dividend",value=2500)])
FIELDS = ("employees","jobPool","retainedJobs","joblessMonths","displaced","rehired","peopleBack",
          "peopleLost","plantClosures","newFirms","income","tax","stressed","defaults","bankLoss",
          "mortgageRetained","publicDebt","regularDebt","emergencyDebt","localDebt","outsideDebt",
          "aidRequested","aid","aidDenied","sectorError")


def transition(run,mode):
    f = Families(run,conditions=Conditions(hiringCycle=mode))
    a,p,n = f.opening_income,f.p,f.original
    jobs = p.employer.copy()
    assembly = Politics()
    assembly.session(f,None,2026,DEFAULTS["channels"],False,False)
    first,_,prior = sample(f)
    f.year(2027,assembly.laws(2027))
    last,_,after = sample(f)
    row = f.history[-1]
    if not credit(f.history[0],row) or not payroll(row):
        raise ValueError("Invalid trial ledger")
    home = a["home"]
    initial = slice(len(home))
    residents = p.alive[initial] & (p.home[initial]==home)
    same = (count(home[residents],n)==a["people"]) & (a["people"]==f.h.adults[:n]+f.h.kids[:n])
    stable = same & first & last[:n] & (count(home[p.work[initial]!=a["working"]],n)==0)
    primary = a["primary"]
    new = totals(p.home[initial],p.wage[initial]*primary,len(f.h.live))[:n]
    before = primary & (jobs>=0)
    kept = count(home[before & (jobs==p.employer[initial])],n)
    # Reprice both years at December's hourly rate. Only count the original
    # primary workers who held local jobs at both closes. Keep the rest explicit.
    ids = np.flatnonzero(before & (p.employer[initial]>=0))
    units = home[ids]
    journal = run.base.households
    rate = journal.wage.to_numpy()[-n:][units]
    paid = (journal.hours.to_numpy()+journal.leave.to_numpy()).reshape(12,n).sum(axis=0)[units]
    wages = journal.wages.to_numpy().reshape(12,n).sum(axis=0)[units]
    next_hours = f.plants.paid_hours[ids]
    next_pay = f.plants.base_pay[ids]
    timing = totals(units,paid*rate-wages,n)
    hours = totals(units,(next_hours-paid)*rate,n)
    repricing = totals(units,next_pay-next_hours*rate,n)
    change = new-a["focal"]
    data = dict(prior=prior,gross=after[:n],growth=after[:n]-prior,
                continuing=count(units,n),timingCents=timing,hourCents=hours,rateCents=repricing,
                remainingCents=change*100-totals(units,next_pay-wages,n),
                main=change,rest=after[:n]-new-a["other"],
                employed=count(home[before],n),sameFirm=kept)
    return stable,data


def wages(seed):
    run = opening(10000,seed)
    panel = [transition(run,k) for k in range(len(MODES))]
    common = np.logical_and.reduce([stable for stable,_ in panel])
    results = []
    for mode,(mask,values) in zip(MODES,panel,strict=True):
        for cohort,ids in (("own",mask),("common",common)):
            results.append(dict(seed=seed,mode=mode,cohort=cohort,n=int(ids.sum()),
                                **{k:int(v[ids].sum()) for k,v in values.items()}))
    return results


def path(run,key,years=10):
    branch,options = CASES[key]
    result = calculate(run,compile_law(BILL,run.layout),years=years,follow=1,branch=0,
                       channels=DEFAULTS["channels"],details=False,conditions=Conditions(**options))
    return result["paths"][branch]["rows"][1:]


def stress(seed):
    run = opening(3000,seed)
    records = []
    for key in CASES:
        for r in path(run,key):
            survival = {k+str(a["age"]):a[k] for a in r["survival"] for k in ("opened","alive")}
            records.append(dict(seed=seed,case=key,year=r["year"],**{k:r[k] for k in FIELDS},
                                **survival,interestCents=round(r["governmentInterest"]*100),
                                localCents=round(r["localInterest"]*100),
                                businessLossCents=sum(b["losses"]-b["recovery"] for b in r["lenders"])))
    return records


def summarize(incomes,stressors):
    if [(r["seed"],r["mode"],r["cohort"]) for r in incomes]!=list(product(range(42,62),MODES,("own","common"))):
        raise ValueError("Incomplete payroll study")
    if [(r["seed"],r["case"],r["year"]) for r in stressors]!=list(product(range(42,47),CASES,range(2027,2037))):
        raise ValueError("Incomplete funding study")
    for r in incomes:
        if (r["n"]<=0 or r["growth"]!=r["gross"]-r["prior"] or r["main"]+r["rest"]!=r["growth"]
                or sum(r[k] for k in ("timingCents","hourCents","rateCents","remainingCents"))!=100*r["main"]
                or not 0<=r["sameFirm"]<=r["continuing"]<=r["employed"]<=r["n"]):
            raise ValueError("Unreconciled cohort")
    for s in range(42,62):
        common = [r for r in incomes if r["cohort"]=="common" and r["seed"]==s]
        if len({(r["n"],r["prior"],r["employed"]) for r in common})!=1:
            raise ValueError("Initial population mismatch")
    for r in stressors:
        if (r["sectorError"] or not 0<=r["rehired"]<=r["displaced"] or r["businessLossCents"]<0
                or r["aidRequested"]!=r["aid"]+r["aidDenied"]
                or r["localDebt"]+r["outsideDebt"]!=r["publicDebt"]
                or r["regularDebt"]+r["emergencyDebt"]!=r["publicDebt"]
                or r["case"]=="annual" and r["rehired"]
                or r["case"]=="unlimited" and r["aidDenied"]
                or r["case"]=="noNotes" and r["regularDebt"]
                or r["case"]=="limited" and r["regularDebt"]>3000*Conditions().publicLimit
                or any(r["alive"+k]>r["opened"+k] for k in ("1","3","5"))):
            raise ValueError("Unreconciled credit or employment")
    income = {}
    for cohort,mode in product(("own","common"),MODES):
        group = [r for r in incomes if r["mode"]==mode and r["cohort"]==cohort]
        income.setdefault(cohort,{})[mode] = {k:sum(r[k] for r in group) for k in group[0]
                                              if k not in ("seed","mode","cohort")}
    summary = {}
    end = {"publicDebt","localDebt","outsideDebt","regularDebt","emergencyDebt","employees","stressed"}
    for case in CASES:
        group = [r for r in stressors if r["case"]==case]
        summary[case] = {k:sum(r[k] for r in group if k not in end or r["year"]==2036)/5
                         for k in group[0] if k not in ("seed","case","year")}
    return dict(model=model_id(),generator=digest(Path(__file__)),income=income,stress=summary,
                design={k:dict(branch=b,conditions=c) for k,(b,c) in CASES.items()},law=BILL)


def verify(folder=SAVED):
    def read(name):
        with (folder/name).open(encoding="utf-8") as file:
            return [{k:(v if k in ("mode","cohort","case","group") else int(v))
                     for k,v in row.items()} for row in csv.DictReader(file)]
    incomes = read("wages.csv")
    report = summarize(incomes,read("work.csv"))
    base = [r for r in read("income.csv") if r["group"]=="fixedJobs"]
    for row,ref in zip((r for r in incomes if r["mode"]=="reset" and r["cohort"]=="own"),base,strict=True):
        if (any(row[k]!=ref[k] for k in ("seed","n","prior","gross","growth"))
                or row["main"]!=ref["primaryWages"]-ref["focal"]):
            raise ValueError("Control disagrees with the property study")
    if report!=json.loads((folder/"work.json").read_text(encoding="utf-8")):
        raise ValueError("Regenerate employment study")
    return report


def build(jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        incomes = [row for group in pool.map(wages,range(42,62)) for row in group]
        print(len(incomes),"payroll rows",flush=True)
        stressors = [row for group in pool.map(stress,range(42,47)) for row in group]
    report = summarize(incomes,stressors)
    if signature!=report["model"]:
        raise RuntimeError("The simulation changed")
    for file,rows in (("wages.csv",incomes),("work.csv",stressors)):
        with (SAVED/file).open("w",encoding="utf-8",newline="") as output:
            writer = csv.DictWriter(output,list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    write_json(SAVED/"work.json",report)
    verify()
    print(len(stressors),"matched employment and credit years")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=3)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if args.verify:
        verify()
    else:
        build(args.jobs)
