"""Reproduce the Colorado residential proposal across independent economies."""
import argparse
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path


from policylab.society.bills import EXAMPLE, analyze
from policylab.society.settings import INITIAL, model_id
from policylab.society.evidence import ownership_history
from policylab.society.families import Families
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS, DEFAULT_YEARS, SAVED, calculate
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.library import write_json
from policylab.state.precision import estimate
from policylab.state.production import MONETARY


VARIANTS = {
    "standard": {}, "lowTakeup": dict(takeup=25), "noBuyer": dict(cooperative=0),
    "creditStress": dict(mortgages=0), "threeYears": dict(phase=3),
    "weak": dict(oversight=10,audit=1), "strong": dict(oversight=90,audit=30),
    "noCrime": dict(citizen=0,official=0),
}


def compare_conditions(run,proposal,reference):
    trials=[]
    for name, changes in VARIANTS.items():
        family = Families(run,conditions=replace(INITIAL,**changes))
        Politics().session(family,proposal,2026,DEFAULTS["channels"],False,False)
        family.year(2027,proposal["rules"])
        r=family.history[1]
        trials.append(dict(seed=run.cfg.seed,variant=name,owners=r["owners"],
            **{k:r[k] for k in ("forced","buyouts","coop","unsold","excess","cooperativeCost","creditDenied",
                    "crimes","corruption","bribes","publicLoss","civilianLoss","illegalNet","removed","restored",
                    "fines","investigated","convicted","auditCost","complianceFines","justiceNet","budget","stressed")}))
        if name=="standard" and any(reference[k]!=v for k,v in trials[-1].items() if k not in ("seed","variant")):
            raise ArithmeticError("Sensitivity reference diverged from the full run")
    return trials


def sample(run,proposal,years,scenarios=None):
    result = calculate(run,proposal,years=years,follow=1,branch=0,
                       channels=DEFAULTS["channels"],details=False)
    paths = {k:v["rows"] for k,v in result["paths"].items()}
    reference,law,vote = (paths[k] for k in ("base","law","voted"))
    if scenarios is not None:
        scenarios.extend(compare_conditions(run,proposal,law[1]))
    row = dict(seed=run.cfg.seed,opening=reference[0]["population"],effective=result["effective"],
               introduced=bool(result["effective"] and result["effective"]<=2026+years),
               first=vote[0]["politics"]["passed"],initialSupport=vote[0]["politics"]["support"],
               forced=law[1]["forced"],buyouts=law[1]["buyouts"],coop=law[1]["coop"],
               ownershipDrift=100*(reference[1]["owners"]/reference[1]["homes"]-reference[0]["owners"]/reference[0]["homes"]),
               unsold=law[1]["unsold"], capital=law[1]["cooperativeCost"],
               ownerGain=law[1]["owners"]-reference[1]["owners"],
               maxError=max(max(abs(r[k]) for k in ("error","mortgageError","firmError","lenderError","budgetError","crimeError","buildingError")) for branch in paths.values() for r in branch[1:]))
    for k in ("owners","corporate","mortgages","debt","investment","gini","median","budget","population","stressed","opinion","campaign","lobby"):
        row["law_"+k] = law[-1][k]-reference[-1][k]
        row["voted_"+k] = vote[-1][k]-reference[-1][k]
    return row


def study():
    SAVED.mkdir(exist_ok=True,parents=True)
    bill = analyze(EXAMPLE)
    cfg = Experiment(start=1,**MONETARY)
    sample_rows,scenarios = [],[]
    model=model_id()
    for seed in range(42,62):
        row = sample(simulate(Experiment(start=1,seed=seed,**MONETARY),baseline_only=True),bill,DEFAULT_YEARS,scenarios)
        sample_rows.append(row)
        print("Population",seed,"transfers",row["forced"],"effective",row["effective"],flush=True)
    metrics = ["forced","buyouts","coop","ownerGain","capital","unsold",*[k for k in sample_rows[0] if k.startswith(("law_","voted_"))]]
    intervals = {str(c):{k:estimate([v[k] for v in sample_rows],1-c/100) for k in metrics} for c in (90,95,99)}
    means = {}
    for name, params in VARIANTS.items():
        subset=[r for r in scenarios if r["variant"]==name]
        means[name]=dict(settings=params,averages={k:sum(r[k] for r in subset)/len(subset)
                         for k in subset[0] if k not in ("seed","variant")})
    if model_id()!=model:
        raise RuntimeError("The simulation changed during the study. Rebuild before publishing.")
    with (SAVED/"conditions.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,list(scenarios[0]))
        writer.writeheader()
        writer.writerows(scenarios)
    out = dict(model=model,conditions=asdict(INITIAL),sensitivity=means,history=ownership_history(sample_rows),years=DEFAULT_YEARS,config=asdict(cfg),rules=bill["rules"],count=len(sample_rows),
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
    parser.add_argument("--conditions",type=json.loads,default={},help="JSON initial conditions")
    args = parser.parse_args()
    if args.text is None:
        study()
    else:
        from policylab.society.service import experiment
        proposal = analyze(args.text)
        if proposal["ready"]:
            run = simulate(Experiment(args.households,args.seed,start=1,**MONETARY),baseline_only=True)
            out = experiment(run,dict(text=args.text,years=args.years,conditions=args.conditions))
        else:
            out = {"proposal":proposal}
        if args.out:
            write_json(args.out,out)
        else:
            print(json.dumps(out,ensure_ascii=True))
