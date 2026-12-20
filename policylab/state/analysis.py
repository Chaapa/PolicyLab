"""Paired distribution, access, cash flows and concentration. All money in cents."""
from dataclasses import asdict
import numpy as np
import pandas as pd

from .inputs import TIERS
from .policy import BASE
from .welfare import incidence
from .periods import monthly_outcomes
from .beneficiaries import example_ids
from .personal import agent_summary, personal_journal
from .precision import snapshot
from .production import production_summary

GROUPS = ["income", "tenure", "labor", "family", "liquidity", "district"]
OUTCOMES = {"margin": 1, "disposable": 1, "equity": 1, "employed": 1, "missed": -1, "temp": -1,
            "debt": -1}


def measures(panel, start):
    h = panel.households
    selected = h[h.month >= start]
    grouped = selected.groupby("id", sort=True)
    total = grouped[["margin", "disposable", "employed", "missed", "temp", "seeking", "leave",
                     "wages", "rent", "fee", "child_payment", "tax", "sales_tax", "unmet", "benefits",
                     "emp_fee","dividend","senior_payment"]].sum()
    total["ever_short"] = (total.missed > 0).astype(int)
    total["lease_won"] = (selected.lease_outcome == 1).groupby(selected.id).sum()
    total["first_job"] = ((selected.job >= 0) & (selected.job == selected.first_employer)).groupby(selected.id).sum()
    return total.join(grouped[["cash", "debt", "equity"]].last())


def sign_counts(delta):
    vals = np.asarray(delta)
    return dict(won=int((vals > 0).sum()), lost=int((vals < 0).sum()), tied=int((vals == 0).sum()))


def effect(a, b, good=1):
    if not a.index.equals(b.index):
        raise ValueError("Unpaired population")
    delta = b-a
    return dict(**sign_counts(good*delta), base=float(a.mean()), law=float(b.mean()),
                median=float(delta.median()), material=sign_counts(np.where(abs(delta) >= 10000, good*delta, 0)),
                change=float(delta.mean()), total=int(delta.sum()),
                gains=int(delta[delta > 0].sum()), losses=int(-delta[delta < 0].sum()))


def distribution(meta, a, b, months):
    rows = []
    strata = [("all", "All households", meta.index)]
    for field in GROUPS:
        groups = meta.groupby(field, sort=True).groups
        labels = [x for x in TIERS if x in groups] if field == "income" else list(groups)
        strata.extend((field, label, groups[label]) for label in labels)
    for field, label, ids in strata:
        left, right = a.loc[ids], b.loc[ids]
        eligible = int((meta.loc[ids, "labor"] != "Outside modeled jobs").sum()) * months
        sizes = np.sqrt(meta.loc[ids, "size"])
        row = dict(field=field, group=label, n=len(ids), worker_months=eligible)
        for key, good in OUTCOMES.items():
            row[key] = effect(left[key], right[key], good)
        for name, g in (("base", left), ("law", right)):
            searches = int(g.seeking.sum())
            row[name] = dict(
                short_pct=100*float(g.ever_short.mean()),
                buffer=float((g.margin / sizes).mean())/months,
                accepted_pct=100*float(g.employed.sum())/eligible if eligible else None,
                first_pct=100*float(g.first_job.sum())/eligible if eligible else None,
                lease_pct=100*float(g.lease_won.sum())/searches if searches else None,
                lease_searches=searches,
                cash=float(g.cash.mean()), debt=float(g.debt.mean()),
                net_income=float(g.disposable.mean())/months)
        rows.append(row)
    return rows


def actors(run):
    result = []
    for group in ("Small employers", "Larger employers", "Landlords"):
        def get(panel):
            if group == "Landlords":
                data = panel.landlords
            else:
                data = panel.firms
                data = data[(~data.entrant) & (data.small == (group == "Small employers"))]
            return data[data.month >= run.cfg.start].groupby("id").profit.sum()
        a, b = get(run.base), get(run.law)
        if len(a):
            result.append(dict(group=group, n=len(a), **effect(a, b)))
    return result


def sector(panel, start):
    led = panel.ledger
    totals = led[led.month >= start].sum()
    f = panel.firms
    last = f[f.month == 12]
    share = last.revenue / max(1, last.revenue.sum())
    bids = panel.households
    seeking = bids[(bids.month >= start) & bids.seeking]
    return dict(
        jobs=int(led.jobs.iloc[-1]), job_months=int(totals.jobs), short=int(led.short.iloc[-1]),
        rent_late=int(led.rent_late.iloc[-1]), temporary=int(led.homeless_temp.iloc[-1]),
        retail_hhi=round(float((share**2).sum())*10_000, 2) if last.revenue.sum() else None,
        firms=int((~last.closed).sum()), entrants=int(last.entrant.sum()), closed=int(last.closed.sum()),
        competed=int(totals.outbid), lease_won=int(totals.contracts),
        lease_denied=int((seeking.lease_outcome > 1).sum()),
        by_reason={str(i): int((seeking.lease_outcome == i).sum()) for i in range(1, 6)},
        companies=int(totals.company_profit), landlords=int(totals.rental_profit),
        **{key: int(totals[key]) for key in ["treasury", "leave_fund", "owner_pay", "profit_pay",
            "income_tax", "sales_tax", "corporate_tax", "credits", "child_outlay", "payroll", "net",
            "benefits","resident_outlay","worker_outlay","senior_outlay","consumption","exports","inputs","disposable",
            "rent_collected","worked","purchases","households","external","deposits"]})


