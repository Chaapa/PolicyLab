"""Cohort and calendar-year views derived from household journals."""
import numpy as np
import pandas as pd

from .rules import Product

ACCOUNT_FIELDS = ["period", "household_id", "issued0", "issued", "due_date", "loan", "charge",
                  "lender", "product_code", "principal_paid", "fees_paid", "income", "transfers",
                  "tax", "unpaid", "late_paid", "overdue", "cash", "principal", "fee_due"]


def contracts(e):
    """Match servicing to the old contract, even on a day with a second origination."""
    key = ["household_id", "vintage"]
    opened = e.loc[e.loan > 0, ["household_id", "issued", "lender", "product_code",
                                "period", "due_date", "loan", "charge"]].copy()
    opened.rename(columns={"issued": "vintage"}, inplace=True)
    opened["issue_date"] = opened.period + "-01"
    opened["product"] = opened.product_code.map({1: Product.BRIDGE.value, 2: Product.FLEX.value})
    opened.drop(columns=["period", "product_code"], inplace=True)
    payments = e.loc[e.issued0 > 0, ["household_id", "issued0", "period", "overdue",
                                    "principal_paid", "fees_paid"]].copy()
    payments.rename(columns={"issued0": "vintage"}, inplace=True)
    payments["closed_on"] = (payments.period + "-01").where(payments.overdue.eq(0))
    paid = payments.groupby(key, as_index=False).agg(
        principal_paid=("principal_paid", "sum"), fees_paid=("fees_paid", "sum"),
        closed_on=("closed_on", "last"))
    result = opened.merge(paid, on=key, how="outer", validate="one_to_one")
    for field in ("principal_paid", "fees_paid"):
        result[field] = result[field].fillna(0).astype("int64")
    result["closed"] = result.closed_on.notna()
    result["outstanding"] = result.loan - result.principal_paid
    result["uncollected"] = result.charge - result.fees_paid
    if (result.loan.isna().any() or (result[["outstanding", "uncollected"]] < 0).any().any()
            or (result.closed != (result.outstanding + result.uncollected == 0)).any()):
        raise ArithmeticError("Invalid contract closure or unmatched payment")
    return result


def annual(e, hh):
    year = e.period.str[:4].rename("year")
    g = e.assign(net=e.income + e.transfers - e.tax, missed=(e.unpaid > 0),
                 loans=(e.loan > 0), delinquent=(e.overdue > 0)).groupby(["household_id", year])
    total = g[["net", "missed", "loans", "delinquent", "charge", "fees_paid", "late_paid"]].sum()
    total["repeat"] = total.loans >= 2
    total = total.join(g[["cash", "unpaid", "principal", "fee_due"]].last()).reset_index()
    sizes = total.household_id.map(hh.set_index("household_id")["size"])
    total["equivalized_net_cents"] = np.rint(total.net / np.sqrt(sizes)).astype("int64")
    return total
