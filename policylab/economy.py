"""Monthly clearing and reconciliation for both the fixtures and the experiment."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

from .lenders import Firm, allocate, initial_firms
from .population import draw, shocks
from .rules import Config, Product, Scenario, capped, fee, next_month


@dataclass
class World:
    state: pd.DataFrame
    firms: list[Firm]

    @classmethod
    def open(cls, hh, cfg):
        s = hh[["household_id", "initial_cash"]].rename(columns={"initial_cash": "cash"})
        for col in ("principal", "fee_due", "unpaid", "late_due", "lender", "issued"):
            s[col] = 0
        return cls(s.reset_index(drop=True), initial_firms(cfg))

    def fork(self):
        return deepcopy(self)


WHY = {
    0: "Available, another action scored as well or better",
    1: "Outlet closed to new loans",
    2: "Outside the outlet's service area",
    3: "Alternative product unavailable",
    4: "An earlier contract is still overdue",
    5: "No remaining gap",
    6: "Below minimum amount or income limit",
    7: "Application lost the funding lottery",
    8: "Funded at the lowest available score",
}
INF = 10**15


def choose(hh, gap, overdue, budget, firms, day, cap, cfg):
    ids = hh.household_id.to_numpy()
    n = len(ids)

    def carry(amount):
        return (amount * cfg.gap_weight_bp + 5000) // 10_000 + (amount > 0) * cfg.late_fee

    no_loan = carry(gap)
    offers = []
    for f in firms:
        bridge = f.product == Product.BRIDGE
        active = f.product != Product.EXIT
        limit = cfg.bridge_limit if bridge else cfg.flex_limit
        amount = np.minimum(np.minimum(gap, limit), budget // 4)
        charge = fee(amount, f.product, day, cap, cfg) if active else np.zeros(n, dtype=int)
        access = hh.flex_score.to_numpy() < cfg.flex_access_pct
        reason = np.select(
            [np.full(n, not active), ~hh[f"reach_{f.id}"].to_numpy(), ~access & (not bridge),
             overdue, gap == 0, amount < cfg.minimum],
            [1, 2, 3, 4, 5, 6], default=0,
        )
        amount = np.where(reason == 0, amount, 0)
        charge = np.where(reason == 0, charge, 0)
        score = np.where(reason == 0, charge + cfg.hassle + carry(gap - amount), INF)
        offers.append((amount, charge, score, reason))

    # First choices form a single batch. Rationed applicants may try the other outlet.
    scores = np.stack([no_loan] + [o[2] for o in offers])
    chosen = np.zeros(n, dtype=np.int64)
    new = np.zeros_like(chosen)
    billed = np.zeros_like(chosen)
    room = {f.id: f.capital - f.principal for f in firms}
    for round_id in range(len(firms)):
        want = scores.argmin(axis=0)
        if not np.any((want > 0) & (chosen == 0)):
            break
        for f, (amount, charge, _, reason) in zip(firms, offers):
            j = f.id
            request = (want == j) & (chosen == 0)
            priority = draw(cfg.seed, ids, day.isoformat(), f"lottery_{j}", round_id)
            ok = allocate(request, amount, room[j], priority, ids)
            room[j] -= int(amount[ok].sum())
            rejected = request & ~ok
            reason[rejected] = 7
            scores[j, rejected] = INF
            chosen[ok] = j
            reason[ok] = 8
            new[ok] = amount[ok]
            billed[ok] = charge[ok]
    details = {"carry_score": no_loan}
    for f, (amt, price, score, why) in zip(firms, offers):
        for label, values in (("offer", amt), ("price", price), ("score", np.where(score == INF, -1, score)),
                              ("reason", why)):
            details[f"{label}_{f.id}"] = values
    return chosen, new, billed, details


def reconcile(e: pd.DataFrame, firm_rows: list[dict]) -> dict:
    """Check individual stocks before summing. Opposing errors cannot cancel."""
    checks = {
        "cash": e.cash0 + e.income + e.transfers + e.gift + e.loan - e.tax - e.bills_paid
                - e.principal_paid - e.fees_paid - e.late_paid - e.cash,
        "principal": e.principal0 + e.loan - e.principal_paid - e.principal,
        "fees": e.fee_due0 + e.charge - e.fees_paid - e.fee_due,
        "bills": e.unpaid0 + e.essentials + e.shock - e.bills_paid - e.unpaid,
        "late": e.late_due0 + e.penalty - e.late_paid - e.late_due,
    }
    residuals = {k + "_error": int(v.abs().max()) for k, v in checks.items()}
    for key in ("cash", "principal", "fee_due", "unpaid", "late_due", "bills_paid", "fees_paid",
                "principal_paid", "late_paid", "loan", "gift"):
        if (e[key] < 0).any():
            raise ArithmeticError(f"Negative {key}")
    if ((e.principal_paid > e.principal0) | (e.fees_paid > e.fee_due0)
            | (e.late_paid > e.late_due0) | ((e.loan > 0) & (e.overdue > 0))).any():
        raise ArithmeticError("Invalid repayment or overlapping loan")
    hh_delta = int((e.cash - e.cash0).sum())
    firm_delta = sum(f["cash_delta"] for f in firm_rows)
    outside = int((e.bills_paid + e.late_paid + e.tax - e.transfers - e.income - e.gift).sum())
    outside += sum(f["cost"] for f in firm_rows)
    residuals["sector_error"] = abs(hh_delta + firm_delta + outside)
    if any(residuals.values()):
        raise ArithmeticError(f"Ledger imbalance {residuals}")
    return dict(**residuals, household_delta=hh_delta, lender_delta=firm_delta,
                external_delta=outside, min_cash=int(e.cash.min()),
                min_capital_left=min(r["capital"] - r["principal"] for r in firm_rows),
                households=len(e))


def step(hh: pd.DataFrame, world: World, day: date, scenario: Scenario, cfg: Config,
         inputs=None):
    """Advance exactly one month. First-of-month loans mature the following first."""
    if not np.array_equal(hh.household_id, world.state.household_id):
        raise ValueError("Mismatched state and household IDs")
    s = {k: world.state[k].to_numpy() for k in world.state if k != "household_id"}
    x = shocks(hh, day, cfg) if inputs is None else inputs
    net = x["income"] + x["transfers"] - x["tax"]
    available = s["cash"] + net
    principal_paid = np.minimum(s["principal"], available)
    available = available - principal_paid
    fees_paid = np.minimum(s["fee_due"], available)
    available -= fees_paid
    overdue = s["principal"] + s["fee_due"] - principal_paid - fees_paid
    late_paid = np.minimum(s["late_due"], available)
    available -= late_paid
    bills = s["unpaid"] + x["essentials"] + x["shock"]
    need = np.maximum(0, bills - available)
    gift = np.minimum(need, x["gift_limit"])
    gap = need - gift

    firm_rows = []
    for f in world.firms:
        menu = f.publish(scenario, day, cfg)
        servicing = s["lender"] == f.id
        paid_p = int(principal_paid[servicing].sum())
        paid_f = int(fees_paid[servicing].sum())
        f.principal -= paid_p
        f.receivable -= paid_f
        firm_rows.append(dict(firm_id=f.id, capital=f.capital, principal_paid=paid_p,
                              fees_paid=paid_f, room=f.capital - f.principal, **menu))
    chosen, loan, charge, choices = choose(hh, gap, overdue > 0, net, world.firms,
                                            day, capped(scenario, day, cfg), cfg)
    bills_paid = np.minimum(bills, available + gift + loan)
    unpaid = bills - bills_paid
    penalty = (unpaid > 0) * cfg.late_fee
    closing = dict(
        household_id=hh.household_id.to_numpy(),
        cash=available + gift + loan - bills_paid,
        principal=s["principal"] - principal_paid + loan,
        fee_due=s["fee_due"] - fees_paid + charge,
        unpaid=unpaid, late_due=s["late_due"] - late_paid + penalty,
        lender=np.where(overdue > 0, s["lender"], chosen),
        issued=np.where(overdue > 0, s["issued"], (loan > 0) * (day.year * 100 + day.month)),
    )
    product_code = np.zeros(len(hh), dtype=np.int8)
    for f, row in zip(world.firms, firm_rows):
        funded = chosen == f.id
        product_code[funded] = 1 if f.product == Product.BRIDGE else 2
        n = int(funded.sum())
        issued = int(loan[funded].sum())
        f.principal += issued
        f.receivable += int(charge[funded].sum())
        owned = closing["lender"] == f.id
        if not (0 <= f.principal <= f.capital and f.principal == closing["principal"][owned].sum()
                and f.receivable == closing["fee_due"][owned].sum()):
            raise ArithmeticError(f"Funding limit or contract mismatch at outlet {f.id}")
        # A revolving principal facility and separate operating account.
        overhead = f.fixed if f.product != Product.EXIT else 0
        funding = (f.principal * cfg.funding_bp + 5000) // 10_000
        cost = n * f.cost(f.product) + overhead + row["change"] + funding
        profit = row["fees_paid"] - cost
        f.treasury += profit
        if f.product != Product.EXIT:
            f.volume = max(1, (2 * f.volume + n) // 3)
        row.update(contracts=n, issued=issued, principal=f.principal, fee_due=f.receivable,
                   cost=cost, funding=funding, fixed=overhead, profit=profit, treasury=f.treasury,
                   cash_delta=row["principal_paid"] - issued + profit,
                   denied=int((choices[f"reason_{f.id}"] == 7).sum()))

    events = pd.DataFrame(dict(
        **{k + "0": v for k, v in s.items()}, **x,
        principal_paid=principal_paid, fees_paid=fees_paid, late_paid=late_paid,
        overdue=overdue, gift=gift, gap=gap, loan=loan, charge=charge, bills_paid=bills_paid,
        penalty=penalty, product_code=product_code, **choices, **closing,
    ))
    check = reconcile(events, firm_rows)
    world.state = pd.DataFrame(closing)
    period = day.strftime("%Y-%m")
    events.insert(0, "period", period)
    events.insert(1, "due_date", next_month(day).isoformat())
    for row in [check, *firm_rows]:
        row["period"] = period
    return events, firm_rows, check
