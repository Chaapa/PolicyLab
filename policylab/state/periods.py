"""Time-window analysis of matched agents. Money is in cents, including per-person shares."""
import numpy as np
import pandas as pd

from .demography import LEVELS
from .inputs import TIERS
from .programs import direct_extras
from .welfare import economic, gini
from .beneficiaries import distribution as beneficiaries

DIMENSIONS = ["income","tenure","liquidity","family","labor","district"]


def concentration(series, prefix):
    """Distribution of a single asset, ignoring negative balances in the denominator."""
    ranked = series.clip(lower=0).sort_values(ascending=False,kind="stable")
    total = int(ranked.sum())
    n = len(ranked)

    def share(fraction):
        k=max(1,int(np.ceil(n*fraction)))
        return 100*float(ranked.iloc[:k].sum()/total) if total else None

    leaders = [dict(id=prefix+str(int(i)+(prefix!="H")), value=int(v),
                    share=100*int(v)/total) for i,v in ranked.head(5).items() if v>0]
    return dict(n=n, total=total, top1=share(.01), top10=share(.10), top50=share(.5),
                gini=gini(ranked), leaders=leaders, deficit=int(-series.clip(upper=0).sum()))


def within(frame, lo, hi):
    return frame[frame.month.between(lo,hi)]


def ownership(panel, lo, hi):
    h = panel.households
    f = panel.firms
    l = panel.landlords
    end = h[h.month==hi].set_index("id")
    firms = f[f.month==hi].set_index("id")
    owners = l[l.month==hi].set_index("id")
    observed = within(f,lo,hi).groupby("id").revenue.sum()
    assets = dict(cash=concentration(end.cash, "H"),
                  capital=concentration(firms.capital, "F"),
                  units=concentration(owners.units,"L"),
                  sales=concentration(observed,"F"))
    # Net proceeds retained by each owner. Rent deposits are tenant assets.
    owners_ytd = owners.balance
    accounts = {
        "residents": int(end.cash.sum()), "business": int(firms.capital.clip(lower=0).sum()),
        "owners": int(owners_ytd.clip(lower=0).sum()),
        "state": max(0,int(panel.ledger.loc[panel.ledger.month<=hi,"treasury"].sum())),
        "fund": max(0,int(panel.ledger.loc[panel.ledger.month<=hi,"leave_fund"].sum())),
        "escrow": int(end.escrow.sum())}
    total = sum(accounts.values())
    pools = {key:dict(amount=value,share=100*value/total if total else None) for key,value in accounts.items()}
    deficits = (int(-owners_ytd.clip(upper=0).sum()) + assets["capital"]["deficit"]
                - min(0,int(panel.ledger.loc[panel.ledger.month<=hi,"treasury"].sum())))
    return dict(assets=assets, pools=pools, deficits=deficits, total=total,
                occupied=int(owners.occupied.sum()), debt=int(end.debt.sum()),
                open=int((~firms.closed).sum()), large_capital=int(firms.loc[~firms.small,'capital'].clip(lower=0).sum()))


def budgets(panel,lo,hi):
    h=within(panel.households,lo,hi)
    totals=h.groupby("id")[["margin","wages","disposable","tax","sales_tax","emp_fee","benefits","rent","fee",
                             "outside_home","employed","missed","shopping","unmet","ordinary","shock","other_income",
                             "owner_pay","profit_pay","rental_result","company_result"]].sum()
    last=h[h.month==hi].set_index("id").reindex(totals.index)
    totals["funds"]=last.equity
    totals["company_capital"]=last.company_capital
    totals["debt"]=last.debt
    totals["ever_short"]=totals.missed > 0
    totals["taxes"]=totals.tax+totals.emp_fee+totals.sales_tax
    totals["housing"]=totals.rent+totals.fee+totals.outside_home
    totals["needs"]=totals.ordinary+totals.shock+totals.shopping+totals.unmet
    if not (totals.margin==totals.wages+totals.other_income+totals.profit_pay+totals.owner_pay+totals.benefits-totals.taxes-totals.housing-totals.needs).all():
        raise ArithmeticError("Window budget failed")
    return totals


def describe(a,b):
    if not len(a):
        return None
    diff=b-a
    # Compare nearest sub-cent to avoid rounding artifacts in exact $100 splits.
    threshold=np.round(diff,6)
    return dict(n=len(a),a=float(a.sum()),b=float(b.sum()),meanA=float(a.mean()),
                meanB=float(b.mean()),medianA=float(np.median(a)),medianB=float(np.median(b)),
                medianChange=float(np.median(diff)),aboveA=int((a>0).sum()),aboveB=int((b>0).sum()),
                belowA=int((a<0).sum()),belowB=int((b<0).sum()),
                won=int((diff>0).sum()),lost=int((diff<0).sum()),
                gains=float(diff[diff>0].sum()),losses=float(-diff[diff<0].sum()),
                largeWin=int((threshold>=10000).sum()),largeLoss=int((threshold<=-10000).sum()))


