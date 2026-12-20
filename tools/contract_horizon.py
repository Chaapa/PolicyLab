"""Fifty-year checks for each change to the annual income handoff."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import replace
import json
from pathlib import Path
from statistics import mean

from policylab.society.service import SAVED
from policylab.society.settings import model_id
from policylab.state.library import ROOT, digest, write_json
from tools.society_contracts import FRESH, STEPS, SCENARIOS
from tools.society_families import opening
from tools.society_foundation import absent
from tools.transition_panel import LONG_SEEDS, LONG_SIZE, ANNUAL

SAMPLES = {"replication":LONG_SEEDS,"fresh":FRESH[:5]}
SEEDS = (*LONG_SEEDS,*FRESH[:5])
YEARS = range(2027,2077)
ARCHIVE = ROOT/"docs/review-0.31/stability.csv"


def sample(seed):
    run = opening(LONG_SIZE,seed)
    data = []
    for case,base in SCENARIOS.items():
        for step in STEPS:
            if step!=3 or base.timeHours:
                cfg = replace(base,incomeLink=100,incomeCycle=step)
                years = absent(run,cfg)[1:]
            for r in years:
                data.append(dict(seed=seed,case=case,step=step,**{k:int(r[k]) for k in ANNUAL},
                                 careHours=r["careUsed"],workHours=r["workHours"],unmet=r["timeShort"]))
    return data


def read(path):
    with path.open(encoding="utf-8",newline="") as file:
        return [{k:v if k=="case" else int(v) for k,v in r.items()} for r in csv.DictReader(file)]


def report(folder):
    path = folder/"horizon.csv"
    rows = read(path)
    expected = [(s,c,k,y) for s in SEEDS for c in SCENARIOS for k in STEPS for y in YEARS]
    if [(r["seed"],r["case"],r["step"],r["year"]) for r in rows]!=expected:
        raise ValueError("Incomplete annual handoff checks")
    for step,reference in ((0,ARCHIVE),(3,folder/"stability.csv")):
        old = [r for r in read(reference) if r["weight"]==100]
        replay = [r for r in rows if r["step"]==step and r["seed"] in LONG_SEEDS]
        for a,b in zip(old,replay,strict=True):
            if any(a[k]!=b[k] for k in ("seed","case",*ANNUAL)):
                raise ValueError("Inconsistent historical trajectory")
    for r in rows:
        if (r["sectorError"] or r["income"]!=r["payroll"]+r["pensions"]+r["continuedOther"]
                or not 0<=r["outsidePay"]<=r["payroll"] or not 0<=r["stressed"]<=r["homes"]):
            raise ValueError("Inconsistent income or household counts")
    results = {}
    for split,seeds in SAMPLES.items():
        for case in SCENARIOS:
            for step in STEPS:
                sub = [r for r in rows if r["step"]==step and r["case"]==case and r["seed"] in seeds]
                def metrics(group):
                    def pct(field):
                        return mean(100*r[field]/r["homes"] for r in group)
                    return dict(stressedPct=pct("stressed"),ownersPct=pct("owners"),
                                outsidePct=mean(100*(r["outsidePay"]+r["pensions"]+r["continuedOther"])/r["income"]
                                                for r in group),
                                population=mean(r["population"] for r in group),
                                jobs=mean(r["employees"] for r in group),unmet=mean(r["unmet"] for r in group))
                results[f"{split}.{case}.{step}"] = dict(average=metrics(sub),
                    final=metrics([r for r in sub if r["year"]==2076]),
                    lastDecade=metrics([r for r in sub if r["year"]>=2067]))
    return dict(model=model_id(),csv=digest(path),generator=digest(Path(__file__)),archive=digest(ARCHIVE),
                samples={k:list(v) for k,v in SAMPLES.items()},size=LONG_SIZE,results=results)


def verify(folder):
    current = report(folder)
    if current!=json.loads((folder/"horizon.json").read_text(encoding="utf-8")):
        raise ValueError("Rebuild horizon check")
    return current


def build(folder,jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample,SEEDS):
            print("Fifty years",batch[0]["seed"],flush=True)
            rows.extend(batch)
    if model_id()!=signature:
        raise ValueError("Model changed during simulation")
    with (folder/"horizon.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"horizon.json",report(folder))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"transition")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,round(r["average"]["stressedPct"],2),round(r["final"]["stressedPct"],2))
