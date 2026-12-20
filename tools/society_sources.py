"""Aggregate the 2024 Colorado ACS residual income mix. No donor IDs leave this process."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from policylab.state.inputs import DATA, donor_sample
from policylab.state.library import digest, write_json

COLUMNS = ("SEMP","SSP","RETP","INTP","PAP","SSIP","OIP")
SCALE = 1000000


def build(folder=DATA):
    manifest = json.loads((folder/"acs.json").read_text(encoding="utf-8"))
    hashes = {name:digest(folder/name) for name in ("csv_hco.zip","csv_pco.zip")}
    if any(manifest["sources"][name]["sha256"] != sha for name,sha in hashes.items()):
        raise ValueError("Restore the pinned ACS inputs before estimating income shares")
    _, _, h, p, employee, cells, groups = donor_sample(folder, (*COLUMNS,"WKWN"))
    stored = pd.read_csv(folder/"cells.csv")
    if (digest(folder/"cells.csv") != manifest["cells_sha256"] or cells.shape != stored.shape
            or list(cells) != list(stored) or not np.allclose(cells, stored, atol=1e-6, rtol=0)):
        raise ValueError("The opening donor cells have changed")
    # Normalize positive sources within each original household. A net loss
    # cannot create income. Leave unmatched dollars unassigned.
    income = p[list(COLUMNS)].fillna(0).clip(lower=0).mul(p.ADJINC/1e6,axis=0)
    income["WAGP"] = p.earnings
    sums = income.groupby(p.SERIALNO).sum().reindex(h.index)
    sources = pd.DataFrame(dict(
        secondary=(sums.WAGP-h.labor).clip(lower=0)+sums.SEMP,
        retirement=sums.RETP+sums.SSP,
        other=sums.INTP+sums.SSIP+sums.PAP+sums.OIP))
    remaining = (h.annual-h.labor).clip(lower=0)
    divisor = np.maximum(remaining,sources.sum(axis=1)).replace(0,1)
    weights = remaining*h.WGTP
    group = pd.Series(groups).reindex(h.index)
    portions = sources.mul(weights/divisor,axis=0)
    # Infer a pay rate for non-focal jobs from hours and weeks, with a
    # statewide fallback when fewer than 20 distinct households contribute.
    secondary = p.SPORDER.ne(p.SERIALNO.map(employee.SPORDER)) & p.AGEP.ge(18)
    employed = p.ESR.isin((1,2,4,5))
    earners = (secondary & employed).groupby(p.SERIALNO).any().reindex(h.index)
    retired = (p.AGEP.ge(66) & ~employed).groupby(p.SERIALNO).any().reindex(h.index)
    kind = earners.astype(int)+2*retired.astype(int)
    pay = income.WAGP+income.SEMP
    hours = p.WKHP*p.WKWN
    measured = secondary & hours.gt(0) & pay.gt(0)
    market = pd.DataFrame(dict(home=p.SERIALNO,cell=p.SERIALNO.map(groups),
                               pay=pay*p.PWGTP,hours=hours*p.PWGTP))[measured]
    def cents(records):
        return round(float(100*records.pay.sum()/records.hours.sum()))
    statewide = cents(market)
    rows = []
    for i, record in cells.iterrows():
        if int((group==i).sum()) != record.records:
            raise ValueError("Income group mismatch")
        # Match employment and retirement eligibility, without redistributing
        # earnings merely because no eligible synthetic recipient exists.
        mixes = []
        for code in range(4):
            use = (group==i) & (kind==code)
            pooled = int((use & (weights>0)).sum())<20
            if pooled:
                use = group==i
            shares = portions[use].sum()/max(1,weights[use].sum())
            mixes.append(dict(pooled=pooled,**{k:int(v*SCALE) for k,v in shares.items()}))
        local = market[market.cell==i]
        fallback = local.home.nunique()<20
        rows.append(dict(records=int(record.records),hourly=statewide if fallback else cents(local),
                         statewide=fallback,mixes=mixes))
    return dict(year=2024,region="US-CO",scale=SCALE,sources=hashes,
                cells=manifest["cells_sha256"],profiles=rows)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=DATA/"income-sources.json")
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    result = build()
    if args.verify:
        if result!=json.loads(args.out.read_text(encoding="utf-8")):
            raise ValueError("Stored income shares differ from the surveys")
    else:
        write_json(args.out,result)
    print(len(result["profiles"]),"income profiles",digest(args.out))
