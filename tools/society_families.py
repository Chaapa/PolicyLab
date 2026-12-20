"""Reproduce the household and concentration checks for all four trajectories."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json

from policylab.society.bills import EXAMPLE, analyze
from policylab.society.families import Families
from policylab.society.service import DEFAULTS, PATHS, SAVED, calculate
from policylab.society.settings import INITIAL, model_id
from policylab.state.engine import Experiment, simulate
from policylab.state.library import digest, write_json
from policylab.state.production import MONETARY


CASES = [(3000,k) for k in range(42,47)]+[(10000,42)]
SIZES = (1874,1875,3125,3126,10000)
METRICS = ("homes","population","children","residentCare","publicCare","kinCare","trustHomes",
           "trustAssets","trustDebt","careCost","births","deaths","arrived","leftState","entryWait",
           "enterHomes","exitHomes","entryCash","exitCash","exitBills","exitLoan","exitEquity",
           "divorces","divorcesWaiting","couples","splitAssets","splitRentals","equityGap",
           "ordersForChildren","supportDue","supportPaid","supportArrears","supportClosed",
           "estates","departures","families","heirs","sharedEstates","inherited","inheritTax",
           "owners","units","biggest","corporate","budget","stressed","sectorError")


def opening(size,seed):
    return simulate(Experiment(size,seed,start=1,**MONETARY),baseline_only=True)


def measure(case):
    size,seed=case
    result=calculate(opening(size,seed),analyze(EXAMPLE),years=50,follow=1,branch=0,
                     channels=DEFAULTS["channels"],details=False)
    rows=[]
    for path,panel in result["paths"].items():
        for r,checks in zip(panel["rows"],[0]+panel["audit"]["checks"],strict=True):
            rows.append(dict(size=size,seed=seed,path=path,year=r["year"],checks=checks,
                             **{k:r.get(k) for k in METRICS}))
    return rows


def scale(seed):
    for n in SIZES:
        run=opening(n,seed)
        x=Families(run).units.portfolios()
        uniform=Families(run,conditions=replace(INITIAL,concentration=0)).units.portfolios()
        if x.sum()!=uniform.sum() or len(x)!=len(uniform):
            raise ArithmeticError("Opening distribution changed the stock")
        yield dict(seed=seed,homes=n,companies=len(x),stock=int(x.sum()),largest=int(x.max()),
                   largestShare=round(100*x.max()/max(1,x.sum()),4),
                   initialExcess=int((x-80).clip(min=0).sum()),
                   uniformLargest=int(uniform.max()),uniformExcess=int((uniform-80).clip(min=0).sum()))


def verify(folder):
    manifest=json.loads((folder/"families.json").read_text(encoding="utf-8"))
    if manifest["model"]!=model_id() or manifest["conditions"]!=asdict(INITIAL) or manifest["text"]!=EXAMPLE:
        raise ValueError("Rebuild family study for current model")
    for name in ("families.csv","concentration.csv"):
        if digest(folder/name)!=manifest["files"][name]:
            raise ValueError(f"Stale study table {name}")
    expected={(size,seed,path,year) for size,seed in CASES for path in PATHS for year in range(2026,2077)}
    previous={}
    total=0
    with (folder/"families.csv").open(encoding="utf-8") as file:
        for record in csv.DictReader(file):
            r={k:int(v) for k,v in record.items() if v and k!="path"}
            group=r["size"],r["seed"],record["path"]
            expected.remove((*group,r["year"]))
            if r["residentCare"]+r["publicCare"]+r["kinCare"]!=r["children"]:
                raise ValueError("Unassigned child")
            if r["year"]>2026:
                prev=previous[group]
                if (r["year"]!=prev["year"]+1 or r["sectorError"] or r["checks"]<11
                        or r["population"]!=prev["population"]+r["arrived"]-r["leftState"]+r["births"]-r["deaths"]
                        or r["homes"]!=prev["homes"]+r["enterHomes"]-r["exitHomes"]+r["departures"]-r["estates"]-r["families"]
                        or r["supportPaid"]+r["supportArrears"]+r["supportClosed"]!=r["supportDue"]+prev.get("supportArrears",0)
                        or r["careCost"]!=6900*(r["kinCare"]+r["publicCare"])):
                    raise ValueError(f"Unmatched family record {group} in {r['year']}")
                total+=r["checks"]
            previous[group]=r
    if expected or total!=manifest["checks"]:
        raise ValueError("Incomplete 50-year comparison")
    sizes={(seed,n) for seed in range(42,47) for n in SIZES}
    with (folder/"concentration.csv").open(encoding="utf-8") as file:
        for r in csv.DictReader(file):
            sizes.remove((int(r["seed"]),int(r["homes"])))
            if (int(r["companies"])!=INITIAL.companies or int(r["largest"])>int(r["stock"])
                    or int(r["uniformLargest"])>int(r["stock"]) or int(r["uniformExcess"])<0):
                raise ValueError("Unexpected opening ownership structure")
    if sizes:
        raise ValueError("Incomplete scale comparison")


def study(jobs):
    model=model_id()
    annual=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for rows in pool.map(measure,CASES):
            annual.extend(rows)
            print("Fifty years",rows[0]["size"],rows[0]["seed"],flush=True)
    sizes=[row for seed in range(42,47) for row in scale(seed)]
    if model!=model_id():
        raise RuntimeError("Model changed during study")
    SAVED.mkdir(exist_ok=True,parents=True)
    files={}
    for name,rows in (("families.csv",annual),("concentration.csv",sizes)):
        with (SAVED/name).open("w",encoding="utf-8",newline="") as file:
            writer=csv.DictWriter(file,list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        files[name]=digest(SAVED/name)
    write_json(SAVED/"families.json",dict(model=model,conditions=asdict(INITIAL),text=EXAMPLE,
               cases=CASES,years=50,paths=PATHS,checks=sum(r["checks"] for r in annual),files=files))
    verify(SAVED)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=1)
    study(parser.parse_args().jobs)
