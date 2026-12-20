"""Monthly prices, resources, market access and stress in a matched simulation."""
import numpy as np


def share(arr):
    return float(100*np.mean(arr)) if len(arr) else None


def indices(run):
    """Fixed district mix. No replacement price for a missing district or product."""
    residents=len(run.residents)
    workers=run.people.labor.ne("Outside modeled jobs").to_numpy()
    districts=[run.people.district.eq(name).to_numpy() for name in run.people.district.unique()]
    def path(panel):
        rows=[]
        for month,block in panel.households.groupby("month",sort=True):
            if not np.array_equal(block.id,run.people.id):
                raise ArithmeticError("Unaligned household prices")
            buying=block.shop.to_numpy()>=0
            receipts=(block.shopping + block.sales_tax).to_numpy()
            costs=[receipts[d & buying] for d in districts]
            price=None
            if all(len(x) for x in costs):
                price=float(sum(x.mean()*d.sum() for x,d in zip(costs,districts))/len(block))
            firms=panel.firms[(panel.firms.month==month)&~panel.firms.entrant]
            applicants=block.seeking.to_numpy()
            takehome=int(block.disposable.sum())
            housing=int((block.rent+block.fee+block.outside_home).sum())
            rows.append(dict(month=int(month),basket=price,transactions=int(buying.sum()),
                income=takehome/residents,net=int(block.margin.sum())/residents,
                housing=100*housing/takehome if takehome>0 else None,
                freedom=100*int(block.margin.sum())/takehome if takehome>0 else None,
                working=share(block.employed.to_numpy()[workers]),debtFree=share(block.debt.eq(0)),
                firms=share(~firms.closed),served=share(buying),
                jobs2=share(block.job_options.to_numpy()[workers]>=2),
                shops2=share(block.shop_options.ge(2)),
                leases2=share(block.leases.to_numpy()[applicants]>=2),
                seekers=int(applicants.sum()),debt=int(block.debt.sum())/residents,
                transfers=int(block.benefits.sum())/residents))
        return rows
    base=path(run.base)
    new=base if run.base is run.law else path(run.law)
    anchor=base[0]["basket"]
    for row in base+new:
        index=100*row["basket"]/anchor if anchor and row["basket"] else None
        row["prices"]=index
        row["real"]=row["income"]*100/index if index else None
        row["capacity"]=row["income"]/row["basket"] if row["basket"] else None
    return [base,new]