def cohorts(run,lo,hi,a,b,selection=None):
    pop=run.residents
    homes=pop.home.to_numpy()-1
    sizes=run.people["size"].to_numpy()[homes]
    workers=pop.focal.to_numpy()
    months=hi-lo+1
    active=max(0,hi-max(lo,run.cfg.start)+1)
    direct=active*100*(run.policy.dividend+run.policy.child*pop.child.to_numpy(dtype=int)
                       +run.policy.senior*pop.senior.to_numpy(dtype=int))
    direct = direct + direct_extras(run,lo,hi)
    if int(direct.sum())!=int(b.benefits.sum()):
        raise ArithmeticError("Window transfers do not match cash flows")
    metrics={name:(a[name].to_numpy()[homes]/sizes,b[name].to_numpy()[homes]/sizes)
             for name in ("margin","disposable","funds","taxes","housing","needs")}
    # Reconstruct a shared budget for explanations, including people who have no earnings.
    shared={name:(a[name].to_numpy()[homes]/sizes,b[name].to_numpy()[homes]/sizes)
            for name in ("wages","other_income","benefits","owner_pay","profit_pay","taxes","housing","needs")}
    metrics["benefits"]=(np.zeros(len(pop)),direct)
    metrics["wages"]=(a.wages.to_numpy()[homes],b.wages.to_numpy()[homes])
    jobs_a,jobs_b=a.employed.to_numpy()[homes],b.employed.to_numpy()[homes]
    short_a,short_b=a.missed.to_numpy()[homes],b.missed.to_numpy()[homes]

    def group(label,ix):
        focal=ix[workers[ix]]
        out={}
        for name,(u,v) in metrics.items():
            subset=focal if name=="wages" else ix
            out[name]=describe(u[subset],v[subset])
        budget={k:[float(u[ix].sum()),float(v[ix].sum())] for k,(u,v) in shared.items()}
        return dict(label=str(label),n=len(ix), workers=len(focal),stats=out,budget=budget,
                    shortA=int((short_a[ix]>0).sum()),shortB=int((short_b[ix]>0).sum()),
                    jobsA=100*float(jobs_a[focal].mean())/months if len(focal) else None,
                    jobsB=100*float(jobs_b[focal].mean())/months if len(focal) else None)

    if selection is not None:
        if not isinstance(selection,dict) or not selection or set(selection)-set(DIMENSIONS)-set(LEVELS):
            raise ValueError("Choose at least one valid dimension.")
        selected=np.ones(len(pop),dtype=bool)
        for key,picks in selection.items():
            values=pop[key] if key in LEVELS else pd.Series(run.people[key].to_numpy()[homes])
            if (not isinstance(picks,list) or not 1<=len(picks)<=16
                    or not all(isinstance(s,str) for s in picks) or set(picks)-set(values.unique())):
                raise ValueError("This population does not include every chosen category. Review your filters.")
            selected &= values.isin(picks).to_numpy()
        focus=np.flatnonzero(selected)
        other=np.flatnonzero(~selected)
        def segment(label,ix):
            if not len(ix):
                return None
            row=group(label,ix)
            row["homes"]=int(len(np.unique(homes[ix])))
            row["timeline"]=[]
            for panel in [run.base,run.law]:
                values=panel.households
                totals=[]
                for col in ["disposable","margin"]:
                    amounts=values[col].to_numpy().reshape(12,len(run.people))
                    totals.append((amounts[:,homes[ix]]/sizes[ix]).mean(axis=1))
                row["timeline"].append([dict(income=float(x),net=float(y)) for x,y in zip(*totals)])
            return row
        return dict(focus=segment("Selected residents",focus),other=segment("Everyone else",other),
                    lo=lo,hi=hi,n=len(pop))
    groups={}
    for key in [*DIMENSIONS,*LEVELS]:
        values=pop[key] if key in LEVELS else pd.Series(run.people[key].to_numpy()[homes])
        by_label=values.groupby(values,observed=True).indices
        order=TIERS if key=="income" else by_label
        groups[key]=[group(label,by_label[label]) for label in order if label in by_label]
    return group("All residents",np.arange(len(pop))),groups


def custom_cohort(run,lo,hi,selection):
    if type(lo) is not int or type(hi) is not int or not 1<=lo<=hi<=12 or selection is None:
        raise ValueError("Select a period and at least one category.")
    a=budgets(run.base,lo,hi)
    b=a if run.base is run.law else budgets(run.law,lo,hi)
    return cohorts(run,lo,hi,a,b,selection)


