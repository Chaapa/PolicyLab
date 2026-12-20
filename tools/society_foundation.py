"""Paired spending and home-buying experiments for the 0.30 review."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path
from statistics import mean

from policylab.society.audit import review
from policylab.society.families import Families
from policylab.society.law import compile_law
from policylab.society.politics import Politics
from policylab.society.service import calculate, DEFAULTS, SAVED
from policylab.society.settings import Conditions, FOUNDATION, model_id
from policylab.state.library import digest, write_json
from tools.society_families import opening
from tools.society_recovery import BILL, CASES, SIZE, SEEDS

CRISIS = Conditions(**CASES["scaled"])
SPENDING = {
    "residual": CRISIS,
    "proportional": replace(CRISIS, spendingPriority=1),
    "protected": replace(CRISIS, spendingPriority=2),
    "queue": replace(CRISIS, spendingPriority=2, caseYears=3),
}
HOUSING = {
    "annual": Conditions(),
    "bonus": Conditions(planning=2),
    "flat": Conditions(planning=2, purchaseMode=1),
    "payments": Conditions(planning=2, purchaseMode=2),
    "combined": FOUNDATION,
}
FLOWS = ("aid", "aidDenied", "auditCost", "casesReported", "investigated", "lateInvestigated",
         "convicted", "lateConvicted", "lateRestored", "expiredCases", "unavailableCases",
         "purchases", "purchaseApplicants", "creditDenied", "stateDefault")
STOCKS = ("pendingCases", "budget", "homes", "owners", "stressed", "population", "banksClosed")


def absent(run, cfg):
    """Run only the no-proposal world, retaining elections and legislative initiative."""
    family, assembly = Families(run, conditions=cfg), Politics()
    for year in range(2026, 2077):
        if year > 2026:
            family.year(year, assembly.laws(year))
        row = family.history[-1]
        row["active"] = False
        vote = assembly.session(family, None, year, DEFAULTS["channels"], False, False,
                                formal=False, applied={})
        vote.update(vote=False, execution=[])
        row["politics"] = vote
    review(family.history, run.layout)
    return family.history


def sample(seed):
    run = opening(SIZE, seed)
    bill = compile_law(BILL, run.layout)
    output = []
    for path, group in (("law", SPENDING), ("absent", HOUSING)):
        for name, cfg in group.items():
            if path == "law":
                result = calculate(run, bill, years=10, follow=1, branch=0, channels=DEFAULTS["channels"],
                                   details=False, conditions=cfg)
                rows = result["paths"][path]["rows"]
            else:
                rows = absent(run, cfg)
            for row in rows[1:]:
                output.append(dict(seed=seed, path=path, case=name, year=row["year"],
                                   **{k: row[k] for k in FLOWS + STOCKS},
                                   warnings="|".join(row["warnings"])))
    return output


def summary(rows):
    results = {}
    for case in (*SPENDING, *HOUSING):
        panel = [r for r in rows if r["case"] == case]
        end = 2036 if case in SPENDING else 2076
        if [(r["seed"], r["year"]) for r in panel] != [(s,y) for s in SEEDS for y in range(2027,end+1)]:
            raise ValueError(f"Incomplete panel for {case}")
        last = [r for r in panel if r["year"] == end]
        flows = {k:sum(r[k] for r in panel) for k in FLOWS}
        checked = flows["investigated"] + flows["lateInvestigated"]
        closed = flows["expiredCases"] + flows["unavailableCases"]
        waiting = sum(r["pendingCases"] for r in last)
        if flows["casesReported"] != checked + closed + waiting or flows["auditCost"] != 1500*checked:
            raise ValueError(f"Unmatched applications or costs in {case}")
        results[case] = dict(end=end, totals=flows, checked=checked, waiting=waiting,
                             yearsWithoutChecks=sum("noInvestigations" in r["warnings"] for r in panel),
                             meanOwnerPct=mean(100*r["owners"]/r["homes"] for r in last),
                             meanStressedPct=mean(100*r["stressed"]/r["homes"] for r in last))
    return results


def verify(folder=SAVED):
    report = json.loads((folder/"foundation.json").read_text(encoding="utf-8"))
    csv_path = folder/"foundation.csv"
    with csv_path.open(encoding="utf-8") as file:
        rows = [{k:v if k in ("case","path","warnings") else int(v) for k,v in row.items()}
                for row in csv.DictReader(file)]
    if (report["model"] != model_id() or report["generator"] != digest(Path(__file__))
            or report["csv"] != digest(csv_path) or report["results"] != summary(rows)
            or report["conditions"] != {k:asdict(c) for k,c in (SPENDING | HOUSING).items()}
            or report["bill"] != BILL or report["seeds"] != list(SEEDS) or report["size"] != SIZE
            or len(rows) != len(SEEDS)*(10*len(SPENDING)+50*len(HOUSING))
            or any(r["path"] != ("law" if r["case"] in SPENDING else "absent") for r in rows)):
        raise ValueError("Rebuild the 0.30 reference comparison")
    return report["results"]


def build(folder, jobs):
    signature = model_id()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample, SEEDS):
            print("Matched population", batch[0]["seed"], flush=True)
            rows.extend(batch)
    results = summary(rows)
    if signature != model_id():
        raise ValueError("Model changed during simulation")
    folder.mkdir(exist_ok=True, parents=True)
    csv_path = folder/"foundation.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"foundation.json", dict(model=signature, generator=digest(Path(__file__)),
               csv=digest(csv_path), bill=BILL, size=SIZE, seeds=list(SEEDS),
               conditions={k:asdict(c) for k,c in (SPENDING | HOUSING).items()}, results=results))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=SAVED)
    cli.add_argument("--jobs", type=int, default=2)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out, args.jobs)
    for case, record in verify(args.out).items():
        print(case, record["checked"], round(record["meanOwnerPct"], 2))
