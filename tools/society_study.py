"""Reproduce the Colorado residential proposal across independent economies."""
import argparse
import csv
from dataclasses import asdict
import json
from pathlib import Path


from policylab.society.bills import EXAMPLE, analyze
from policylab.society.service import DEFAULTS, DEFAULT_YEARS, SAVED, calculate
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.library import write_json
from policylab.state.precision import estimate
from policylab.state.production import MONETARY


def sample(run,proposal,years):
    result = calculate(run,proposal,years=years,follow=1,branch=0,
                       channels=DEFAULTS["channels"],details=False)
    paths = {k:v["rows"] for k,v in result["paths"].items()}
    reference,law,vote = (paths[k] for k in ("base","law","voted"))
    row = dict(seed=run.cfg.seed,opening=reference[0]["population"],effective=result["effective"],
               introduced=bool(result["effective"] and result["effective"]<=2026+years),
               first=vote[0]["politics"]["passed"],initialSupport=vote[0]["politics"]["support"],
               forced=law[1]["forced"],buyouts=law[1]["buyouts"],coop=law[1]["coop"],
               ownerGain=law[1]["owners"]-reference[1]["owners"],
               maxError=max(max(abs(r["error"]),abs(r["mortgageError"])) for branch in paths.values() for r in branch[1:]))
    for k in ("owners","corporate","mortgages","debt","investment","gini","median","budget","population","stressed","opinion","campaign","lobby"):
        row["law_"+k] = law[-1][k]-reference[-1][k]
        row["voted_"+k] = vote[-1][k]-reference[-1][k]
    return row


def study():
    SAVED.mkdir(exist_ok=True,parents=True)
    bill = analyze(EXAMPLE)
    cfg = Experiment(start=1,**MONETARY)
    sample_rows = []
    for seed in range(42,62):
        row = sample(simulate(Experiment(start=1,seed=seed,**MONETARY),baseline_only=True),bill,DEFAULT_YEARS)
        sample_rows.append(row)
        print("Population",seed,"transfers",row["forced"],"effective",row["effective"],flush=True)
    metrics = ["forced","buyouts","coop","ownerGain",*[k for k in sample_rows[0] if k.startswith(("law_","voted_"))]]
    intervals = {str(c):{k:estimate([v[k] for v in sample_rows],1-c/100) for k in metrics} for c in (90,95,99)}
    out = dict(years=DEFAULT_YEARS,config=asdict(cfg),rules=bill["rules"],count=len(sample_rows),
               first=sum(r["first"] for r in sample_rows),adopted=sum(r["introduced"] for r in sample_rows),
               intervals=intervals,rows=sample_rows)
    with (SAVED/"seeds.csv").open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file,list(sample_rows[0]))
        writer.writeheader()
        writer.writerows(sample_rows)
    write_json(SAVED/"comparison.json",out)
    print("In effect by",2026+DEFAULT_YEARS,out["adopted"],"of",len(sample_rows))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--years",type=int,default=DEFAULT_YEARS)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--households",type=int,default=10000)
    args = parser.parse_args()
    if args.text is None:
        study()
    else:
        from policylab.society.service import experiment
        proposal = analyze(args.text)
        if proposal["ready"]:
            run = simulate(Experiment(args.households,args.seed,start=1,**MONETARY),baseline_only=True)
            out = experiment(run,dict(text=args.text,years=args.years))
        else:
            out = {"proposal":proposal}
        if args.out:
            write_json(args.out,out)
        else:
            print(json.dumps(out,ensure_ascii=True))
