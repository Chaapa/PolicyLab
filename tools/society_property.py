"""Colorado. Matched deadlines in the scheduled path, plus an income handoff check."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
import json
from pathlib import Path
from statistics import mean

from policylab.society.families import Families
from policylab.society.law import compile_law,resolve,discussed
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS,SAVED
from policylab.society.settings import INITIAL,model_id
from policylab.society.titles import Titles
from policylab.state.library import digest,write_json
from tools.society_families import opening

CASES={
    "reference":{},
    "auction":{"auction":1},
    "cash":{"auction":1,"investorFund":0},
    "tight":{"auction":1,"mortgages":0},
    "low":{"auction":1,"takeup":25},
    "split":{"auction":1,"affiliate":1},
    "visible":{"auction":1,"affiliate":1},
    "opaque":{"auction":1,"affiliate":1,"opaque":100}
}
SEEDS=range(42,47)
TERMS=(1,3,5)
GROUPS=("accounts","tenants","stable","fixedJobs")


def replay(panel):
    """Independently recover every company and the total property stock from the journal."""
    journal=panel["titles"]
    owner=journal["opening"]["owner"].copy()
    traces=[]
    for y,r in zip(journal["years"],panel["rows"],strict=True):
        if y["year"]!=r["year"] or len(y["debt"])!=len(y["price"]):
            raise ValueError("Incomplete history")
        for m in y["moves"]:
            j=m["unit"]-1
            if m["kind"]=="build":
                if j!=len(owner) or m["seller"] is not None:
                    raise ValueError("Incorrect new address")
                owner.append(None)
            if (j<0 or j>=len(owner) or owner[j]!=m["seller"] or m["seller"]==m["buyer"]
                    or m["price"]!=m["cash"]+m["borrowed"]
                    or m["after"]!=m["before"]+m["borrowed"]-m["paid"]-m["loss"]
                    or min(m[k] for k in ("before","after","cash","paid","borrowed","loss"))<0):
                raise ValueError("Inconsistent title change or settlement")
            owner[j]=m["buyer"]
        counts=[0]*len(r["firms"])
        value=[0]*len(counts)
        loan=[0]*len(counts)
        for o,p,d in zip(owner,y["price"],y["debt"],strict=True):
            if o.startswith("C"):
                j=int(o[1:])-1
                counts[j]+=1
                value[j]+=p
                loan[j]+=d
            elif d and not o.startswith("H"):
                raise ValueError("Secured loan without borrower")
        if (len(owner)!=r["units"] or sum(counts)!=r["corporate"] or max(counts)!=r["biggest"]
                or sum(y["debt"])!=r["debt"]+r["investorDebt"]
                or sum(o.startswith("H") for o in owner)!=r["owners"]):
            raise ValueError("Journal does not recover the stock")
        for j,f in enumerate(r["firms"]):
            if (counts[j]!=f["units"] or loan[j]!=f["debt"]
                    or value[j]+f["cash"]-loan[j]-f["adminDue"]!=f["value"]):
                raise ValueError("Company portfolio or book value mismatch")
        if traces and (sum(y["price"])-prior-r["constructionCost"]!=y["revaluation"]
                       or y["revaluation"]!=r["housingGain"]):
            raise ValueError("Construction or valuation mismatch")
        prior=sum(y["price"])
        traces.append(counts)
    return traces


def plan(key,phase):
    clause=dict(key="cap",value=80,phase=phase)
    if key in ("visible","opaque"):
        return dict(version=1,clauses=[dict(clause,end=2031),
                    dict(key="cap",value=80,basis="controller",start=2032)])
    return dict(version=1,clauses=[clause])


def scheduled(run,key,phase):
    # The scheduled path is independent of the other three populations in calculate().
    proposal=compile_law(plan(key,phase),run.layout)
    clauses=proposal["law"]["clauses"]
    f=Families(run,conditions=replace(INITIAL,**CASES[key]))
    f.units.journal=Titles(f.units,f.h)
    office=Politics()
    for year in range(2026,2037):
        rules,_=resolve(clauses,year,2027,f.history[-1])
        if year>2026:
            if len(clauses)>1 and year==2032:
                f.units.deadline=None
            f.year(year,{**office.laws(year),**rules})
        debate=dict(proposal,rules=discussed(clauses,year))
        office.session(f,debate,year,DEFAULTS["channels"],bool(rules),False,formal=False,applied=rules)
    rows=f.history[1:]
    last=rows[-1]
    trace=replay(dict(rows=f.history,titles=f.units.journal.report()))
    errors=[abs(r[k]) for r in rows for k in ("error","firmError","sectorError","lenderError",
                                                "mortgageError","budgetError","buildingError")]
    return dict(seed=run.cfg.seed,case=key,phase=phase,owners2027=rows[0]["owners"],
                owners=last["owners"],debt=last["debt"],firmDebt=last["investorDebt"],
                company=max(trace[-1]),group=last["groupLargest"],visible=last["visibleExcess"],
                actual=last["groupExcess"],actual2032=rows[5]["groupExcess"],
                visible2032=rows[5]["visibleExcess"],titles=last["units"],replayed=len(trace),
                error=max(errors),**{k:sum(r[k] for r in rows) for k in (
                "investorIssued","investorPrincipal","saleDebt","seizedDebt","investorInterest",
                "investorSeized","investorLoss","purchases","coop","cooperativeCost","defaults",
                "acquired","investorPurchases","built","newSold","newProceeds","builderSales","servicing","firmVacancy",
                "premium","contested","reassigned","linksFound","housingGain")})


def sample(seed):
    run=opening(3000,seed)
    return [scheduled(run,key,phase) for key in CASES for phase in TERMS]


def income(seed):
    f=Families(opening(10000,seed))
    legislature=Politics()
    legislature.session(f,None,2026,DEFAULTS["channels"],False,False)
    f.year(2027,legislature.laws(2027))
    report=f.history[-1]["incomeBridge"]
    return [dict(seed=seed,group=key,**report[key]) for key in GROUPS]


def check(rows,incomes):
    expected={(s,k,p) for s in SEEDS for k in CASES for p in TERMS}
    if len(rows)!=len(expected) or {(r["seed"],r["case"],r["phase"]) for r in rows}!=expected:
        raise ValueError("Unpaired deadlines")
    for r in rows:
        if (r["error"] or r["replayed"]!=11 or r["company"]>r["group"] or r["newSold"]>r["built"]
                or r["visible"]>r["actual"] or r["visible2032"]>r["actual2032"]
                or r["firmDebt"]!=r["investorIssued"]-r["investorPrincipal"]-r["saleDebt"]-r["seizedDebt"]
                or r["case"] in ("cash","reference") and r["investorIssued"]):
            raise ValueError("Invalid property study")
    if [(r["seed"],r["group"]) for r in incomes]!=[(s,k) for s in range(42,62) for k in GROUPS]:
        raise ValueError("Missing income sample")
    for r in incomes:
        if (r["prior"]!=r["focal"]+r["other"] or r["growth"]!=r["gross"]-r["prior"]
                or r["gross"]!=r["local"]+r["external"]+r["site"]+r["pension"]
                or r["gross"]!=r["primaryWages"]+r["additionalWages"]+r["pension"]
                or r["n"]<=0 or r["group"]=="fixedJobs" and r["employedAfter"]!=r["employedBefore"]):
            raise ValueError("Unreconciled income components")
    return dict(model=model_id(),generator=digest(Path(__file__)),settings=asdict(INITIAL),
                households=3000,years=10,cases=CASES,seeds=list(SEEDS),terms=list(TERMS),
                property=[dict(case=k,phase=p,**{v:mean(r[v] for r in rows if r["case"]==k and r["phase"]==p)
                          for v in rows[0] if v not in ("seed","case","phase")}) for k in CASES for p in TERMS],
                income={k:{v:sum(r[v] for r in incomes if r["group"]==k)
                        for v in incomes[0] if v not in ("group","seed")} for k in GROUPS})


def verify(folder=SAVED):
    def read(name):
        name_key="group" if name=="income.csv" else "case"
        with (folder/name).open(encoding="utf-8") as file:
            return [{k:(v if k==name_key else int(v))
                     for k,v in row.items()} for row in csv.DictReader(file)]
    result=check(read("property.csv"),read("income.csv"))
    if result!=json.loads((folder/"property.json").read_text(encoding="utf-8")):
        raise ValueError("Rebuild property study")


def build(jobs):
    signature=model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows=[]
        for population in pool.map(sample,SEEDS):
            rows.extend(population)
            print("Matched deadlines",population[0]["seed"],flush=True)
        incomes=[r for group in pool.map(income,range(42,62)) for r in group]
    report=check(rows,incomes)
    if signature!=report["model"]:
        raise RuntimeError("Model changed")
    for name,panel in [("property.csv",rows),("income.csv",incomes)]:
        with (SAVED/name).open("w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,list(panel[0]))
            writer.writeheader()
            writer.writerows(panel)
    write_json(SAVED/"property.json",report)
    verify()
    print(len(rows),"paths and",len(incomes),"income groups")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=1)
    cli.add_argument("--verify",action="store_true")
    args=cli.parse_args()
    if args.verify:
        verify()
    else:
        build(args.jobs)
