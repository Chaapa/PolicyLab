"""Local command line, durable paired journals and sensitivity runs."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import time

import pandas as pd

from ..experiments import measure
from .agents import Experiment
from .analysis import measures, summarize, trace
from .beneficiaries import distribution
from .periods import budgets
from .horizon import Horizon
from .engine import simulate
from .library import ROOT, digest, write_json
from .regions import ACTIVE, select
from .policy import BASE, PACKAGES, RULES
from .talents import SETTINGS
from .industry import CONTROLS

DEFAULT = ROOT / "runs" / "colorado"


def flat_tables(summary):
    rows = []
    for group in summary["groups"]:
        record = {k: group[k] for k in ("field", "group", "n")}
        for key in ("margin", "disposable", "employed", "missed", "debt", "temp", "equity"):
            rows.append(dict(**record, outcome=key, **{k: v for k, v in group[key].items() if k != "material"}))
    return pd.DataFrame(rows)


def resident_tables(summary):
    return pd.DataFrame([dict(dimension=key, **row)
                         for key, rows in summary["society"]["groups"].items() for row in rows])


def save(cfg, policy, output=DEFAULT, program='', years=1):
    t = time.perf_counter()
    output.mkdir(parents=True, exist_ok=True)
    paired = simulate(cfg, policy,program=program)
    result = summarize(paired)
    write_json(output / "horizon.json", Horizon(paired).through(years))
    write_json(output / "summary.json", result)
    flat_tables(result).to_csv(output / "groups.csv", index=False)
    resident_tables(result).to_csv(output / "residents.csv", index=False)
    paired.people.to_parquet(output / "synthetic_households.parquet", index=False)
    paired.residents.to_parquet(output / "synthetic_residents.parquet", index=False)
    claims = distribution(paired, budgets(paired.base, cfg.start, 12),
                          budgets(paired.law, cfg.start, 12), cfg.start, 12)
    write_json(output / "beneficiaries.json", claims)
    pd.DataFrame([dict(dimension=key, group=row["label"], homes=row["homes"],
                       residents=row["residents"], rental_units=row["units"], scenario=side, **path)
                  for key, rows in claims["groups"].items() for row in rows
                  for side, path in zip(("baseline","proposal"), row["paths"])]
                 ).to_csv(output / "beneficiaries.csv", index=False)
    for name, branch in [("baseline", paired.base), ("bill", paired.law)]:
        if branch.personal is not None:
            branch.personal.to_parquet(output / f"{name}_personal.parquet", compression="zstd", index=False)
        for field in ("households", "firms", "landlords"):
            getattr(branch, field).to_parquet(output / f"{name}_{field}.parquet",
                                              compression="zstd", index=False)
        branch.ledger.to_csv(output / f"{name}_ledger.csv", index=False)
        measures(branch, cfg.start).to_parquet(output / f"{name}_outcomes.parquet")
    write_json(output / "examples.json", {label: trace(paired, hid) for label, hid in result["examples"].items()})
    files = [*sorted(Path(__file__).parent.glob("*.py")), ACTIVE.people/"cells.csv", ACTIVE.laws/"statutes.json",
             ACTIVE.people/"acs.json", ACTIVE.people/"person-model.json", ACTIVE.people/"evidence.json",
             ACTIVE.people/"gender.json", ACTIVE.people/"history"/"rent-check.json",
             ACTIVE.laws/"session-2025.json", ACTIVE.laws.parent/"region.json",
             Path(__file__).parents[1]/"population.py"]
    manifest = dict(status="Synthetic agents, survey-informed inputs, simplified statutory channels", years=years,
                    currency="USD cents unless field explicitly names another unit",
                    region=ACTIVE.code, program=paired.program, config=asdict(cfg), baseline=asdict(BASE), bill=asdict(policy),
                    sources={k: asdict(r) for k, r in RULES.items()},
                    hashes={str(p.relative_to(ROOT)): digest(p) for p in files})
    write_json(output / "manifest.json", manifest)
    info = dict(seconds=round(time.perf_counter()-t, 3), peak_rss_mib=round(measure()/2**20, 1))
    write_json(output / "performance.json", info)
    print("Paired households", cfg.households, "· won / lost / equal", *(result["groups"][0]["margin"][k]
          for k in ("won", "lost", "tied")), "· maximum residual", result["max_error"], info, flush=True)
    return result


def compare_packages(cfg, output):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, changes in PACKAGES.items():
        s = summarize(simulate(cfg, BASE.amend(changes)))
        base, law = s["baseline_totals"], s["policy_totals"]
        by = {g["group"]: g for g in s["groups"]}
        win = by["All households"]["margin"]
        if "Renter" not in by or "Under $35k" not in by:
            raise ValueError("The menu needs a larger population with renters and low-income households")
        row = dict(name=name, won=win["won"], lost=win["lost"], tied=win["tied"],
                   household=win["change"]/100, renters=by["Renter"]["margin"]["change"]/100,
                   low_income=by["Under $35k"]["margin"]["change"]/100,
                   landlords=(law["landlords"]-base["landlords"])/100,
                   companies=(law["companies"]-base["companies"])/100,
                   treasury=(law["treasury"]-base["treasury"])/100,
                   workers=(law["payroll"]-base["payroll"])/100,
                   benefit=law["benefits"]/100, public=law["treasury"]/100,
                   residents_won=s["society"]["all"]["won"], residents_lost=s["society"]["all"]["lost"],
                   jobs=law["jobs"]-base["jobs"], short=law["short"]-base["short"])
        rows.append(row)
        print(name, row["won"], row["lost"], flush=True)
    write_json(output / "menu.json", dict(config=asdict(cfg), values=rows, packages=PACKAGES))
    pd.DataFrame(rows).to_csv(output / "menu.csv", index=False)


def repeat(cfg, policy, count, output, program=''):
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(count):
        setting = replace(cfg, seed=cfg.seed+i)
        s = summarize(simulate(setting, policy,program=program))
        a, b = s["baseline_totals"], s["policy_totals"]
        group = s["groups"][0]["margin"]
        rows.append(dict(seed=setting.seed, won=group["won"], lost=group["lost"], tied=group["tied"],
                         avg_usd=group["change"]/100, jobs=b["jobs"]-a["jobs"],
                         temporary=b["temporary"]-a["temporary"], short=b["short"]-a["short"],
                         firms=b["firms"]-a["firms"], max_error=s["max_error"]))
        if (i+1) % 5 == 0:
            print("Paired runs completed", i+1, flush=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(output / "seeds.csv", index=False)
    stats = frame.drop(columns=["seed"]).agg(["mean", "std", "sem", "min", "max"])
    write_json(output / "uncertainty.json", dict(config=asdict(cfg), program=program, bill=asdict(policy),
               seeds=count, measures=stats.to_dict(), scope="Monte Carlo variability only"))
    print(stats.to_string())


def main(args=None):
    cli = argparse.ArgumentParser(prog="python -m policylab state")
    cli.add_argument("--region", default=ACTIVE.code)
    cli.add_argument("--package", choices=PACKAGES, default="Workers and tenants")
    cli.add_argument("--bill", type=Path, help="Local JSON object of instrument names and values")
    cli.add_argument("--households", type=int, default=10_000)
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--start", type=int, default=4)
    cli.add_argument("--job-supply", type=int, default=100)
    cli.add_argument("--rental-supply", type=int, default=105)
    cli.add_argument("--units-per-owner", type=int, default=12)
    cli.add_argument("--upkeep", type=int, default=42)
    cli.add_argument("--out", type=Path, default=DEFAULT)
    cli.add_argument("--hiring-model",type=int,choices=(0,1,2),default=0)
    cli.add_argument("--shop-model",type=int,choices=(0,1,2),default=0)
    cli.add_argument("--lease-model",type=int,choices=(0,1,2),default=0)
    cli.add_argument("--behavior-model", type=int, choices=(0,1), default=0)
    cli.add_argument("--ownership-model", type=int, choices=(0,1,2), default=0)
    cli.add_argument("--payout", type=int, default=0)
    for key, (low, high) in (SETTINGS | CONTROLS).items():
        cli.add_argument("--"+key.replace("_","-"), type=int, default=getattr(Experiment,key),
                         metavar=f"{low}..{high}")
    cli.add_argument("--program", type=Path, help="Monthly formula file. Uses baseline unless paired with --bill.")
    cli.add_argument("--menu", action="store_true")
    cli.add_argument("--seeds", type=int, default=1)
    cli.add_argument("--years", type=int, choices=range(1,51), default=1, metavar="1..50")
    args = cli.parse_args(args)
    select(args.region)
    program = args.program.read_text(encoding="utf-8-sig") if args.program else ""
    changes = json.loads(args.bill.read_text(encoding="utf-8-sig")) if args.bill else ({} if args.program else PACKAGES[args.package])
    if isinstance(changes,dict) and "changes" in changes:
        from .desk import prepare
        proposal=prepare(changes)
        changes,program,args.start=proposal["changes"],proposal["program"],proposal["start"]
    cfg = Experiment(args.households, args.seed, args.start, args.job_supply, args.rental_supply,
                     args.units_per_owner, args.upkeep, args.hiring_model,args.shop_model,args.lease_model,
                     args.behavior_model, args.ownership_model, args.payout,
                     **{key: getattr(args,key) for key in (SETTINGS | CONTROLS)})
    policy = BASE.amend(changes)
    save(cfg, policy, args.out, program, args.years)
    if args.menu:
        compare_packages(cfg, args.out)
    if args.seeds > 1:
        repeat(cfg, policy, args.seeds, args.out, program)


if __name__ == "__main__":
    main()
