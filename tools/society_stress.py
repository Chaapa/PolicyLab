"""Matched stress scenarios with real annual settlements and recorded roll calls."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import json

from policylab.society.law import compile_law
from policylab.society.service import DEFAULTS, SAVED, PATHS, calculate
from policylab.society.settings import INITIAL, model_id
from policylab.state.engine import simulate, Experiment
from policylab.state.library import write_json
from policylab.state.production import MONETARY

SEEDS = range(42,47)
YEARS = 10
HOMES = 3000
DIRECT = dict(key="cap",value=80)
GROUP = dict(DIRECT,basis="controller")
SCENARIOS = {
    "direct": ("Только исходные компании",[DIRECT],{}),
    "split": ("Разрешено дробление",[DIRECT],dict(affiliate=1)),
    "expensive": ("Регистрация за $1 млн",[DIRECT],dict(affiliate=1,filing=1000000)),
    "group": ("Общий контроль",[GROUP],dict(affiliate=1)),
    "switch": ("Общий контроль с 2029",[dict(DIRECT,end=2028),dict(GROUP,start=2029)],dict(affiliate=1)),
    "illiquid": ("Нет денег на выкуп",[GROUP],dict(affiliate=1,cooperative=0,mortgages=0,takeup=0)),
    "unfunded": ("Нет денег на проверки",[GROUP],dict(audit=0,official=500,contractRisk=500)),
    "deficit": ("Выплата $2 500 каждому",[dict(key="dividend",value=2500)],dict(creditSupply=0)),
}


def population(seed):
    run = simulate(Experiment(HOMES,seed,start=1,**MONETARY),baseline_only=True)
    records = []
    for key,(_,clauses,overrides) in SCENARIOS.items():
        law = compile_law(dict(version=1,clauses=clauses),run.layout)
        result = calculate(run,law,years=YEARS,follow=1,branch=0,channels=DEFAULTS["channels"],
                           details=False,conditions=replace(INITIAL,**overrides))
        rows = result["paths"]["law"]["rows"][1:]
        opening,last = rows[0],rows[-1]
        records.append(dict(seed=seed,variant=key,
            firstDirect=opening["biggest"],firstGroup=opening["groupLargest"],
            firstHidden=opening["hiddenBySplit"],firstExcess=opening["excess"],
            firstUnsold=opening["unsold"],firstSold=opening["buyouts"]+opening["coop"],
            group2029=rows[2]["groupLargest"],gap2029=rows[2]["hiddenBySplit"],
            lastGroup=last["groupLargest"],lastExcess=last["excess"],debt=last["publicDebt"],
            **{k:sum(r[k] for r in rows) for k in ("newAffiliates","reassigned","structureCost",
                "complianceFines","unpaidCompliance","convicted","investigated","removed","corruption",
                "kickbacks","illegalNet","aid","favoredOrders","sectorError")},
            checks=sum(p["audit"]["total"] for p in result["paths"].values())))
    return records


def summary(rows,model):
    expected = {(seed,key) for seed in SEEDS for key in SCENARIOS}
    if len(rows)!=len(expected) or {(int(r["seed"]),r["variant"]) for r in rows}!=expected:
        raise ValueError("Incomplete stress comparisons")
    output = {}
    for key,(title,clauses,settings) in SCENARIOS.items():
        group = [r for r in rows if r["variant"]==key]
        for r in group:
            if (int(r["sectorError"]) or int(r["checks"])<len(PATHS)*YEARS*11
                    or int(r["firstDirect"])>int(r["firstGroup"])
                    or (key=="group" and (int(r["newAffiliates"]) or int(r["firstHidden"])))
                    or (key=="unfunded" and (int(r["investigated"]) or int(r["convicted"])))
                    or (key=="illiquid" and int(r["firstSold"]))):
                raise ValueError(f"Unexpected stress outcome for {key}")
        averages = {k:sum(float(r[k]) for r in group)/len(group)
                    for k in rows[0] if k not in ("seed","variant")}
        output[key] = dict(title=title,clauses=clauses,settings=settings,averages=averages)
    return dict(model=model,years=YEARS,homes=HOMES,seeds=list(SEEDS),
                initial=asdict(INITIAL),scenarios=output)


def verify(folder):
    with (folder/"stress.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    stored = json.loads((folder/"stress.json").read_text(encoding="utf-8"))
    if summary(rows,model_id())!=stored:
        raise ValueError("Rebuild annual stress comparisons")


def study(jobs):
    model = model_id()
    results = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for rows in pool.map(population,SEEDS):
            results.extend(rows)
            print("Stress population",rows[0]["seed"],flush=True)
    if model!=model_id():
        raise RuntimeError("The simulation changed during the study")
    report = summary(results,model)
    SAVED.mkdir(exist_ok=True,parents=True)
    with (SAVED/"stress.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    write_json(SAVED/"stress.json",report)
    verify(SAVED)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=1)
    study(parser.parse_args().jobs)
