"""Paired income experiments with elections and no bill submitted by the user."""
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import replace
import numpy as np

from policylab.society.audit import review
from policylab.society.families import Families
from policylab.society.ownership import count, totals
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS
from policylab.society.settings import model_id
from policylab.state.library import write_json
from tools.income_continuity import SIZE, SEEDS, SCENARIOS, transition, large_change
from tools.society_families import opening
from tools.society_foundation import absent
from tools.society_history import rates

VALIDATION = range(142,162)
WEIGHTS = (0,50,100)
LONG_SIZE = 3000
LONG_SEEDS = VALIDATION[:5]
ANNUAL = ("year","homes","population","employees","stressed","owners","publicDebt","stateDefault",
          "income","payroll","outsidePay","continuedOther","pensions","sectorError")


def observe(run, cfg):
    f = Families(run,conditions=cfg)
    n, start, assembly = f.original, f.opening_income, Politics()
    origin = start["home"]
    live, stable, jobs = (np.ones(n,bool) for _ in range(3))
    gross = [start["gross"]]
    parts = []
    opening_rates = rates(f)
    for year in (2026,2027,2028):
        if year>2026:
            f.year(year,assembly.laws(year))
            p,h = f.p,f.h
            if year==2027:
                closing_rates = rates(f)
            live &= h.live[:n]
            same = p.alive[:len(origin)] & (p.home[:len(origin)]==origin)
            stable &= (count(origin[same],n)==start["people"]) & ((h.adults+h.kids)[:n]==start["people"])
            jobs &= count(origin[p.work[:len(origin)]!=start["working"]],n)==0
            gross.append(h.gross[:n].copy())
            def sums(a):
                return totals(p.home[:len(a)],a,len(h.live))[:n]
            primary = sums(p.wage[:len(origin)]*start["primary"])
            parts.append(dict(primary=primary,additional=sums(p.wage)-primary,external=sums(f.plants.external),
                              other=f.other_income[:n].copy(),pension=f.pension[:n].copy()))
        row = f.history[-1]
        row["active"] = False
        vote = assembly.session(f,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        vote.update(vote=False,execution=[])
        row["politics"] = vote
    review(f.history,run.layout)
    return dict(live=live,stable=stable,jobs=jobs,gross=gross,parts=parts,start=start,
                opening=opening_rates,closing=closing_rates)


def groups(panels):
    """Use one denominator across treatments, including households whose income goes to zero."""
    intersect = np.logical_and.reduce
    alive = intersect([p["live"] for p in panels])
    same = alive & intersect([p["stable"] for p in panels])
    jobs = same & intersect([p["jobs"] for p in panels])
    positive = intersect([(p["gross"][0]>0) & (p["gross"][1]>0) for p in panels])
    return dict(sameWorkers=jobs,changedWorkers=same & ~jobs,changedMembers=alive & ~same),positive


def sample(seed):
    run = opening(SIZE,seed)
    rows, changes = [],[]
    for case,base in SCENARIOS.items():
        panels = [observe(run,replace(base,incomeLink=w)) for w in WEIGHTS]
        masks,positive = groups(panels)
        start = panels[-1]["start"]
        for weight,p in zip(WEIGHTS,panels,strict=True):
            if (not all(np.array_equal(start[k],p["start"][k]) for k in ("home","gross","primary","working"))
                    or panels[0]["opening"]!=p["opening"]):
                raise ValueError("Different opening population")
            changes.append(dict(seed=seed,case=case,weight=weight,opening=p["opening"],closing=p["closing"]))
            for group,mask in masks.items():
                # Show the same attribution of the opening residual for every treatment.
                opening_parts = dict(focal=start["focal"],**start["sources"])
                first = {k:int(v[mask].sum()) for k,v in opening_parts.items()}
                comparable = mask & positive
                for i,parts in enumerate(p["parts"]):
                    a,b = p["gross"][i:i+2]
                    info = transition(a,b,mask)
                    components = {k:int(v[mask].sum()) for k,v in parts.items()}
                    rows.append(dict(seed=seed,case=case,weight=weight,group=group,year=2027+i,
                                     **first,**info,**components,comparable=int(comparable.sum()),
                                     commonJumps=int((large_change(a,b)&comparable).sum())))
    return rows,changes


def long_run(seed):
    run = opening(LONG_SIZE,seed)
    rows = []
    for case,base in SCENARIOS.items():
        for weight in (0,100):
            for r in absent(run,replace(base,incomeLink=weight))[1:]:
                rows.append(dict(seed=seed,case=case,weight=weight,**{k:int(r[k]) for k in ANNUAL}))
    return rows


def build_panel(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    def save(name,rows):
        with (folder/name).open("w",encoding="utf-8",newline="") as file:
            writer = csv.DictWriter(file,list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    rows, changes, years = [],[],[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for batch,history in pool.map(sample,(*SEEDS,*VALIDATION)):
            print("Panel",batch[0]["seed"],flush=True)
            rows.extend(batch)
            changes.extend(history)
        save("transition.csv",rows)
        write_json(folder/"changes.json",dict(model=signature,changes=changes))
        for batch in pool.map(long_run,LONG_SEEDS):
            print("Long run",batch[0]["seed"],flush=True)
            years.extend(batch)
    if model_id()!=signature:
        raise ValueError("Model changed during simulation")
    save("stability.csv",years)
