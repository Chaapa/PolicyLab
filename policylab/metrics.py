"""All household comparisons use matched IDs and unit sampling weights."""
import numpy as np
import pandas as pd

GROUPS = {"income_group": "Monthly net income", "liquidity": "Cash at the split",
          "housing": "Housing", "region": "Region", "bank": "Bank account"}
OUTCOME_FIELDS = ["household_id", "period", "charge", "penalty", "fees_paid", "late_paid",
                  "loan", "unpaid", "cash", "principal", "fee_due", "late_due", "overdue"]


def period_summary(e):
    gross = e.income + e.transfers - e.tax
    return dict(period=e.period.iloc[0], households=len(e),
                net_income=int(gross.sum()), total_cash=int(e.cash.sum()),
                bridge=int((e.product_code == 1).sum()), flex=int((e.product_code == 2).sum()),
                loans=int((e.loan > 0).sum()), issued=int(e.loan.sum()), charges=int(e.charge.sum()),
                penalties=int(e.penalty.sum()), fees_paid=int(e.fees_paid.sum()),
                principal_paid=int(e.principal_paid.sum()), late_paid=int(e.late_paid.sum()),
                unpaid=int(e.unpaid.sum()), unpaid_hh=int((e.unpaid > 0).sum()),
                unpaid_pct=100 * int((e.unpaid > 0).sum()) / len(e),
                emergency_bills=int(e.shock.sum()), lost_wages=int(e.lost_wages.sum()),
                overdue_hh=int((e.overdue > 0).sum()), open_principal=int(e.principal.sum()),
                open_fees=int(e.fee_due.sum()), open_late=int(e.late_due.sum()),
                applicants=int(((e.loan > 0) | (e.reason_1 == 7) | (e.reason_2 == 7)).sum()),
                single_offer=int(((e.offer_1 > 0) ^ (e.offer_2 > 0)).sum()),
                no_offer=int(((e.gap > 0) & (e.offer_1 == 0) & (e.offer_2 == 0)).sum()))


def outcomes(events: pd.DataFrame) -> pd.DataFrame:
    """Summarize a chronological panel. Never add up monthly arrears balances."""
    d = events.sort_values("period", kind="stable").copy()
    d["cost"] = d.charge + d.penalty
    d["paid"] = d.fees_paid + d.late_paid
    d["loans"] = (d.loan > 0).astype(int)
    d["missed"] = (d.unpaid > 0).astype(int)
    d["delinquent"] = (d.overdue > 0).astype(int)
    g = d.groupby("household_id")
    totals = g[["cost", "paid", "loans", "missed", "delinquent", "charge", "penalty"]].sum()
    totals["any_unpaid"] = (totals.missed > 0).astype(int)
    totals["borrower"] = (totals.loans > 0).astype(int)
    totals["repeat"] = (totals.loans >= 2).astype(int)
    return totals.join(g[["cash", "unpaid", "principal", "fee_due", "late_due"]].last())


def compare(a, b):
    if not a.index.is_unique or not b.index.is_unique or not a.index.equals(b.index):
        raise ValueError("Pairs must cover the same ordered household IDs exactly once")
    delta = b - a
    result = {"households": len(a)}
    for key in ["cost", "paid", "missed", "unpaid", "loans", "cash", "principal",
                "any_unpaid", "borrower", "repeat", "delinquent", "charge", "penalty"]:
        result[key] = dict(base=int(a[key].sum()), policy=int(b[key].sum()),
                           mean_delta=float(delta[key].mean()),
                           lower=int((delta[key] < 0).sum()), higher=int((delta[key] > 0).sum()),
                           same=int((delta[key] == 0).sum()))
        if key in ("any_unpaid", "borrower", "repeat"):
            result[key]["delta_pp"] = 100 * result[key]["mean_delta"]
    result["lower_cost_more_missed"] = int(((delta.cost < 0) & (delta.missed > 0)).sum())
    result["lower_paid_new_shortfall"] = int(((delta.paid < 0) & (delta.any_unpaid > 0)).sum())
    return result


def group_effects(hh, a, b):
    """Fixed pre-reform strata, including households that never took out credit."""
    strata = hh.set_index("household_id").loc[a.index]
    delta = b - a
    rows = []
    for field in GROUPS:
        for label, idx in strata.groupby(field, observed=True).groups.items():
            subset = delta.loc[idx]
            for metric in ("cost", "paid", "any_unpaid", "missed", "unpaid"):
                values = subset[metric].to_numpy()
                rows.append(dict(field=field, group=str(label), metric=metric, n=len(idx),
                                 base=int(a.loc[idx, metric].sum()), policy=int(b.loc[idx, metric].sum()),
                                 mean_delta=float(values.mean()),
                                 lower=int(np.count_nonzero(values < 0)),
                                 same=int(np.count_nonzero(values == 0)),
                                 higher=int(np.count_nonzero(values > 0))))
    return pd.DataFrame(rows)


def examples(a, b):
    diff = b - a
    result = {}
    choices = {"Lower cost and a new shortfall": (diff.cost < 0) & (diff.any_unpaid > 0),
               "Lower cost, more missed months": (diff.cost < 0) & (diff.missed > 0),
               "New shortfall": diff.any_unpaid > 0, "Avoided a shortfall": diff.any_unpaid < 0,
               "Lower cost": diff.cost < 0, "Higher cost": diff.cost > 0,
               "No change": (diff == 0).all(axis=1)}
    for label, mask in choices.items():
        if mask.any():
            result[label] = int(diff.index[mask][0])
    if not result:
        result["First household"] = int(a.index[0])
    return result
