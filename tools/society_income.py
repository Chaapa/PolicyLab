"""Identify the arithmetic sources of first-year rent burden changes in matched accounts."""
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

import numpy as np

from policylab.society.ownership import count,totals
from tools.society_rent import DEST,SEEDS,DEFAULTS,Families,Politics,opening,sample

OUTPUT=DEST.with_name("income_bridge_024.csv")
PARTS=("sameWorkers","changedWork","changedMembers")


def contributions(rents,primary,remaining):
    # Average the two orders of replacing the income components at each rent.
    # Any zero in a hypothetical combination is treated as unaffordable.
    def above(r,a,b):
        return (120*rents[r]>=3*(primary[a]+remaining[b])).astype(int)
    a=b=0
    for r,j in product((0,1),repeat=2):
        a+=above(r,1,j)-above(r,0,j)
        b+=above(r,j,1)-above(r,j,0)
    return a,b


def trial(seed):
    f=Families(opening(10000,seed))
    p=f.p
    a=f.opening_income
    assembly=Politics()
    assembly.session(f,None,2026,DEFAULTS["channels"],False,False)
    before,old,prior=sample(f)
    f.year(2027,assembly.laws(2027))
    after,current,gross=sample(f)
    n=f.original
    matched=before & after[:n]
    home=a["home"]
    unchanged=p.alive[:len(home)] & (home==p.home[:len(home)])
    same=count(home[unchanged],n)
    stable=(same==a["people"]) & (same==f.h.adults[:n]+f.h.kids[:n])
    same_workers=count(home[p.work[:len(home)]!=a["working"]],n)==0
    primary=totals(p.home[:len(home)],p.wage[:len(home)]*a["primary"],len(f.h.live))[:n]
    first,rest=contributions([old,current[:n]],[a["focal"],primary],[a["other"],gross[:n]-primary])
    masks=[stable & same_workers,stable & ~same_workers,~stable]
    out=[]
    for group,mask in zip(PARTS,masks,strict=True):
        ids=mask & matched
        before_total=int(prior[ids].sum())
        after_total=int(gross[:n][ids].sum())
        out.append(dict(seed=seed,group=group,matched=int(matched.sum()),n=int(ids.sum()),
                        prior=before_total,gross=after_total,
                        primarySteps=int(first[ids].sum()),otherSteps=int(rest[ids].sum())))
    return out


def verify():
    with OUTPUT.open(encoding="utf-8") as file:
        rows=[{k:(v if k=="group" else int(v)) for k,v in row.items()} for row in csv.DictReader(file)]
    with DEST.open(encoding="utf-8") as file:
        base=list(csv.DictReader(file))
    with (DEST.parent.parent/"society"/"income.csv").open(encoding="utf-8") as file:
        accounts={(int(r["seed"]),r["group"]):r for r in csv.DictReader(file)}
    if [(r["seed"],r["group"]) for r in rows]!=list(product(SEEDS,PARTS)):
        raise ValueError("Missing or repeated income transitions")
    for seed,ref in zip(SEEDS,base,strict=True):
        cohort=[r for r in rows if r["seed"]==seed]
        matched=int(ref["matched"])
        for length,name in enumerate(("fixedJobs","stable","tenants"),1):
            for value in ("n","prior","gross"):
                if int(accounts[seed,name][value])!=sum(r[value] for r in cohort[:length]):
                    raise ValueError("Income totals do not match the panel")
        steps=sum(r["primarySteps"]+r["otherSteps"] for r in cohort)
        if (int(ref["seed"])!=seed or any(r["matched"]!=matched for r in cohort)
                or abs(25*steps/matched-float(ref["income"]))>1e-10):
            raise ValueError("Attribution does not reconcile with the rent study")
    return rows


if __name__=="__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows=[r for batch in pool.map(trial,SEEDS) for r in batch]
    with OUTPUT.open("w",encoding="utf-8",newline="") as file:
        w=csv.DictWriter(file,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    verify()
    for part in PARTS:
        print(part,*(mean(25*r[k]/r["matched"] for r in rows if r["group"]==part)
                     for k in ("primarySteps","otherSteps")))
