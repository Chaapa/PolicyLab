"""Measure the 2026 handoff against the next transition for identical household panels."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path

import numpy as np

from policylab.society.families import Families
from policylab.society.ownership import count, totals
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import INITIAL, FOUNDATION, model_id
from policylab.state.library import digest, write_json
from tools.society_families import opening

SIZE = 10_000
SEEDS = range(42,62)
SCENARIOS = {"reference":INITIAL, "combined":FOUNDATION}


def transition(start, end, keep):
    """Match the same accounts. Count large changes without dividing by zero."""
    before, after = start[keep], end[keep]
    positive = before > 0
    return dict(n=len(before), prior=int(before.sum()), gross=int(after.sum()),
                positive=int(positive.sum()), fromZero=int((~positive & (after>0)).sum()),
                toZero=int((positive & (after==0)).sum()),
                halves=int((positive & (2*after<=before)).sum()),
                doubles=int((positive & (after>=2*before)).sum()),
                absoluteChange=int(np.abs(after-before).sum()))


def large_change(before, after):
    return (before>0) & ((2*after<=before) | (after>=2*before))


def attribution(before, after, primary_before, primary_after, ids):
    """Twice the two-order average contribution to a large observed move."""
    prior = before[ids]
    delta = (primary_after-primary_before)[ids]
    total = int(large_change(prior,after[ids]).sum())
    primary = int(large_change(prior,prior+delta).sum())
    other = int(large_change(prior,after[ids]-delta).sum())
    return dict(primarySteps=primary+total-other, otherSteps=other+total-primary)


def sample(seed):
    run = opening(SIZE,seed)
    rows = []
    for case, cfg in SCENARIOS.items():
        f = Families(run,conditions=cfg)
        n, first, assembly = f.original, f.opening_income, Politics()
        origin = first["home"]
        live = np.ones(n,bool)
        stable = np.ones(n,bool)
        jobs = np.ones(n,bool)
        incomes = [first["gross"]]
        components = []
        for year in (2026,2027,2028):
            if year>2026:
                f.year(year,assembly.laws(year))
                h,p = f.h,f.p
                homes = len(h.live)
                same = p.alive[:len(origin)] & (p.home[:len(origin)]==origin)
                stable &= (count(origin[same],n)==first["people"]) & ((h.adults+h.kids)[:n]==first["people"])
                jobs &= count(origin[p.work[:len(origin)]!=first["working"]],n)==0
                live &= h.live[:n]
                incomes.append(h.gross[:n].copy())
                def by_home(a):
                    return totals(p.home[:len(a)],a,homes)[:n]
                wages = by_home(p.wage)
                external = by_home(f.plants.external)
                focal = by_home(p.wage[:len(origin)]*first["primary"])
                pension = incomes[-1]-wages
                if np.any(external>wages) or np.any(focal>wages) or np.any(pension<0):
                    raise ArithmeticError("Unmatched income in panel")
                components.append(dict(primary=focal,otherWages=wages-focal,pension=pension,
                                       externalWages=external))
            assembly.session(f,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        groups = dict(sameWorkers=live & stable & jobs,
                      changedWorkers=live & stable & ~jobs,
                      changedMembers=live & ~stable)
        if sum(int(ids.sum()) for ids in groups.values())!=int(live.sum()):
            raise ArithmeticError("Household panel is incomplete")
        for group,ids in groups.items():
            comparable = ids & (incomes[0]>0) & (incomes[1]>0)
            for ix,year in enumerate((2027,2028)):
                values = transition(incomes[ix],incomes[ix+1],ids)
                parts = {k:int(v[ids].sum()) for k,v in components[ix].items()}
                base = components[0]["primary"] if ix else first["focal"]
                steps = attribution(incomes[ix],incomes[ix+1],base,components[ix]["primary"],ids)
                jumps = large_change(incomes[ix],incomes[ix+1])
                if parts["primary"]+parts["otherWages"]+parts["pension"]!=values["gross"]:
                    raise ArithmeticError("Incomplete income attribution")
                rows.append(dict(seed=seed,case=case,group=group,year=year,
                                 openingPrimary=int(first["focal"][ids].sum()),
                                 openingOther=int(first["other"][ids].sum()),**values,**parts,**steps,
                                 comparable=int(comparable.sum()),commonJumps=int((jumps & comparable).sum())))
    return rows


def summary(rows):
    results = {}
    for case in SCENARIOS:
        results[case] = {}
        for group in ("sameWorkers","changedWorkers","changedMembers"):
            panel = [r for r in rows if r["case"]==case and r["group"]==group]
            if [(r["seed"],r["year"]) for r in panel] != [(seed,y) for seed in SEEDS for y in (2027,2028)]:
                raise ValueError("Incomplete panel")
            for a,b in zip(panel[::2],panel[1::2],strict=True):
                if (a["n"]!=b["n"] or a["gross"]!=b["prior"] or a["prior"]!=a["openingPrimary"]+a["openingOther"]
                        or a["comparable"]!=b["comparable"]):
                    raise ArithmeticError("Discontinuous panel")
                for r in (a,b):
                    if (r["primarySteps"]+r["otherSteps"] != 2*(r["halves"]+r["doubles"])
                            or not 0<=r["commonJumps"]<=r["comparable"]<=r["positive"]<=r["n"]):
                        raise ArithmeticError("Incomplete change attribution")
            results[case][group] = {}
            for year in (2027,2028):
                sub = [r for r in panel if r["year"]==year]
                sums = {k:sum(r[k] for r in sub) for k in sub[0] if k not in ("seed","year","case","group")}
                sums["largePct"] = 100*(sums["halves"]+sums["doubles"])/sums["positive"]
                sums["commonPct"] = 100*sums["commonJumps"]/sums["comparable"]
                sums["grossChangePct"] = 100*(sums["gross"]/sums["prior"]-1)
                sums["externalWagePct"] = 100*sums["externalWages"]/(sums["primary"]+sums["otherWages"])
                results[case][group][str(year)] = sums
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=SAVED)
    parser.add_argument("--jobs",type=int,default=2)
    args = parser.parse_args()
    signature = model_id()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows = [r for batch in pool.map(sample, SEEDS) for r in batch]
    if signature!=model_id():
        raise ValueError("The simulation changed during the study")
    report = summary(rows)
    args.out.mkdir(exist_ok=True,parents=True)
    target = args.out/"continuity.csv"
    with target.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(target.with_suffix(".json"),dict(seeds=list(SEEDS),size=SIZE,model=signature,
               generator=digest(Path(__file__)),csv=digest(target),results=report))
    for case,groups in report.items():
        for group,years in groups.items():
            print(case,group,[(r["n"],round(r["largePct"],2),round(r["grossChangePct"],2),
                              round(r["externalWagePct"],2)) for r in years.values()])


if __name__=="__main__":
    main()
