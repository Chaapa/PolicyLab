"""Decompose the first-year rent burden change for otherwise unaltered simulations."""
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from statistics import mean

import numpy as np

from policylab.society.property import FREE, SELF
from tools.society_history import (SEEDS, SAVED, DEFAULTS, Families, opening, Politics, model_id)


def sample(f):
    h,b=f.h,f.units
    rent=b.rent[h.unit].copy()
    keep=h.live & ~np.isin(b.title(h),[SELF,FREE]) & (h.gross>0)
    return keep,rent,h.gross.copy()


def share(rents,incomes):
    return float((120*rents>=3*incomes).mean()*100)


def trial(seed):
    f=Families(opening(10000,seed))
    legislature=Politics()
    legislature.session(f,None,2026,DEFAULTS["channels"],False,False)
    first,old,prior=sample(f)
    f.year(2027,legislature.laws(2027))
    last,new,after=sample(f)
    ids=np.flatnonzero(first&last[:len(first)])
    start=share(old[first],prior[first])
    end=share(new[last],after[last])
    initial=share(old[ids],prior[ids])
    final=share(new[ids],after[ids])
    only_rent=share(new[ids],prior[ids])
    only_income=share(old[ids],after[ids])
    rent=(only_rent-initial+final-only_income)/2
    income=(only_income-initial+final-only_rent)/2
    composition=(end-final)+(initial-start)
    assert abs(income+rent+composition-(end-start))<1e-10
    return dict(seed=seed,n2026=int(first.sum()),n2027=int(last.sum()),matched=len(ids),
                pct2026=start,pct2027=end,total=end-start,rent=rent,income=income,membership=composition)


DEST=SAVED.parent/"diagnostics"/"rent_burden_023.csv"


def verify():
    report=json.loads((SAVED/"validation.json").read_text(encoding="utf-8"))
    with DEST.open(encoding="utf-8") as file:
        rows=list(csv.DictReader(file))
    for row,previous in zip(rows,report["changes"],strict=True):
        if (int(row["seed"])!=previous["seed"] or int(row["matched"])>min(int(row["n2026"]),int(row["n2027"]))
                or float(row["pct2026"])!=previous["opening"]["rentBurden"]
                or float(row["pct2027"])!=previous["closing"]["rentBurden"]
                or abs(float(row["pct2027"])-float(row["pct2026"])-float(row["total"]))>1e-10
                or abs(sum(float(row[k]) for k in ("income","rent","membership"))-float(row["total"]))>1e-10):
            raise ValueError(f"Inconsistent rent burden panel at {row['seed']}")


if __name__=="__main__":
    report=json.loads((SAVED/"validation.json").read_text(encoding="utf-8"))
    assert report["model"]==model_id()
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(trial,SEEDS))
    for row,previous in zip(rows,report["changes"],strict=True):
        assert row["seed"]==previous["seed"]
        assert row["pct2026"]==previous["opening"]["rentBurden"]
        assert row["pct2027"]==previous["closing"]["rentBurden"]
    DEST.parent.mkdir(parents=True,exist_ok=True)
    with DEST.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    verify()
    print({k:mean(r[k] for r in rows) for k in rows[0]})