def actor_groups(run,lo,hi):
    rows=[]
    for group in ("Small companies","Larger companies","Rental owners"):
        def earnings(panel):
            if group=="Rental owners":
                f=within(panel.landlords,lo,hi)
            else:
                f=within(panel.firms,lo,hi)
                f=f[(~f.entrant)&(f.small==(group=="Small companies"))]
            return f.groupby("id").profit.sum()
        a,b=earnings(run.base),earnings(run.law)
        if not a.index.equals(b.index):
            raise ArithmeticError("Missing incumbent")
        if len(a):
            rows.append(dict(group=group,**describe(a.to_numpy(),b.to_numpy())))
    return rows


def monthly_outcomes(run):
    """Count residents once per month. A multi-month selection needs its own aggregation."""
    sizes = run.people.set_index("id")["size"]
    outcomes = []
    a, b = run.base.households, run.law.households
    for month in range(1, 13):
        before = a.loc[a.month == month].set_index("id").margin.reindex(sizes.index)
        after = b.loc[b.month == month].set_index("id").margin.reindex(sizes.index)
        difference = after - before
        threshold = 10000 * sizes
        outcomes.append(dict(month=month, aboveA=int(sizes[before > 0].sum()),
                             aboveB=int(sizes[after > 0].sum()),
                             won=int(sizes[difference > 0].sum()), lost=int(sizes[difference < 0].sum()),
                             largeWin=int(sizes[difference >= threshold].sum()),
                             largeLoss=int(sizes[difference <= -threshold].sum()),
                             medianChange=float(np.median(np.repeat((difference/sizes).to_numpy(), sizes))),
                             meanA=float(before.sum()/sizes.sum()), meanB=float(after.sum()/sizes.sum())))
    return outcomes


def movement(a,b,sizes):
    """Partition people by budget change. A component is an accounting contribution."""
    out={}
    keys=["wages","benefits","other_income","owner_pay","profit_pay","taxes","housing","needs"]
    parts=(b[keys]-a[keys]).to_numpy()*np.array([1,1,1,1,1,-1,-1,-1])
    diff=(b.margin-a.margin).to_numpy()
    if not np.array_equal(parts.sum(axis=1),diff):
        raise ArithmeticError("Components do not reconcile")
    for label,sign in (("won",1),("lost",-1)):
        for large in (False,True):
            mask=(sign*diff>=10000*sizes) if large else (sign*diff>0)
            ids=np.flatnonzero(mask)
            ranked=ids[np.argsort(diff[ids]/sizes[ids],kind="stable")]
            example=int(a.index[ranked[len(ranked)//2]]) if len(ids) else None
            row=dict(n=int(sizes[ids].sum()),example=example,total=int(diff[ids].sum()),
                     parts={key:int(n) for key,n in zip(keys,parts[ids].sum(axis=0))},
                     payChanged=int(sizes[mask & (parts[:,0]!=0)].sum()),
                     transferChanged=int(sizes[mask & (parts[:,1]!=0)].sum()))
            out[label+("Large" if large else "")]=row
    return out


def summary_window(run, lo, hi):
    if not 1<=lo<=hi<=12:
        raise ValueError("Select an inclusive interval between January and December")
    a=budgets(run.base,lo,hi)
    b=a if run.base is run.law else budgets(run.law,lo,hi)
    if not a.index.equals(b.index) or not np.array_equal(a.index,run.people.id):
        raise ArithmeticError("Unpaired IDs")
    population,groups=cohorts(run,lo,hi,a,b)
    sizes=run.people["size"].to_numpy()
    econ_a=economic(run.base,lo,run.residents,sizes,a,hi)
    econ_b=econ_a if run.base is run.law else economic(run.law,lo,run.residents,sizes,b,hi)
    left=ownership(run.base,lo,hi)
    right=left if run.base is run.law else ownership(run.law,lo,hi)
    components={k:[int(a[k].sum()),int(b[k].sum())] for k in
                ("wages","other_income","benefits","owner_pay","profit_pay","taxes","housing","needs","margin")}
    district_counts = run.people[run.people.tenure=="Renter"].groupby("district").size().to_dict()
    return dict(lo=lo,hi=hi,all=population,groups=groups,actors=actor_groups(run,lo,hi),
                beneficiaries=beneficiaries(run,a,b,lo,hi),
                movement=movement(a,b,sizes),
                renters={k:int(district_counts.get(k,0)) for k in (d.name for d in run.layout.districts)},
                holdings=[left,right],components=components,economy=[econ_a,econ_b])
