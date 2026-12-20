"""Reproduce the Colorado residential proposal across independent economies."""
import argparse
import csv
from dataclasses import asdict, replace
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path


from policylab.society.agenda import AMENDMENTS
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


LONG = {
    "standard": {}, "ownOnly": dict(peers=0), "noLearning": dict(learning=0,peers=0),
    "downturn": dict(exports=65,imports=150), "noLand": dict(land=0),
    "noCredit": dict(creditSupply=0),
    "noDeals": dict(payrollRisk=0,contractRisk=0),
    "records": dict(crosscheck=90),
    "recordsFunded": dict(crosscheck=90,audit=30),
    "legislature": dict(agenda=1),
}


def compare_paths(run,proposal,reference):
    """Twenty years without the proposal. Each variation starts from December 2026."""
    for name, changes in LONG.items():
        rows = reference
        if changes:
            f = Families(run,conditions=replace(INITIAL,**changes))
            authority = Politics()
            for year in range(2026,2027+DEFAULT_YEARS):
                if year>2026:
                    f.year(year,authority.laws(year))
                f.history[-1]["politics"] = authority.session(f,proposal,year,DEFAULTS["channels"],False,False)
            rows = f.history
        last = rows[-1]
        sessions = [r["politics"] for r in rows[:-1]]
        enacted = [s["initiative"] for s in sessions if s["initiative"] and s["initiative"]["enacted"]]
        yield dict(seed=run.cfg.seed,variant=name,
            enacted=len(enacted), sessionsWithLaw=sum(bool(r["politics"]["current"]) for r in rows),
            **{"enacted_"+k:sum(b["key"]==k for b in enacted) for k in AMENDMENTS},
            **{k:last[k] for k in ("employees","domesticJobs","plantsOpen","stressed","median","budget","owners","price","topInvestor")},
            **{k:sum(r[k] for r in rows[1:]) for k in ("newFirms","plantClosures","sectorOutput","built","deferred",
                "arrived","leftState","divorces","sharedEstates","supportPaid","careCost",
                "learnedChoices","peerChoices","retrained","ventureCash","productionCredit","businessDefaults","recovered","payrollCases","undeclaredPay","payrollTax",
                "payrollBack","kickbacks","kickbackCash","kickbackBack","favoredOrders","blockedOrders","orders",
                "newBans","extraSignals","linkedProved","repeatDeals","investigated","convicted","auditCost",
                "illegalNet","crimeError","justiceNet")},
            error=max(abs(r["sectorError"]) for r in rows[1:]))


def compare_conditions(run,proposal,reference):
    trials=[]
    for name, changes in VARIANTS.items():
        family = Families(run,conditions=replace(INITIAL,**changes))
        Politics().session(family,proposal,2026,DEFAULTS["channels"],False,False)
        family.year(2027,proposal["rules"])
        r=family.history[1]
        trials.append(dict(seed=run.cfg.seed,variant=name,owners=r["owners"],
            **{k:r[k] for k in ("forced","buyouts","coop","unsold","excess","cooperativeCost","creditDenied",
                    "crimes","corruption","bribes","kickbacks","kickbackCash","kickbackBack","undeclaredPay",
                    "payrollCases","payrollTax","payrollBack","linkedProved","extraSignals","publicLoss","civilianLoss","illegalNet","removed","restored",
                    "fines","investigated","convicted","auditCost","complianceFines","justiceNet","budget","stressed")}))
        if name=="standard" and any(reference[k]!=v for k,v in trials[-1].items() if k not in ("seed","variant")):
            raise ArithmeticError("Sensitivity reference diverged from the full run")
    return trials


