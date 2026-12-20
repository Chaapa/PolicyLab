"""Batched applications to competing employers, landlords and shops."""
from dataclasses import dataclass

import numpy as np

from ..population import draw
from .regions import ACTIVE

NAMESPACE = ACTIVE.code.split("-",1)[-1]


@dataclass(frozen=True)
class Random:
    seed: int
    month: int
    year: int = 2026

    def get(self, ids, kind, n, slot=0):
        return draw(self.seed, ids, f"{NAMESPACE}-{self.year}-{self.month:02}", kind, slot) % n


def options(zones, suppliers, ids, rng, name, k=5, active=None):
    """Offer up to k distinct firms in each local market, without table-order priority."""
    order = np.argsort(suppliers, kind="stable")
    if active is not None:
        order = order[active[order]]
    counts = np.bincount(suppliers[order], minlength=int(zones.max()) + 1)
    sizes = counts[zones]
    starts = (counts.cumsum() - counts)[zones]
    if active is not None:
        # New firms are appended in cohorts. Contiguous windows can then contain
        # only young plants. Draw a distinct local sample for each customer instead.
        slots = np.empty((len(ids),k),dtype=np.int64)
        for j in range(k):
            slot = rng.get(ids,name+" sample",2**32,j) % np.maximum(1,sizes-j)
            for prior in np.sort(slots[:,:j],axis=1).T:
                slot += slot>=prior
            slots[:,j] = np.where(j<sizes,slot,0)
    else:
        first = rng.get(ids, name, 1_000_003)
        slots = (first[:, None] + np.arange(k)) % np.maximum(1, sizes[:, None])
    if not len(order):
        return np.full((len(ids), k), -1, dtype=int)
    indices = order[np.minimum(starts[:, None] + slots, len(order) - 1)]
    return np.where(np.arange(k) < sizes[:, None], indices, -1)


@dataclass
class Allocation:
    partner: np.ndarray
    applicants: np.ndarray
    attempts: np.ndarray
    eligible: np.ndarray
    preferred: np.ndarray

    @property
    def filled(self):
        return np.bincount(self.partner[self.partner >= 0], minlength=len(self.applicants))


def match(ids, choices, utility, priority, capacity):
    """Deferred acceptance. Utilities below zero mean the outside option wins.

    Suppliers keep the highest-priority offers up to capacity. Later applicants
    may displace a tentative match. Ties resolve by stable entity ID.
    """
    if np.any(capacity < 0):
        raise ValueError("Negative market capacity")
    n, k = choices.shape
    valid = (choices >= 0) & (utility >= 0) & (capacity[choices] > 0)
    ranks = np.argsort(-np.where(valid, utility, -1), axis=1, kind="stable")
    ranked = np.take_along_axis(np.where(valid, choices, -1), ranks, axis=1)
    scores = np.take_along_axis(priority, ranks, axis=1)
    partner = np.full(n, -1, dtype=np.int64)
    score = np.zeros(n, dtype=np.int64)
    attempts = np.zeros(n, dtype=np.int64)
    applicants = np.zeros(len(capacity), dtype=np.int64)
    eligible = valid.sum(axis=1)
    while True:
        send = np.flatnonzero((partner < 0) & (attempts < eligible))
        if not len(send):
            break
        partner[send] = ranked[send, attempts[send]]
        score[send] = scores[send, attempts[send]]
        applicants += np.bincount(partner[send], minlength=len(capacity))
        attempts[send] += 1
        pending = np.flatnonzero(partner >= 0)
        order = pending[np.lexsort((ids[pending], -score[pending], partner[pending]))]
        firms = partner[order]
        idx = np.arange(len(order))
        first = np.maximum.accumulate(np.where(np.r_[True, firms[1:] != firms[:-1]], idx, 0))
        partner[order[idx - first >= capacity[firms]]] = -1
    result = Allocation(partner, applicants, attempts, eligible, ranked[:, 0])
    if np.any(result.filled > capacity):
        raise ArithmeticError("A position was allocated twice")
    return result


def total_by(index, amounts, n):
    ok = index >= 0
    totals = np.zeros(n, dtype=np.int64)
    np.add.at(totals, index[ok], amounts[ok])
    return totals


def payment(amount, bp):
    return (amount * bp + 5_000) // 10_000


