"""Common history, in-memory forks and compact, replayable Parquet journals."""
from dataclasses import asdict, replace
from datetime import date
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import pandas as pd
import psutil
import pyarrow as pa
import pyarrow.parquet as pq

from .accounts import ACCOUNT_FIELDS, annual, contracts
from .economy import World, step
from .fixtures import manual
from .metrics import OUTCOME_FIELDS, compare, examples, group_effects, outcomes, period_summary
from .population import DONORS, build
from .rules import START, END, FORK, SYNTHETIC, Config, Scenario, months


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checkpoint(path: Path, world: World, hh: pd.DataFrame):
    world.state.to_parquet(path.with_suffix(".parquet"), index=False)
    write_json(path.with_suffix(".json"), [asdict(f) for f in world.firms])
    if path.name == "before_cap":
        hh["cash_at_split"] = world.state.cash.to_numpy()
        hh["liquidity"] = pd.cut(hh.cash_at_split, [-1, 0, 40_000, np.inf],
                                 labels=["No cash", "$0.01–400", "Over $400"]).astype(str)


def simulate(cfg, hh, folder=None, scenarios=tuple(Scenario)):
    """Each common month is settled once, irrespective of branch count."""
    shared = World.open(hh, cfg)
    for d in months(START, FORK):
        yield "shared", *step(hh, shared, d, Scenario.BASE, cfg)
    if folder is not None:
        checkpoint(folder / "before_cap", shared, hh)
    for scenario in (Scenario.BASE, Scenario.FIXED, Scenario.RESPONSE):
        if scenario not in scenarios:
            continue
        w = shared.fork()
        for d in months(FORK, END):
            if scenario == Scenario.RESPONSE and d == cfg.repeal and Scenario.REPEAL in scenarios:
                after = w.fork()
                if folder is not None:
                    checkpoint(folder / "before_repeal", after, hh)
            yield scenario.value, *step(hh, w, d, scenario, cfg)
    if Scenario.REPEAL in scenarios:
        if Scenario.RESPONSE not in scenarios:
            raise ValueError("Repeal requires the response history")
        for d in months(cfg.repeal, END):
            yield Scenario.REPEAL.value, *step(hh, after, d, Scenario.REPEAL, cfg)


def branch_filter(scenario, repeal):
    filters = [[("branch", "=", "shared")], [("branch", "=", str(scenario))]]
    if scenario == Scenario.REPEAL:
        filters.append([("branch", "=", Scenario.RESPONSE.value), ("period", "<", repeal)])
    return filters


def read_events(folder, scenario, *, household_id=None, columns=None, first=None, last=None):
    folder = Path(folder)
    info = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    filters = branch_filter(Scenario(scenario), info["config"]["repeal"][:7])
    for clause in filters:
        if first:
            clause.append(("period", ">=", first))
        if last:
            clause.append(("period", "<=", last))
        if household_id is not None:
            clause.append(("household_id", "=", int(household_id)))
    return pd.read_parquet(folder / "events.parquet", filters=filters, columns=columns)


def expand(history, cfg):
    frame = pd.DataFrame(history)
    rows = []
    for scenario in Scenario:
        include = (frame.branch == "shared") | (frame.branch == scenario.value)
        if scenario == Scenario.REPEAL:
            include |= ((frame.branch == Scenario.RESPONSE.value)
                        & (frame.period < cfg.repeal.strftime("%Y-%m")))
        rows.append(frame[include].assign(scenario=scenario.value).drop(columns="branch"))
    return pd.concat(rows, ignore_index=True)


