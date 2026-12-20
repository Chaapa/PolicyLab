"""Reproduce the 0.31 comparison and validate its paired cohorts, historical checks and funding."""
import argparse
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path
from statistics import mean

from policylab.society.series import validate
from policylab.society.service import SAVED
from policylab.society.settings import model_id
from policylab.state.library import digest, write_json
from tools import transition_panel, society_history, income_continuity, society_foundation
from tools.society_history import PANEL, transitions
from tools.society_recovery import plans as examples
from tools.transition_panel import (
    SIZE, SEEDS, SCENARIOS, VALIDATION, WEIGHTS, LONG_SIZE, LONG_SEEDS, build_panel,
)

GROUPS = ("sameWorkers","changedWorkers","changedMembers")
SPLITS = {"original":SEEDS,"replication":VALIDATION}
ALL = (*SEEDS,*VALIDATION)
OPEN = ("focal","openPay","openPension","openOther","unassigned")
TABLES = ("transition.csv","changes.json","stability.csv")


def plans():
    """Only incomeLink changes. The absent contrast isolates the no-proposal world."""
    result = {}
    for case,base in SCENARIOS.items():
        spec = examples()["scale"]
        spec["config"].update(households=SIZE,seed=VALIDATION.start)
        spec.update(years=2,count=len(VALIDATION))
        for w,plan in zip((0,100),spec["plans"],strict=True):
            plan["conditions"] = asdict(replace(base,incomeLink=w))
        result[case] = validate(spec)
    return result


def read(folder,name):
    with (folder/name).open(encoding="utf-8",newline="") as file:
        return [{k:v if k in ("case","group") else int(v) for k,v in r.items()}
                for r in csv.DictReader(file)]


def check_pairs(rows):
    expected = [(s,c,w,g,y) for s in ALL for c in SCENARIOS for w in WEIGHTS for g in GROUPS for y in (2027,2028)]
    if [(r["seed"],r["case"],r["weight"],r["group"],r["year"]) for r in rows]!=expected:
        raise ValueError("Incomplete income comparison")
    matched = {}
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        key = a["seed"],a["case"],a["group"]
        fixed = [a[k] for k in ("n","prior","positive","comparable",*OPEN)]
        if (matched.setdefault(key,fixed)!=fixed or a["prior"]!=sum(a[k] for k in OPEN)
                or a["gross"]!=b["prior"] or a["positive"]+a["fromZero"]-a["toZero"]!=b["positive"]
                or any(a[k]!=b[k] for k in ("n","comparable",*OPEN))):
            raise ValueError("Unmatched household cohorts")
        for r in (a,b):
            if (r["gross"]!=r["primary"]+r["additional"]+r["pension"]+r["other"]
                    or not 0<=r["external"]<=r["primary"]+r["additional"]
                    or not 0<=r["commonJumps"]<=r["comparable"]<=r["positive"]<=r["n"]
                    or not 0<=r["toZero"]<=r["halves"]<=r["halves"]+r["doubles"]<=r["positive"]
                    or not r["weight"] and r["other"]):
                raise ValueError("Inconsistent transition")
    for s in ALL:
        for c in SCENARIOS:
            if sum(matched[s,c,g][0] for g in GROUPS)>SIZE:
                raise ValueError("Duplicated household")


def grouped(rows):
    check_pairs(rows)
    def rate(r):
        return 100*(r["halves"]+r["doubles"])/r["positive"]
    def aggregate(sub):
        total = {k:sum(r[k] for r in sub) for k in sub[0] if k not in ("seed","case","group","weight","year")}
        total.update(largePct=rate(total),commonPct=100*total["commonJumps"]/total["comparable"],
                     grossChangePct=100*(total["gross"]/total["prior"]-1))
        return total
    output = {}
    for split,seeds in SPLITS.items():
        for case in SCENARIOS:
            for group in GROUPS:
                subset = [r for r in rows if r["case"]==case and r["seed"] in seeds and r["group"]==group]
                for year in (2027,2028):
                    annual = {w:[r for r in subset if r["year"]==year and r["weight"]==w] for w in WEIGHTS}
                    for w,batch in annual.items():
                        key = f"{split}.{case}.{group}.{year}.{w}"
                        deltas = [rate(y)-rate(x) for x,y in zip(annual[0],batch,strict=True)]
                        output[key] = dict(**aggregate(batch),lowerSeeds=sum(d<0 for d in deltas),
                                           minDelta=min(deltas),maxDelta=max(deltas))
    return output


