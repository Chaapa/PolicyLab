"""Reproduce the Colorado sample-size comparison and the before/after skill experiment."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
import csv
import argparse

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.library import write_json
from policylab.state.policy import BASE, PACKAGES
from policylab.state.precision import OPENING, SIZES, REPEATS, LEVELS, snapshot, evaluate

DEST = Path(__file__).resolve().parents[1] / "runs" / "scale"
CONFIG = Experiment(**OPENING)
BILL = BASE.amend(PACKAGES["Workers and tenants"])


def measure_world(pair):
    size, seed, economy = pair
    run = simulate(replace(CONFIG, households=size, seed=seed, economy_model=economy), BILL)
    return snapshot(run)


def training(cfg):
    run = simulate(cfg, baseline_only=True)
    p, e = run.residents, run.base.personal
    gain = (p.initial_craft-p.prior_craft)+(p.initial_team-p.prior_team)
    return dict(years=cfg.training_years, habit_strength=cfg.habit_strength, seed=cfg.seed,
                residents=len(p), prior_mean=float((p.prior_craft+p.prior_team).mean()/2),
                opening_mean=float((p.initial_craft+p.initial_team).mean()/2),
                mean_points_before=float(gain.mean()), mean_points_2026=float(e.gain.sum()/len(p)),
                available=int(e.available.sum()), explored=int(e.practice.sum()),
                learned=int(e.learned.sum()), ledger_error=int(run.base.ledger.residual.abs().max()))


def main(validation=False, economy=False, cycles=False):
    mode = 2 if cycles else int(economy)
    dest = DEST.with_name(("scale","economy","cycles")[mode])
    dest.mkdir(parents=True, exist_ok=True)
    sizes = (5000,10000,15000) if validation else SIZES
    config = replace(CONFIG,seed=142,households=15000) if validation else CONFIG
    config = replace(config,economy_model=mode)
    pairs = [(size, config.seed+i,mode) for i in range(REPEATS) for size in sizes]
    rows = []
    with ProcessPoolExecutor(max_workers=3) as pool:
        for i, row in enumerate(pool.map(measure_world,pairs),1):
            rows.append(row)
            if i%8 == 0:
                print(i, "of",len(pairs),"paired economies",flush=True)
        profiles = [] if validation or mode else list(pool.map(training,[replace(CONFIG,training_years=0),
                    replace(CONFIG,habit_strength=0), CONFIG, replace(CONFIG,habit_strength=100)]))
    prefix = "validation-" if validation else ""
    write_json(dest/(prefix+"panels.json"),dict(config=asdict(config),bill=asdict(BILL),program="",rows=rows))
    write_json(dest/(prefix+"estimates.json"),{str(c):evaluate(rows,config.households,c) for c in LEVELS})
    for name, items in [("training",profiles),(prefix+"panels",[
            dict(seed=r["seed"], homes=r["homes"], residents=r["residents"], workers=r["workers"],
                 **r["design"], **{side+"_"+k:v for side in ("base","proposal") for k,v in r[side].items()},
                 ledger_error_cents=r["error"]) for r in rows])]:
        if not items:
            continue
        with (dest/(name+".csv")).open("w",encoding="utf-8",newline="") as stream:
            writer = csv.DictWriter(stream,fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)
    print(dest,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation",action="store_true",help="Use independent seeds 142–161 and a larger reference")
    parser.add_argument("--economy",action="store_true",help="Include production, trading and credit")
    parser.add_argument("--cycles",action="store_true",help="Include startups and competing banks")
    args = parser.parse_args()
    main(args.validation, args.economy, args.cycles)
