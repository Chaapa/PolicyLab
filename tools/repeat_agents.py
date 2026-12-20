"""Repeat only the personal draws for the live opening population."""
import csv
from dataclasses import replace
from pathlib import Path

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.personal import statistics

DESTINATION = Path(__file__).resolve().parents[1] / "runs" / "agents" / "personal_draws.csv"


def repeat(draws=range(10), person=18000):
    cfg = Experiment(start=1, agent_model=1, behavior_model=1)
    people = None
    for draw in draws:
        run = simulate(replace(cfg, agent_draw=draw), baseline_only=True)
        if people is None:
            people = run.residents
        elif not run.residents.equals(people):
            raise ArithmeticError("Opening profiles changed")
        panel = run.base
        stats = statistics(panel, people)
        journal = panel.personal[panel.personal.person == person]
        if len(journal) != 12:
            raise ValueError("Select an existing resident")
        row = dict(seed=cfg.seed, agent_draw=draw, workers=int(people.focal.sum()),
                   workers_promoted=stats["advanced"], promotions=stats["awards"],
                   checks=stats["checks"]["promotion"]["trials"],
                   passed=stats["checks"]["promotion"]["successes"], person=person,
                   person_promotions=int(journal.promoted.sum()),
                   person_wages_USD=round(int(panel.households.loc[
                       panel.households.id == journal.home.iat[0], "wages"].sum())/100,2),
                   ledger_error_cents=int(panel.ledger.residual.abs().max()))
        for group in stats["bands"]:
            prefix = f'craft_{group["low"]}_{group["high"]}'
            row[prefix+"_workers"] = group["workers"]
            row[prefix+"_promoted"] = group["advanced"]
        yield row


if __name__ == "__main__":
    rows = list(repeat())
    DESTINATION.parent.mkdir(exist_ok=True, parents=True)
    with DESTINATION.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print("Fixed profiles checked across", len(rows), "personal draws", flush=True)