def save_events(cfg, hh, folder):
    summaries, firms, checks = [], [], []
    writer = None
    try:
        for branch, e, f, balance in simulate(cfg, hh, folder):
            row = period_summary(e)
            row["profit"] = sum(i["profit"] for i in f)
            row["outlets"] = sum(i["product"] != "closed" for i in f)
            row["hhi"] = (sum((i["contracts"] / row["loans"])**2 for i in f)
                          if row["loans"] else None)
            summaries.append(dict(branch=branch, **row))
            firms.extend(dict(branch=branch, **r) for r in f)
            checks.append(dict(branch=branch, **balance))
            e["branch"] = branch
            table = pa.Table.from_pandas(e, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(folder / "events.parquet", table.schema, compression="zstd")
            writer.write_table(table)
    finally:
        if writer:
            writer.close()
    for name, rows in (("periods", summaries), ("firms", firms), ("balances", checks)):
        expand(rows, cfg).to_parquet(folder / f"{name}.parquet", index=False)


def measure():
    info = psutil.Process().memory_info()
    if hasattr(info, "peak_wset"):
        return info.peak_wset
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value * (1 if sys.platform == "darwin" else 1024)


def run(cfg: Config, folder: Path):
    started = time.perf_counter()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    hh, persons = build(cfg)
    sources = [DONORS, DONORS.with_name("style.css"), *sorted(DONORS.parent.glob("*.py"))]
    manifest = dict(status=SYNTHETIC, calibration=None, unit="integer USD cents",
                    config=asdict(cfg), from_month=START.isoformat()[:7],
                    initial_firms=[asdict(f) for f in World.open(hh, cfg).firms],
                    split=FORK.isoformat()[:7], through="2019-12",
                    hashes={p.name: sha(p) for p in sources},
                    versions=dict(python=platform.python_version(), numpy=np.__version__,
                                  pandas=pd.__version__, pyarrow=pa.__version__))
    write_json(folder / "manifest.json", manifest)
    save_events(cfg, hh, folder)
    hh.to_parquet(folder / "households.parquet", index=False)
    persons.to_parquet(folder / "persons.parquet", index=False)
    fixtures = [manual(fine) for fine in (0, 2500)]
    for k, name in enumerate(("manual", "manual_balances")):
        pd.concat([r[k] for r in fixtures], ignore_index=True).to_parquet(
            folder / f"{name}.parquet", index=False)
    result, groups, panel, traces = {}, [], [], []
    picked = {1, min(42, cfg.households)}
    for scenario in Scenario:
        e = read_events(folder, scenario, first=manifest["split"], columns=OUTCOME_FIELDS)
        b = outcomes(e)
        if scenario == Scenario.BASE:
            a = b
        result[scenario.value] = compare(a, b)
        result[scenario.value]["examples"] = examples(a, b)
        picked.update(result[scenario.value]["examples"].values())
        groups.append(group_effects(hh, a, b).assign(scenario=scenario.value))
        panel.append(b.reset_index().assign(scenario=scenario.value))
    pd.concat(panel, ignore_index=True).to_parquet(folder / "outcomes.parquet", index=False)
    pd.concat(groups, ignore_index=True).to_parquet(folder / "groups.parquet", index=False)
    for scenario in Scenario:
        filters = branch_filter(scenario, cfg.repeal.strftime("%Y-%m"))
        for clause in filters:
            clause.append(("household_id", "in", sorted(picked)))
        e = pd.read_parquet(folder / "events.parquet", filters=filters)
        traces.append(e.assign(scenario=scenario.value))
    pd.concat(traces, ignore_index=True).to_parquet(folder / "traces.parquet", index=False)
    del panel, traces, e
    contracts_by_path, years = [], []
    for scenario in Scenario:
        journal = read_events(folder, scenario, columns=ACCOUNT_FIELDS)
        contracts_by_path.append(contracts(journal).assign(scenario=scenario.value))
        years.append(annual(journal, hh).assign(scenario=scenario.value))
        del journal
    pd.concat(contracts_by_path, ignore_index=True).to_parquet(folder / "contracts.parquet", index=False)
    pd.concat(years, ignore_index=True).to_parquet(folder / "annual.parquet", index=False)
    write_json(folder / "metrics.json", result)
    quality = dict(households=len(hh), persons=len(persons), unmatched_donors=0,
                   profiles=hh.profile.value_counts().to_dict(), total_weight=int(hh.weight.sum()),
                   missing_fields=int(hh.isna().sum().sum() + persons.isna().sum().sum()),
                   zero_cash_at_start=int((hh.initial_cash == 0).sum()))
    write_json(folder / "population_quality.json", quality)
    from .report import render
    render(folder)
    performance = dict(seconds=round(time.perf_counter() - started, 3),
                       peak_rss_mib=round(measure() / 2**20, 1),
                       scope="Simulation, audits, files and report. Excludes interpreter startup.")
    write_json(folder / "performance.json", performance)
    return result, performance


def diagnostics(cfg: Config, seeds: int, folder: Path):
    """Monte Carlo variation only. No sampling or parameter uncertainty."""
    if seeds < 2:
        raise ValueError("At least two seeds are required")
    rows = []
    for i in range(seeds):
        variant = replace(cfg, seed=cfg.seed + i)
        hh, _ = build(variant)
        paths = {s.value: [] for s in (Scenario.BASE, Scenario.FIXED, Scenario.RESPONSE)}
        for branch, e, _, _ in simulate(variant, hh, scenarios=tuple(paths)):
            if branch != "shared":
                paths[branch].append(e[OUTCOME_FIELDS])
        a = outcomes(pd.concat(paths[Scenario.BASE], ignore_index=True))
        for scenario in (Scenario.FIXED, Scenario.RESPONSE):
            b = outcomes(pd.concat(paths[scenario], ignore_index=True))
            dif = compare(a, b)
            rows.append(dict(seed=variant.seed, scenario=scenario.value,
                             cost_usd=dif["cost"]["mean_delta"] / 100,
                             shortfall_pp=dif["any_unpaid"]["delta_pp"],
                             new_shortfalls=dif["any_unpaid"]["higher"],
                             lower_cost=dif["cost"]["lower"]))
    folder.mkdir(parents=True, exist_ok=True)
    data = pd.DataFrame(rows)
    data.to_csv(folder / "draws.csv", index=False)
    summary = data.groupby("scenario")[["cost_usd", "shortfall_pp", "new_shortfalls", "lower_cost"]]
    report = summary.agg(["mean", "std", "sem"])
    report.to_csv(folder / "monte_carlo.csv")
    write_json(folder / "settings.json", dict(config=asdict(cfg), seeds=seeds, status=SYNTHETIC))
    return report
