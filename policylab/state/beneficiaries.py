"""Paired household outcomes, grouped by roles fixed before the experiment."""
import numpy as np
from .inputs import TIERS

MONEY = ("margin", "disposable", "wages", "profit_pay", "other_income", "benefits", "taxes", "housing", "needs",
         "funds", "debt", "company_capital", "company_result", "rental_result", "owner_pay")


def categories(people):
    company = people.company_count.gt(0).to_numpy()
    rental = people.rental_count.gt(0).to_numpy()
    worker = people.labor.ne("Outside modeled jobs").to_numpy()
    owner = company | rental
    return {
        "roles": [("Worker only", worker & ~owner), ("Worker and owner", worker & owner),
                  ("Owner only", ~worker & owner), ("Neither role", ~worker & ~owner)],
        "assets": [("Company stake", company & ~rental), ("Rental portfolio", rental & ~company),
                   ("Both assets", rental & company), ("No stake", ~owner)],
        **{k: [(name, people[k].eq(name).to_numpy()) for name in
               (TIERS if k == "income" else sorted(people[k].unique()))]
           for k in ("income", "tenure", "liquidity", "family", "district")}
    }


def example_ids(people):
    result = {}
    for label, mask in categories(people)["roles"]:
        ix = np.flatnonzero(mask)
        if len(ix):
            result[label] = int(people.id.iat[ix[0]])
    return result


def fifth(values):
    """Keep tied balances together at the middle of the ranks they occupy."""
    ranks = values.rank(method="average").to_numpy()
    return np.ceil(5 * ranks / len(values)).astype(np.int8)


def resources(run, totals, side, lo, hi, opening_rank):
    """Physical purchasing power and movement in the distribution of net funds."""
    fields = {k: totals[k].to_numpy() for k in (*MONEY, "ever_short")}
    fields["liquid"] = np.maximum(0, fields["funds"])
    fields["rank_change"] = fifth(totals.funds) - opening_rank
    fields["real"] = None
    prices = [r["prices"] for r in run.indicators[side][lo-1:hi]]
    if all(prices):
        panel = (run.base, run.law)[side]
        # The indicator builder verifies stable household order in every month.
        cash = panel.households.disposable.to_numpy().reshape(12, -1)[lo-1:hi]
        fields["real"] = (cash * (100 / np.asarray(prices))[:, None]).mean(axis=0)
    return fields


def distribution(run, a, b, lo, hi):
    people = run.people
    opening_rank = fifth(people.opening_cash + people.opening_escrow)
    current = resources(run, a, 0, lo, hi, opening_rank)
    frames = (current, current if a is b else resources(run, b, 1, lo, hi, opening_rank))
    denominators = [(int(x["disposable"].sum()), int(x["liquid"].sum())) for x in frames]
    sizes = people["size"].to_numpy()
    units = people.rental_units.to_numpy()
    stakes = people.company_count.to_numpy()
    ids = people.id.to_numpy()

    def group(label, mask):
        result = dict(label=label, homes=int(mask.sum()), residents=int(sizes[mask].sum()),
                      units=int(units[mask].sum()), stakes=int(stakes[mask].sum()),
                      example=int(ids[mask][0]))
        paths = []
        for x, (income, funds) in zip(frames, denominators):
            row = {k:int(x[k][mask].sum()) for k in MONEY}
            row["short"] = int(x["ever_short"][mask].sum())
            row["positive"] = int((x["margin"][mask] > 0).sum())
            gross = sum(row[k] for k in ("wages","other_income","benefits","owner_pay","profit_pay"))
            n = result["homes"]
            residents = result["residents"]
            moved = x["rank_change"][mask]
            row.update(
                income_share_pct=100 * row["disposable"] / income if income else None,
                funds_share_pct=100 * int(x["liquid"][mask].sum()) / funds if funds else None,
                tax_burden_pct=100 * row["taxes"] / gross if gross else None,
                transfers_monthly=row["benefits"] / (hi-lo+1) / residents,
                purchasing_monthly=float(x["real"][mask].sum()) / residents if x["real"] is not None else None,
                moved_up_pct=100 * int((moved > 0).sum()) / n,
                moved_down_pct=100 * int((moved < 0).sum()) / n,
                secure_pct=100 * (n-row["short"]) / n,
            )
            row["retained"] = row["company_result"]+row["rental_result"]-row["owner_pay"]
            row["median"] = float(np.median(x["margin"][mask]))
            paths.append(row)
        before, after = [x["margin"][mask] for x in frames]
        change = after-before
        return dict(**result, paths=paths, won=int((change>0).sum()), lost=int((change<0).sum()),
                    gain=int(change.clip(min=0).sum()), loss=int(-change.clip(max=0).sum()),
                    crossedUp=int(((before<0)&(after>=0)).sum()),
                    crossedDown=int(((before>=0)&(after<0)).sum()),
                    medianChange=float(np.median(change)))

    total = group("All households", np.ones(len(people), dtype=bool))
    groups = {k:[group(label, mask) for label, mask in values if mask.any()]
              for k, values in categories(people).items()}
    outside = []
    for side, panel in enumerate((run.base, run.law)):
        firms = panel.firms
        entrants = firms[firms.entrant & (firms.lead_home==0) & firms.month.between(lo,hi)]
        row = total["paths"][side]
        omitted = dict(profit=int(entrants.profit.sum()),
                       capital=int(entrants.capital[entrants.month==hi].clip(lower=0).sum()))
        outside.append(omitted)
        led = panel.ledger[panel.ledger.month.between(lo,hi)]
        if (row["retained"] + row["owner_pay"] + omitted["profit"] !=
                int(led.company_profit.sum()+led.rental_profit.sum())
                or row["owner_pay"] != int(led.owner_pay.sum())
                or row["company_capital"] + omitted["capital"] !=
                int(firms.capital[firms.month==hi].clip(lower=0).sum())):
            raise ArithmeticError("Inconsistent claims on business accounts")
    return dict(total=total, groups=groups, outside=outside)
