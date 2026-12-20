"""Paired current-law stress tests. Each row represents an economy with the same seed."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.production import ECONOMY, EXPERIMENTS, MONETARY, SCENARIOS
from policylab.state.precision import estimate
from policylab.state.library import write_json

DEST = Path(__file__).resolve().parents[1]/"runs"/"economy"


def trial(seed, cycles=False):
    cfg = Experiment(seed=seed, start=1, **(MONETARY if cycles else ECONOMY))
    scenarios = SCENARIOS if cycles else EXPERIMENTS
    reference = simulate(cfg,baseline_only=True)
    records, monthly = [], []
    for name,change in [("Current orders",{}),*scenarios.items()]:
        run = simulate(replace(cfg,**change),baseline_only=True) if change else reference
        assert run.residents.equals(reference.residents)
        led = run.base.ledger
        assert led.iloc[:3].equals(reference.base.ledger.iloc[:3])
        if seed==42:
            monthly.extend(dict(scenario=name,**row) for row in led.to_dict("records"))
        records.append(dict(seed=seed,scenario=name,august_jobs=int(led.jobs.iat[7]),
                december_jobs=int(led.jobs.iat[11]),august_stock=int(led.stock.iat[7]),
                august_short=int(led.short.iat[7]),job_months=int(led.jobs.sum()),
                output_lots=int(led.produced.sum()),loans_dec_usd=int(led.loans.iat[-1])/100,
                written_off_usd=int(led.defaulted.sum())/100,public_orders_usd=int(led.procurement.sum())/100,
                state_balance_usd=int(led.treasury.sum())/100,collateral_usd=int(led.collateral.sum())/100,
                investment_usd=int(led.investment.sum())/100,closing_firms=int(led.closed.iat[-1]),
                max_error=int(led.residual.abs().max())))
        if cycles:
            records[-1].update(
                new_firms=int(led.startups.sum()), surviving=int(led.surviving_startups.iat[-1]),
                founder_usd=int(led.founder_cash.sum())/100, optional_usd=int(led.optional.sum())/100,
                issue_usd=int(led.issuance.sum())/100, deposits_usd=int(led.bank_money.iat[-1])/100,
                borrowing_usd=int(led.borrowed.sum())/100, august_index_bp=int(led.price_index.iat[7]),
                december_index_bp=int(led.price_index.iat[-1]), august_rate_bp=int(led.policy_bp.iat[7]),
                december_rate_bp=int(led.policy_bp.iat[-1]))
    return records,monthly


def paired_results(rows,cycles=False):
    indexed = {(x["seed"],x["scenario"]):x for x in rows}
    seeds = sorted({x["seed"] for x in rows})
    if seeds != list(range(42,62)) or len(indexed) != len(rows) or any(x["max_error"] for x in rows):
        raise ValueError("Check seed coverage and cash balances")

    def relative(name, control):
        return {k:estimate([indexed[s,name][k]-indexed[s,control][k] for s in seeds], .05)
                for k in rows[0] if k not in ("seed","scenario","max_error")}

    scenarios = SCENARIOS if cycles else EXPERIMENTS
    effects = {name:relative(name, "Current orders") for name in scenarios}
    additional = {name:relative(name, "Export slump") for name in ("Public orders", "Tight credit", "Startup push")
                  if name in scenarios}
    return dict(config=asdict(Experiment(seed=seeds[0],start=1,**(MONETARY if cycles else ECONOMY))), scenarios=scenarios,
                first=seeds[0], last=seeds[-1], draws=len(seeds), effects=effects, additional=additional)


def main(cycles=False):
    dest=DEST.with_name("cycles") if cycles else DEST
    dest.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        trials = list(pool.map(trial,range(42,62),[cycles]*20))
    rows = [r for t,_ in trials for r in t]
    for path, data in [("stress_months",trials[0][1]),("stress_seeds",rows)]:
        with (dest/(path+".csv")).open("w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    results=paired_results(rows,cycles)
    for name,effects in results["effects"].items():
        print(name, "August job change", effects["august_jobs"],flush=True)
    write_json(dest/"stress_effects.json",results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycles",action="store_true")
    main(parser.parse_args().cycles)
