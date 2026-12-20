"""Lease turnover, limited vacancies, segregated deposits and rent arrears."""
import numpy as np

from .markets import match, options, payment, total_by


def settle_housing(world, rng, rule, funds, gross, model=0):
    h, l = world.h, world.l
    renter = h.tenure == 3
    previous = h.landlord.copy()
    old_escrow = l.escrow.copy()
    old_claim = h.rent_due + h.fees
    anniversary = renter & (h.renewal == rng.month)
    # Voluntary moves at lease expiry. No simulated eviction for nonpayment.
    leave = (anniversary & (previous >= 0) & (old_claim == 0)
             & (rng.get(h.id, "move", 100) < 32))
    continuing = anniversary & (previous >= 0) & ~leave
    increase = np.minimum(l.growth[previous], rule.rent_growth)
    if not hasattr(h, "review_age"):
        h.review_age = 12-h.renewal
    h.review_age += 1
    raised = continuing & (h.review_age >= rule.frequency)
    h.rent += raised * payment(h.rent, increase)
    h.review_age[raised] = 0
    refunded = leave * h.deposit
    h.deposit -= refunded
    h.landlord[leave] = -1
    h.rent[leave] = 0
    funds = funds + refunded
    seeking = renter & (h.landlord < 0)
    existing = np.bincount(h.landlord[h.landlord >= 0], minlength=len(l.id))
    vacant = l.units - existing
    offers = options(h.region, l.region, h.id, rng, "listings", 8)
    asks = l.ask[offers]
    required = payment(asks, np.minimum(rule.deposit, l.desired_deposit[offers]) * 100)
    income_ok = gross[:, None] * 100 >= asks * rule.screen
    liquid = funds[:, None] >= required
    preference = 900_000 - asks - np.abs(h.place[:, None] - l.place[offers])*400 - required//5
    if model==1:
        preference = 900_000 - asks - required/1_000_000
    elif model==2:
        preference = 900_000 - required - asks/1_000_000
    ok = seeking[:, None] & income_ok & liquid
    preference = np.where(ok, preference, -1)
    # Income is used only as a binary screen. Equal eligibility gets a lottery.
    lottery = rng.get(h.id, "lease lottery", 1_000_000)
    matching = match(h.id, offers, preference, np.broadcast_to(lottery[:, None], offers.shape), vacant)
    assigned = matching.partner >= 0
    h.renewal[assigned] = rng.month
    h.review_age[assigned] = 0
    h.landlord[assigned] = matching.partner[assigned]
    leased = h.landlord >= 0
    h.rent[assigned] = l.ask[h.landlord[assigned]]
    paid_in = assigned * payment(h.rent, np.minimum(rule.deposit, l.desired_deposit[h.landlord]) * 100)
    funds -= paid_in
    h.deposit += paid_in
    l.escrow = total_by(h.landlord, h.deposit, len(l.id))
    owed = h.rent_due + h.rent
    rent_paid = np.minimum(funds, owed)
    funds -= rent_paid
    new_late = np.minimum(h.rent, owed - rent_paid)
    h.rent_due = owed - rent_paid
    prior_fees_paid = np.minimum(funds, h.fees)
    funds -= prior_fees_paid
    fee = rule.late * (new_late > 0) * np.maximum(5000, payment(new_late, 500))
    h.fees += fee - prior_fees_paid
    short_stay = renter & ~leased
    # Emergency accommodation is purchased from the external sector.
    outside = np.where(short_stay, np.maximum(145_000, h.home_cost*12//10),
                       np.where(renter, 0, h.home_cost))
    occupied = existing + matching.filled
    cash_rent = total_by(h.landlord, rent_paid + prior_fees_paid, len(l.id))
    billed = total_by(h.landlord, h.rent + fee, len(l.id))
    owners = dict(id=l.id, units=l.units, occupied=occupied, applicants=matching.applicants,
                  signed=matching.filled, ask=l.ask.copy(), collected=cash_rent,
                  escrow=l.escrow, upkeep=l.expenses, profit=cash_rent-l.expenses,
                  claims=total_by(h.landlord, h.rent_due+h.fees, len(l.id)),
                  billed=billed, escrow_delta=l.escrow-old_escrow)
    if np.any(occupied > l.units) or occupied.sum() != leased.sum():
        raise ArithmeticError("Overbooked rental unit")
    if np.any(old_claim + h.rent + fee - rent_paid - prior_fees_paid != h.rent_due + h.fees):
        raise ArithmeticError("Invalid rent receivables")
    escrow_move = total_by(h.landlord, paid_in, len(l.id))-total_by(previous, refunded, len(l.id))
    if np.any(owners["escrow_delta"] != escrow_move):
        raise ArithmeticError("Misallocated lease deposit")
    has_vacancy = (offers >= 0) & (vacant[offers] > 0)
    reason = np.select([~seeking, assigned, ~has_vacancy.any(axis=1),
                        ~(income_ok & has_vacancy).any(axis=1), ~(ok & has_vacancy).any(axis=1)],
                       [0, 1, 2, 3, 4], default=5)
    l.ask = np.clip(payment(l.ask, np.where(occupied >= l.units, 10065, 9870)), 70_000, 410_000)
    return dict(landlord=h.landlord.copy(), rent=h.rent.copy(), rent_paid=rent_paid, fee=fee,
                prior_fees_paid=prior_fees_paid, rent_due=h.rent_due.copy(), fee_due=h.fees.copy(),
                outside_home=outside, escrow=h.deposit.copy(), escrow_in=paid_in, escrow_out=refunded,
                seeking=seeking, temp=short_stay, lease_outcome=reason, leases=matching.eligible,
                first_landlord=matching.preferred), owners, funds


LEASE = ["Continuing lease or owner", "New lease signed", "No vacancy in search",
         "Income screen", "Insufficient deposit", "Outcompeted for available units"]
