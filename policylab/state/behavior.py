"""Causal monthly decision state. All preferences are scenario assumptions."""
from dataclasses import dataclass
import numpy as np


@dataclass
class Memory:
    caution: np.ndarray
    unemployed: np.ndarray
    strained: np.ndarray
    tenure: np.ndarray

    @classmethod
    def initial(cls, ids, rng):
        return cls(rng.get(ids, "continuity preference", 101), ids*0, ids*0, ids*0)

    def plan(self, h, adaptive):
        # Decisions only use completed months. Money below is in cents per hour.
        if adaptive:
            pressure = np.minimum(6, self.unemployed + self.strained)
            floor = h.reserve_wage * (100 - 3*pressure)//100
            loyalty = 55 + self.caution + 12*np.minimum(self.tenure, 6)
            savings = np.minimum(self.strained*25, 75)
        else:
            floor, loyalty, savings = h.reserve_wage, h.id*0+145, h.id*0
        return Plan(floor, loyalty, savings, self.unemployed, self.strained, self.tenure)

    def record(self, h, work, missed):
        self.unemployed = np.where(h.worker & ~work["employed"], self.unemployed+1, 0)
        self.strained = np.where(missed, self.strained+1, 0)
        self.tenure = np.where(work["employed"], np.where(work["moved"], 1, self.tenure+1), 0)


@dataclass(frozen=True)
class Plan:
    reservation: np.ndarray
    continuity: np.ndarray
    price_priority: np.ndarray
    months_seeking: np.ndarray
    months_short: np.ndarray
    months_at_job: np.ndarray
