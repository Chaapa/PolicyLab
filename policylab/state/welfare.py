"""Person-level incidence, productive activity and distribution of cash."""
import numpy as np

from .demography import LEVELS
from .surveys import supplement
from .programs import direct_extras


def gini(value):
    ordered = np.sort(np.asarray(value, dtype=float))
    if (ordered < 0).any():
        raise ValueError("Gini uses nonnegative disposable resources")
    if not ordered.sum():
        return None
    n = len(ordered)
    return float((2*np.arange(1,n+1)-n-1) @ ordered / (n*ordered.sum()))


def economic(panel, start, people, size, outcome, end=12):
    ledger = panel.ledger[panel.ledger.month.between(start, end)]
    flow = ledger.sum()
    events = panel.households[panel.households.month.between(start, end)]
    firms = panel.firms[panel.firms.month.between(start, end)]
    payment = int((events.wage * events.leave).sum())
    gross = int(flow.exports + flow.consumption + flow.get("local_sales",0) +
                flow.get("intermediate",0) + flow.get("procurement",0))
    value_added = gross - int(flow.inputs)
    accounts = {k:int(flow[k]) for k in ("households","companies","landlords","deposits",
                                         "treasury","leave_fund","external")}
    if "bank" in flow:
        accounts["bank"]=int(flow.bank)
    if "issuer" in flow:
        accounts["issuer"]=int(flow.issuer)
    assert sum(accounts.values()) == 0
    income = (outcome.disposable.to_numpy()/size)[people.home.to_numpy()-1]
    cash = np.sort(income)
    cutoff = max(1,round(len(cash)/10))
    return dict(accounts=accounts, gross=gross, production=value_added, gini=gini(income),
                median=float(np.median(income)), poorest=float(cash[:cutoff].mean()),
                richest=float(cash[-cutoff:].mean()), paid_leave=payment,
                nominal_pay=float(flow.payroll/max(1,flow.jobs)),
                employed=int((outcome.employed>0).sum()),
                receipts=int(flow.income_tax+flow.sales_tax+flow.corporate_tax),
                public_spending=int(flow.benefits+flow.credits+flow.get("procurement",0)+flow.get("public_interest",0)),
                wages_pct=100*int(flow.payroll)/value_added if value_added>0 else None,
                basket=float(flow.consumption/max(1,flow.purchases)),
                average_rent=float(events.rent.sum()/max(1,(events.rent>0).sum())),
                positive_firms=int((firms.groupby("id").profit.sum()>0).sum()),
                active_firms=int(firms.loc[firms.open,"id"].nunique()),
                late=int((outcome.debt>0).sum()), short=int(outcome.ever_short.sum()),
                taxes_paid=int(flow.income_tax+flow.sales_tax+events.emp_fee.sum()))


def incidence(run, a, b):
    pop = run.residents
    homes = pop.home.to_numpy()-1
    sizes = run.people["size"].to_numpy()
    months = 13-run.cfg.start
    base = economic(run.base, run.cfg.start, pop, sizes, a)
    bill = economic(run.law, run.cfg.start, pop, sizes, b)
    per = sizes[homes]
    base_margin = a.margin.to_numpy()[homes]/per
    bill_margin = b.margin.to_numpy()[homes]/per
    change = bill_margin-base_margin
    focal = pop.focal.to_numpy()
    child = pop.child.to_numpy().astype(np.int64)
    senior = pop.senior.to_numpy().astype(np.int64)
    p = run.policy
    personal = (p.dividend+p.child*child+p.senior*senior)*100*months
    personal = personal + direct_extras(run,run.cfg.start,12)
    if int(personal.sum()) != int(b.benefits.sum()) or not np.isclose(change.sum(), (b.margin-a.margin).sum()):
        raise ArithmeticError("Person totals diverged from household settlement")
    cash = b.disposable.to_numpy()[homes]/per
    work_a = a.employed.to_numpy()[homes]
    work_b = b.employed.to_numpy()[homes]
    pay = b.wages.to_numpy()[homes]
    short = b.ever_short.to_numpy()[homes]
    taxes = (b.tax+b.sales_tax+b.emp_fee).to_numpy()[homes]/per

    def aggregate(label, ix):
        focus = ix[focal[ix]]
        c = change[ix]
        worker = len(focus)
        return dict(label=label, n=len(ix), workers=worker, won=int((c>0).sum()),
                    lost=int((c<0).sum()), equal=int((c==0).sum()),
                    base=float(base_margin[ix].mean()), bill=float(bill_margin[ix].mean()),
                    change=float(c.mean()), median=float(np.median(c)), sum=float(c.sum()),
                    recipients=int((personal[ix]>0).sum()), benefits=int(personal[ix].sum()),
                    per_person=float(personal[ix].mean()), income=float(cash[ix].mean()/months),
                    tax=float(taxes[ix].mean()), short=100*float(short[ix].mean()),
                    pay=float(pay[focus].mean()/months) if worker else None,
                    base_job=100*float(work_a[focus].mean()/months) if worker else None,
                    job=100*float(work_b[focus].mean()/months) if worker else None)

    groups = {}
    for key in LEVELS:
        groups[key] = [aggregate(label,ix) for label,ix in pop.groupby(key,observed=True).indices.items()]
    return dict(base=base, bill=bill, groups=groups, all=aggregate("All residents",np.arange(len(pop))),
                **supplement(pop,change,personal),
                months=months, worker_won=int((b.wages>a.wages).sum()),
                worker_lost=int((b.wages<a.wages).sum()),
                gained_work=int((b.employed>a.employed).sum()), lost_work=int((b.employed<a.employed).sum()))
