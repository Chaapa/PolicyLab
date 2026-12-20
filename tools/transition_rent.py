"""Account for the 2027 rent-burden gap across weights, including newly positive incomes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import replace
import json
from math import comb
from pathlib import Path
from statistics import mean

import numpy as np

from policylab.society.families import Families
from policylab.society.ownership import totals
from policylab.society.politics import Politics
from policylab.society.property import SELF, FREE
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.library import digest, write_json
from tools.society_families import opening
from tools.society_transition import ALL, SCENARIOS, SIZE, SPLITS

FACTORS = ("rent","external","localAndSite","pension","other")


def snapshot(run,cfg):
    f = Families(run,conditions=cfg)
    assembly = Politics()
    assembly.session(f,None,2026,DEFAULTS["channels"],False,False,formal=False,applied={})
    f.year(2027,assembly.laws(2027))
    h,b,p = f.h,f.units,f.p
    rent = b.rent[h.unit]
    tenants = h.live & ~np.isin(b.title(h),[SELF,FREE])
    positive = tenants & (h.gross>0)
    external = totals(p.home,f.plants.external,len(h.live))
    local = totals(p.home,p.wage,len(h.live))-external
    parts = np.array([rent,external,local,f.pension,f.other_income])
    if not np.array_equal(parts[1:].sum(axis=0),h.gross) or (parts[1:]<0).any():
        raise ValueError("Unmatched tenant income")
    burden = (120*rent>=3*h.gross)
    n = f.original
    return dict(pct=float(100*burden[positive].mean()),keep=positive[:n],
                zero=(tenants & (h.gross==0))[:n],parts=parts[:,:n],burden=burden[:n])


def attribute(left,right):
    """Average over all orders of replacing five components for fixed household IDs."""
    n = len(FACTORS)
    def rate(mask):
        use = ((mask>>np.arange(n))&1)[:,None]
        mix = np.where(use,right,left)
        return float(100*(120*mix[0]>=3*mix[1:].sum(axis=0)).mean())
    rates = [rate(k) for k in range(1<<n)]
    out = {}
    for j,key in enumerate(FACTORS):
        bit = 1<<j
        out[key] = sum((rates[k|bit]-rates[k])/(n*comb(n-1,k.bit_count()))
                       for k in range(1<<n) if not k&bit)
    return dict(matchedA=rates[0],matchedB=rates[-1],**out)


def measure(seed):
    run = opening(SIZE,seed)
    rows = []
    for case,base in SCENARIOS.items():
        a = snapshot(run,base)
        b = snapshot(run,replace(base,incomeLink=100))
        same = a["keep"] & b["keep"]
        added = a["zero"] & b["keep"]
        x = attribute(a["parts"][:,same],b["parts"][:,same])
        membership = (b["pct"]-x["matchedB"])+(x["matchedA"]-a["pct"])
        rows.append(dict(seed=seed,case=case,pctA=a["pct"],pctB=b["pct"],matched=int(same.sum()),
                         fromZero=int(added.sum()),burdenedFromZero=int((added & b["burden"]).sum()),
                         membership=membership,**x))
    return rows


def summary(folder):
    source = json.loads((folder/"changes.json").read_text(encoding="utf-8"))
    path = folder/"rent.csv"
    with path.open(encoding="utf-8",newline="") as file:
        rows = [{k:v if k=="case" else float(v) for k,v in r.items()} for r in csv.DictReader(file)]
    if (source["model"]!=model_id() or
            [(r["seed"],r["case"]) for r in rows]!=[(s,c) for s in ALL for c in SCENARIOS]):
        raise ValueError("Incomplete rent decomposition")
    expected = {(r["seed"],r["case"],r["weight"]):r["closing"]["rentBurden"] for r in source["changes"]}
    for r in rows:
        if (r["pctA"]!=expected[r["seed"],r["case"],0] or r["pctB"]!=expected[r["seed"],r["case"],100]
                or not 0<=r["burdenedFromZero"]<=r["fromZero"]<=SIZE-r["matched"]
                or abs(sum(r[k] for k in FACTORS)+r["matchedA"]-r["matchedB"])>1e-9
                or abs(sum(r[k] for k in FACTORS)+r["membership"]+r["pctA"]-r["pctB"])>1e-9):
            raise ValueError("Unmatched rent-burden effects")
    results = {}
    for split,seeds in SPLITS.items():
        for case in SCENARIOS:
            batch = [r for r in rows if r["seed"] in seeds and r["case"]==case]
            counts = {k:int(sum(r[k] for r in batch)) for k in ("matched","fromZero","burdenedFromZero")}
            values = {k:mean(r[k] for r in batch) for k in (*FACTORS,"membership","pctA","pctB")}
            results[f"{split}.{case}"] = dict(**counts,**values)
    return dict(model=source["model"],csv=digest(path),generator=digest(Path(__file__)),results=results)


def verify(folder):
    report = summary(folder)
    if report!=json.loads((folder/"rent.json").read_text(encoding="utf-8")):
        raise ValueError("Stored decomposition differs")
    return report


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"transition")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            rows = []
            for batch in pool.map(measure,ALL):
                print("Rent",batch[0]["seed"],flush=True)
                rows.extend(batch)
        with (args.out/"rent.csv").open("w",encoding="utf-8",newline="") as file:
            writer = csv.DictWriter(file,list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        write_json(args.out/"rent.json",summary(args.out))
    print(verify(args.out)["results"])