def summarize(run):
    cfg = run.cfg
    a, b = [measures(panel, cfg.start) for panel in (run.base, run.law)]
    meta = run.people.set_index("id")
    diff = b-a
    if not a.index.equals(meta.index) or not meta.index.is_unique:
        raise ValueError("Invalid matched IDs")
    examples = {}
    for label, indicator in [
        ("Lost work", diff.employed < 0), ("Gained work", diff.employed > 0),
        ("Lower rent", diff.rent < 0), ("Avoided a shortfall", diff.ever_short < 0),
        ("New shortfall", diff.ever_short > 0), ("Higher margin", diff.margin > 0),
        ("Lower margin", diff.margin < 0), ("Unchanged margin", diff.margin == 0)]:
        if indicator.any():
            sub = diff[indicator].margin.sort_values(kind="stable")
            examples[label] = int(sub.index[len(sub)//2])
    examples.update(example_ids(run.people))
    agents = agent_summary(run)
    if agents:
        examples.update({label: row["home"] for label,row in agents["examples"].items()})
    return dict(config=asdict(cfg), program=run.program, policy=asdict(run.policy), baseline=asdict(BASE),
                agents=agents, sample=snapshot(run), industry=production_summary(run),
                groups=distribution(meta, a, b, 13-cfg.start), actors=actors(run), examples=examples,
                society=incidence(run, a, b),
                new_short=int((diff.ever_short > 0).sum()), avoided=int((diff.ever_short < 0).sum()),
                higher_pay_lost_work=int(((diff.wages > 0) & (diff.employed < 0)).sum()),
                labor_pool=int((meta.labor != "Outside modeled jobs").sum()),
                firms_start=int((~run.base.firms.entrant & (run.base.firms.month==1)).sum()),
                landlords=int(run.base.landlords.id.nunique()),
                baseline_totals=sector(run.base, cfg.start), policy_totals=sector(run.law, cfg.start),
                monthly_outcomes=monthly_outcomes(run),indicators=run.indicators,
                timelines=[p.ledger.to_dict("records") for p in (run.base, run.law)],
                max_error=max(int(p.ledger[["residual", "household_error"]].abs().max().max())
                              for p in (run.base, run.law)))


def trace(run, hid):
    if not 1 <= hid <= len(run.people):
        raise ValueError("Unknown synthetic household")
    profile = run.people.loc[run.people.id == hid].iloc[0].to_dict()
    paths = []
    for panel in (run.base, run.law):
        rows = panel.households[panel.households.id == hid].to_dict("records")
        firms = panel.firms.set_index(["month", "id"])
        # Show actual recipients of contested positions. A shared target
        # alone does not establish that one worker caused another to lose.
        by_month = panel.households.groupby("month")
        for row in rows:
            peers = by_month.get_group(row["month"])
            row["rivals"] = []
            if row["first_employer"] >= 0:
                target = firms.loc[(row["month"], row["first_employer"])]
                row["firm_apps"] = int(target.applicants)
                row["firm_slots"] = int(target.vacancies)
                if row["job"] != row["first_employer"]:
                    hired = peers.loc[peers.job.eq(row["first_employer"]), "id"]
                    row["rivals"].append(dict(kind="job", target=row["first_employer"],
                                              count=len(hired), ids=hired.head(3).tolist()))
            if row["first_landlord"] >= 0 and row["first_landlord"] != row["landlord"]:
                signed = peers.loc[peers.lease_outcome.eq(1)
                                   & peers.landlord.eq(row["first_landlord"]), "id"]
                row["rivals"].append(dict(kind="lease", target=row["first_landlord"],
                                          count=len(signed), ids=signed.head(3).tolist()))
        paths.append(rows)
    members=run.residents.loc[run.residents.home==hid].to_dict("records")
    businesses = run.base.firms[(run.base.firms.month==1)&~run.base.firms.entrant]
    units = run.base.landlords[run.base.landlords.month==1]
    positions = [dict(kind="Company", id=int(r.id)+1, percent=70 if r.lead_home==hid else 30)
                 for r in businesses.itertuples() if hid in (r.lead_home,r.partner_home)]
    positions += [dict(kind="Rental operator", id=int(r.id)+1, percent=100, units=int(r.units))
                  for r in units.itertuples() if r.lead_home==hid]
    return dict(profile=profile, members=members, paths=paths, positions=positions,
                decisions=personal_journal(run,hid))