def workforce(world, cfg, rule, rng, seats, plan=None):
    h, f = world.h, world.f
    ids, fid = h.id, f.id
    # Expected wage bill versus gross value of a filled position. Shops react
    # to their prior sales, past vacancies and an external demand shock.
    demand = rng.get(fid, "orders", 1501) - 750
    bid = np.maximum(rule.wage, f.base_wage + f.raise_bid)
    expected_pay = bid * 150
    cost = expected_pay + ((expected_pay * rule.premium + 10_000) // 20_000) * (f.staff >= 10)
    cost -= (f.staff < 10) * rule.hiring * 100
    value = f.base_wage * 169 + 27_000 + demand * 8 + f.feedback
    reduction = np.clip((cost - value) * 9500 // np.maximum(cost, 1), 0, 9000)
    fraction = np.clip(9850 + demand - reduction + f.feedback // 70, 0, 11_500)
    if world.industry is not None:
        fraction = payment(fraction,world.industry.begin(f,cfg,rng))
    capacity = (seats * fraction + 5000) // 10000
    capacity = np.minimum(capacity, f.max_jobs)
    capacity = np.where(f.closed, 0, capacity)
    proposals = options(h.market, f.market, ids, rng, "employers", 5,
                        ~f.closed if cfg.economy_model==2 else None)
    previous = h.job
    proposals = np.where(proposals == previous[:, None], -1, proposals)
    proposals = np.column_stack((previous, proposals))
    agents = world.agents
    if agents is not None:
        lead = agents.referral
        fresh = (lead >= 0) & (proposals != lead[:, None]).all(axis=1) & (capacity[lead] > 0)
        proposals = np.column_stack((proposals, np.where(fresh, lead, -1)))
    incumbent = (proposals == previous[:, None]) & (proposals >= 0)
    dist = (np.abs(h.place[:, None] - f.place[proposals]) % 23) * 6
    plan = plan or world.memory.plan(h, cfg.behavior_model)
    value_to_worker = bid[proposals] - dist + plan.continuity[:, None] * incumbent - plan.reservation[:, None]
    skill = h.skill
    if agents is not None:
        value_to_worker += payment(bid[proposals], agents.premium[:, None]) + agents.loyalty[:, None]*incumbent
        skill = h.skill + agents.ranking
    value_to_worker = np.where(h.worker[:, None], value_to_worker, -1)
    tie = rng.get(ids, "interview", 10000)
    employer_rank = 1_000_000 * incumbent + 10 * skill[:, None] + tie[:, None] - dist
    if cfg.hiring_model == 1:  # Same applicant draw at every firm, without incumbent advantage.
        employer_rank = np.broadcast_to(tie[:, None], proposals.shape)
    elif cfg.hiring_model == 2:
        employer_rank = skill[:, None] * 100_000 + tie[:, None] - dist
    jobs = match(ids, proposals, value_to_worker, employer_rank, capacity)
    chosen = jobs.partner
    on = chosen >= 0
    moved = chosen != previous
    h.leave_credit[moved] = 0
    h.leave_taken[moved] = 0
    wage = np.where(on, bid[chosen], 0)
    individual = {}
    if agents is not None:
        individual = dict(offer_rate=wage, referral_used=fresh & (chosen == lead))
        wage = wage + payment(wage, agents.premium)
    ill = (rng.get(ids, "illness", 100) < 16) * (8 + 8 * rng.get(ids, "duration", 4))
    scheduled = np.where(on, h.hours, 0)
    absent = np.minimum(scheduled, ill)
    worked = scheduled - absent
    h.leave_credit += worked
    paid_leave = np.minimum(absent, np.maximum(0, np.minimum(rule.sick, h.leave_credit // 30) - h.leave_taken))
    h.leave_taken += paid_leave
    pay = (worked + paid_leave) * wage
    employee_fee = (pay * rule.premium + 10_000) // 20_000
    employer_fee = employee_fee * (f.staff[chosen] >= 10)
    f.raise_bid = np.clip(f.raise_bid + np.where(jobs.filled < capacity, 35, -12), 0, 275)
    h.job = chosen
    return dict(job=chosen, employed=on, wage=wage, hours=worked, absent=absent, leave=paid_leave,
                wages=pay, emp_fee=employee_fee, firm_fee=employer_fee,
                first_employer=jobs.preferred, applications=jobs.attempts,
                job_options=jobs.eligible, moved=moved, **individual), jobs, capacity, bid


def goods(world, rng, funds, rule, staff, bid, model=0, plan=None):
    h, f = world.h, world.f
    ids = h.id
    price = np.maximum(15_000, f.price + (bid - f.base_wage) * 6)
    capacity = (staff * 28 + 5) // 10
    if world.industry is not None:
        capacity = np.minimum(capacity,f.stock//3)
        price = np.maximum(15_000,price+2*(world.industry.quote[f.sector]-10_000))
    offers = options(h.region, f.region, ids, rng, "shops", 8 if world.agents is not None else 6,
                     ~f.closed if world.industry and world.industry.system else None)
    if world.agents is not None:
        offers[~world.agents.scout, 6:] = -1
    gross = price + payment(price, rule.sales)
    travel = np.abs(h.place[:, None] - f.place[offers]) * 42
    distance_cost = travel if plan is None else travel*(100-plan.price_priority[:,None])//100
    utility = 250_000 - gross[offers] - distance_cost
    if model==1:  # Same affordability and seller priorities, prefer the cheapest quote.
        utility = 250_000 - gross[offers] - travel/10000
    elif model==2:
        utility = 250_000 - travel - gross[offers]/250_000
    utility = np.where(gross[offers] <= funds[:, None], utility, -1)
    ranks = rng.get(ids, "checkout", 1_000_000)[:, None] - travel
    sales = match(ids, offers, utility, ranks, capacity)
    shop = sales.partner
    got = shop >= 0
    cost = price[shop] * got
    tax = payment(cost, rule.sales)
    reference = np.min(np.where((offers >= 0) & (capacity[offers] > 0), gross[offers], 999_999), axis=1)
    reference = np.where(reference == 999_999, 30_000 + payment(30_000, rule.sales), reference)
    unmet = (~got) * reference
    f.price = np.clip(f.price + np.where(sales.filled >= capacity, 350, -150), 22_000, 42_000)
    return dict(shop=shop, shopping=cost, sales_tax=tax, unmet=unmet, shop_options=sales.eligible), sales, price
