"""Synthetic beneficial ownership and stock/flow accounting, in integer cents."""
from dataclasses import dataclass

import numpy as np

from .markets import total_by


@dataclass(frozen=True)
class Register:
    # Zero-based positions in the fixed household table. Entrants are externally held.
    lead: np.ndarray
    second: np.ndarray
    lessor: np.ndarray
    homes: int

    def firms(self, values):
        """Split incumbent amounts 70/30 with the rounding cent going to the lead."""
        values = values[:len(self.lead)]
        junior = np.sign(values) * (np.abs(values)*30//100)
        return total_by(self.lead, values-junior, self.homes) + total_by(self.second, junior, self.homes)

    def rentals(self, values):
        return total_by(self.lessor, values, self.homes)


def register(h, f, l, rng, mode):
    """Choose owners once, before a policy is known. Modes are sensitivity assumptions."""
    n = len(h.id)
    weight = np.ones(n, dtype=np.int64)
    if mode == 1:
        weight += h.cash // 100
    if mode == 2:
        # Exactly the largest tenth by initial liquid cash, ties by stable household ID.
        order = np.argsort(-h.cash, kind="stable")
        weight[order[(n+9)//10:]] = 0
    sums = np.cumsum(weight)
    def pick(ids, label, exclude=None):
        skip = 0 if exclude is None else weight[exclude]
        # Random.get takes a scalar modulus. Independent uniform draws are scaled to each pool.
        draw = rng.get(ids, label, 2**32) / 2**32
        rank = np.floor(draw*(sums[-1]-skip)).astype(np.int64)
        if exclude is not None:
            rank += np.where(rank >= sums[exclude]-skip, skip, 0)
        return np.searchsorted(sums, rank, side="right")

    lead = pick(f.id, "equity lead")
    second = pick(f.id, "equity partner", lead)
    lessor = pick(l.id, "rental principal")
    book = Register(lead, second, lessor, n)
    if np.any(lead == second):
        raise ArithmeticError("Overlapping owners on a single company")
    h.company_count = np.bincount(np.r_[lead, second], minlength=n)
    h.rental_units = book.rentals(l.units)
    h.rental_count = np.bincount(lessor, minlength=n)
    l.balance = np.zeros_like(l.id)
    return book


def distribute(world, companies, rentals, rate):
    """Settle after purchases. Owners can spend the payment starting next month."""
    book, f, l = world.register, world.f, world.l
    count = len(book.lead)
    firm_income, rental_income = companies["profit"], rentals["profit"]
    # Operating capital stays positive after drawing on this month's positive earnings.
    firm_pay = np.minimum(np.maximum(0, firm_income)*rate//100, np.maximum(0, f.capital-1))
    firm_pay[count:] = 0
    founders = companies.get("founder",np.zeros_like(f.id))
    owned = founders>0
    if owned.any():
        # A founder draws 30% from positive earnings only when debt-free, after the reserve.
        eligible = owned & (f.loan==0) & ~f.closed
        firm_pay[eligible] = np.minimum(np.maximum(0,firm_income[eligible])*30//100,
                                        np.maximum(0,f.capital[eligible]-32000*f.staff[eligible]))
    l.balance += rental_income
    rent_pay = np.minimum(np.maximum(0, rental_income)*rate//100, np.maximum(l.balance, 0))
    f.capital -= firm_pay
    l.balance -= rent_pay
    pad = len(f.id)-count
    companies.update(capital=f.capital.copy(), distribution=firm_pay,
                     lead_home=np.pad(book.lead+1, (0,pad)), partner_home=np.pad(book.second+1, (0,pad)))
    rentals.update(balance=l.balance.copy(), distribution=rent_pay, lead_home=book.lessor+1)
    companies["lead_home"][owned] = founders[owned]

    def claims(values):
        return book.firms(values) + total_by(founders-1,values,book.homes)

    profit = claims(firm_income)
    rents = book.rentals(rental_income)
    paid = claims(firm_pay) + book.rentals(rent_pay)
    if (profit.sum() != firm_income[:count].sum()+firm_income[owned].sum() or rents.sum() != rental_income.sum()
            or paid.sum() != firm_pay.sum()+rent_pay.sum()):
        raise ArithmeticError("Ownership allocations failed to reconcile")
    return dict(owner_pay=paid, company_result=profit, rental_result=rents,
                company_capital=claims(f.capital.clip(min=0)))