def historical(changes):
    if ([(r["seed"],r["case"],r["weight"]) for r in changes]
            != [(s,c,w) for s in ALL for c in SCENARIOS for w in WEIGHTS]):
        raise ValueError("Incomplete historical input")
    starts = {}
    for r in changes:
        if starts.setdefault((r["case"],r["seed"]),r["opening"])!=r["opening"]:
            raise ValueError("Different opening rates")
    panel = json.loads(PANEL.read_text(encoding="utf-8"))
    results = {}
    for case in SCENARIOS:
        for weight in WEIGHTS:
            take = [r for r in changes if r["case"]==case and r["weight"]==weight and r["seed"] in SEEDS]
            _,stats = transitions(panel,take)
            average = {k:mean(x["control"][k] for x in stats.values()) for k in ("model","flat","trend","adjusted")}
            results[f"{case}.{weight}"] = dict(average=average,metrics=stats)
    return results


def stability(rows):
    expected = [(s,c,w,y) for s in LONG_SEEDS for c in SCENARIOS for w in (0,100) for y in range(2027,2077)]
    if [(r["seed"],r["case"],r["weight"],r["year"]) for r in rows]!=expected:
        raise ValueError("Incomplete 50-year comparison")
    for r in rows:
        if (r["sectorError"] or r["income"]!=r["payroll"]+r["pensions"]+r["continuedOther"]
                or not 0<=r["outsidePay"]<=r["payroll"] or not r["weight"] and r["continuedOther"]):
            raise ValueError("Unmatched funding")
    results = {}
    for c in SCENARIOS:
        for w in (0,100):
            batch = [r for r in rows if r["case"]==c and r["weight"]==w]
            for year in (2027,2028,2036,2051,2076):
                sub = [r for r in batch if r["year"]==year]
                def share(field,base):
                    return mean(100*r[field]/r[base] for r in sub)
                sources = {k:share(k,"income") for k in ("outsidePay","continuedOther","pensions")}
                results[f"{c}.{w}.{year}"] = dict(sources=sources,externalPct=sum(sources.values()),
                    stressedPct=share("stressed","homes"),ownersPct=share("owners","homes"),
                    population=mean(r["population"] for r in sub),employees=mean(r["employees"] for r in sub),
                    debt=mean(r["publicDebt"] for r in sub),defaults=sum(r["stateDefault"] for r in sub))
    return results


def report(folder):
    source = json.loads((folder/"changes.json").read_text(encoding="utf-8"))
    if source["model"]!=model_id():
        raise ValueError("Rebuild transition panel for this model")
    modules = (transition_panel,society_history,income_continuity,society_foundation)
    generators = [Path(m.__file__) for m in modules]+[Path(__file__)]
    return dict(model=source["model"],size=SIZE,longSize=LONG_SIZE,longSeeds=list(LONG_SEEDS),
                seeds={k:list(v) for k,v in SPLITS.items()},weights=list(WEIGHTS),
                conditions={k:asdict(c) for k,c in SCENARIOS.items()},panel=digest(PANEL),
                tools={p.name:digest(p) for p in generators},files={name:digest(folder/name) for name in TABLES},
                results=grouped(read(folder,"transition.csv")),history=historical(source["changes"]),
                long=stability(read(folder,"stability.csv")))


def publish(folder):
    write_json(folder/"transition.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}-plan.json",spec)


def verify(folder):
    current = report(folder)
    if current!=json.loads((folder/"transition.json").read_text(encoding="utf-8")):
        raise ValueError("Stored transition results differ")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}-plan.json").read_text(encoding="utf-8")):
            raise ValueError("Stored income plan differs")
    return current


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"transition")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build_panel(args.out,args.jobs)
        publish(args.out)
    result = verify(args.out)
    for k,r in result["results"].items():
        if "sameWorkers.2027" in k:
            print(k,r["positive"],round(r["largePct"],3))
