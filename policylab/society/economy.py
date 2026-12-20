"""Link all-adult employment and the household ledger to the settled survey economy."""
from functools import lru_cache
import json

import numpy as np

from ..state.regions import ACTIVE
from ..state.programs import amount, compile_rules
from .property import totals
from .choices import CAREER


@lru_cache(maxsize=1)
def age_rates():
    data = json.loads((ACTIVE.people / "evidence.json").read_text(encoding="utf-8"))
    return np.array([round(group["job"]["mean"] * 100) if group["job"] else 0
                     for group in data["groups"]["age"]])


def rates(age):
    return age_rates()[np.searchsorted([18,25,35,45,55,65,75],age,side="right")]


def opening_employment(p, primary, rng):
    """Keep actual focal jobs. Impute other earners to match age-specific ACS totals."""
    band = np.searchsorted([18,25,35,45,55,65,75],p.age,side="right")
    choices = rng.get(p.id, "additional earners", 2**40)
    for i, rate in enumerate(age_rates()):
        group = band == i
        need = round(int(group.sum()) * int(rate) / 10000) - int(p.work[group].sum())
        eligible = np.flatnonzero(group & ~primary)
        if need > 0:
            p.work[eligible[np.argsort(choices[eligible])[:need]]] = True


class Economy:
    """Labor supply and eligibility, prior to matching to actual monthly employers."""
    def __init__(self, run, branch, panel, p):
        self.program = compile_rules(run.program if branch else "")
        self.job_bias = np.array([d.jobs for d in run.layout.districts])
        self.jobs = int(p.work.sum())
        self.demand = 1.
        self.spending = 0
        self.public = int(panel.ledger.treasury.sum()//100)
        self.initial_public = self.public
        self.economic_law = {}
        if branch:
            for k in ("wage", "income", "rent_growth", "child", "dividend", "senior", "business", "sharing", "hiring"):
                self.economic_law[k] = getattr(run.policy, k)

    def hire(self, p, h, rng, floor):
        active = p.alive & (p.age >= 18)
        if hasattr(p,"timeLeft"):
            active &= p.timeLeft>0
        typical = rates(p.age)
        # Economic demand starts at the December employment level for the full
        # population. Demography and consumption move the available jobs.
        target = float(typical[active].sum()) / 10000
        expected = (.58 * self.jobs + .42 * target) * self.demand
        vacancy_count = max(0, round(expected))
        # Reservation and hiring depend on skills, the past job, offer and cost.
        cost = np.maximum(0, floor - p.potential) // 14
        advantage = (p.craft-50)*9 + (p.status-3)*90 + self.job_bias[h.region[p.home]]
        chance = .60 * typical + .40 * p.work * 10000 + advantage - cost + (p.plan==CAREER)*500
        score = chance - rng.get(p.id, "labor", 10000)
        candidates = np.flatnonzero(active & (score > 0))
        if len(candidates) > vacancy_count:
            selected = np.argpartition(-score[candidates], vacancy_count)[:vacancy_count]
            candidates = candidates[selected]
        p.work[:] = False
        p.work[candidates] = True
        self.jobs = len(candidates)
        self.capacity = vacancy_count

    def close(self, spending, homes):
        per_home = spending / max(1, homes)
        if self.spending:
            self.demand = 1 + .10*np.tanh(per_home/max(1, self.spending)-1)
        self.spending = per_home

    def formulas(self, h, p, units, seniors, wages):
        """Continue supported 2026 household schedules over the new roster."""
        aid = np.zeros_like(h.gross)
        levy = aid.copy()
        if not self.program:
            return aid, levy
        working = totals(p.home, p.work.astype(int), len(h.live))
        amounts = dict(child=h.kids, senior=seniors, resident=h.adults+h.kids, worker=working)
        from .property import SELF, FREE
        tenant = h.live & ~np.isin(units.title(h), (SELF,FREE))
        env = dict(income=h.gross/12, wages=wages/12, people=h.adults+h.kids,
                   children=h.kids, seniors=seniors, employed=working>0, renter=tenant,
                   cash=h.cash, rent=units.rent[h.unit]*tenant, debt=h.arrears)
        for month in range(1,13):
            for target, recipients in amounts.items():
                aid += amount(self.program,target,dict(env,month=month))*recipients
            levy += amount(self.program,"levy",dict(env,month=month))*h.live
        return aid//100, levy//100