def sample(run,proposal,years,scenarios=None,paths_out=None):
    result = calculate(run,proposal,years=years,follow=1,branch=0,
                       channels=DEFAULTS["channels"],details=False)
    paths = {k:v["rows"] for k,v in result["paths"].items()}
    reference,law,vote = (paths[k] for k in ("base","law","voted"))
    absent = paths["absent"]
    if scenarios is not None:
        scenarios.extend(compare_conditions(run,proposal,law[1]))
    if paths_out is not None:
        paths_out.extend(compare_paths(run,proposal,reference))
    row = dict(seed=run.cfg.seed,opening=reference[0]["population"],effective=result["effective"],
               introduced=bool(result["effective"] and result["effective"]<=2026+years),
               first=vote[0]["politics"]["passed"],initialSupport=vote[0]["politics"]["support"],
               forced=law[1]["forced"],buyouts=law[1]["buyouts"],coop=law[1]["coop"],
               ownershipDrift=100*(reference[1]["owners"]/reference[1]["homes"]-reference[0]["owners"]/reference[0]["homes"]),
               unsold=law[1]["unsold"], capital=law[1]["cooperativeCost"],
               ownerGain=law[1]["owners"]-reference[1]["owners"],
               maxError=max(max(abs(r[k]) for k in ("error","mortgageError","firmError","lenderError","budgetError","crimeError","buildingError","sectorError","industrialError")) for branch in paths.values() for r in branch[1:]))
    for k in ("owners","corporate","mortgages","debt","investment","gini","median","budget","population","stressed","opinion","campaign","lobby","employees","plantsOpen","domesticJobs","sectorOutput","publicDebt","crimes","evasion","corruption","kickbacks","undeclaredPay","favoredOrders"):
        row["law_"+k] = law[-1][k]-reference[-1][k]
        row["voted_"+k] = vote[-1][k]-reference[-1][k]
        if k!="opinion":
            row["discussion_"+k] = reference[-1][k]-absent[-1][k]
            row["process_"+k] = vote[-1][k]-absent[-1][k]
    return row


def population(seed):
    scenarios,paths = [],[]
    run = simulate(Experiment(start=1,seed=seed,**MONETARY),baseline_only=True)
    row = sample(run,analyze(EXAMPLE),DEFAULT_YEARS,scenarios,paths)
    return row,scenarios,paths


def study(jobs=1):
    SAVED.mkdir(exist_ok=True,parents=True)
    bill = analyze(EXAMPLE)
    cfg = Experiment(start=1,**MONETARY)
    sample_rows,scenarios,paths = [],[],[]
    model=model_id()
    def collect(results):
        for row,variants,details in results:
            sample_rows.append(row)
            scenarios.extend(variants)
            paths.extend(details)
            print("Population",row["seed"],"transfers",row["forced"],"effective",row["effective"],flush=True)
    if jobs>1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            collect(pool.map(population,range(42,62)))
    else:
        collect(map(population,range(42,62)))
    metrics = ["forced","buyouts","coop","ownerGain","capital","unsold",*[k for k in sample_rows[0] if k.startswith(("law_","voted_","discussion_","process_"))]]
    intervals = {str(c):{k:estimate([v[k] for v in sample_rows],1-c/100) for k in metrics} for c in (90,95,99)}
    means = {}
    for name, params in VARIANTS.items():
        subset=[r for r in scenarios if r["variant"]==name]
        means[name]=dict(settings=params,averages={k:sum(r[k] for r in subset)/len(subset)
                         for k in subset[0] if k not in ("seed","variant")})
    long_runs = {}
    for name, params in LONG.items():
        subset=[r for r in paths if r["variant"]==name]
        long_runs[name]=dict(settings=params,averages={k:sum(r[k] for r in subset)/len(subset)
                             for k in subset[0] if k not in ("seed","variant")})
    if model_id()!=model:
        raise RuntimeError("The simulation changed during the study. Rebuild before publishing.")
    with (SAVED/"conditions.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,list(scenarios[0]))
        writer.writeheader()
        writer.writerows(scenarios)
    with (SAVED/"behavior.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,list(paths[0]))
        writer.writeheader()
        writer.writerows(paths)
    out = dict(model=model,longRuns=long_runs,conditions=asdict(INITIAL),sensitivity=means,history=ownership_history(sample_rows),years=DEFAULT_YEARS,config=asdict(cfg),rules=bill["rules"],count=len(sample_rows),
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--text")
    mode.add_argument("--law",type=Path,help="Structured annual law in JSON")
    parser.add_argument("--out",type=Path)
    parser.add_argument("--years",type=int,default=DEFAULT_YEARS)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--households",type=int,default=10000)
    parser.add_argument("--conditions",type=json.loads,default={},help="JSON initial conditions")
    parser.add_argument("--jobs",type=int,default=1,help="Workers for matched reference populations")
    args = parser.parse_args()
    if args.text is None and args.law is None:
        study(args.jobs)
    else:
        from policylab.society.service import experiment
        draft = (dict(law=json.loads(args.law.read_text(encoding="utf-8-sig"))) if args.law
                 else dict(text=args.text))
        run = simulate(Experiment(args.households,args.seed,start=1,**MONETARY),baseline_only=True)
        out = experiment(run,dict(**draft,years=args.years,conditions=args.conditions))
        if args.out:
            write_json(args.out,out)
        else:
            print(json.dumps(out,ensure_ascii=True))
