"""A fictional one-payment contract engine. It does not implement statutory APR."""
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

import numpy as np


class Scenario(StrEnum):
    BASE = "no_reform"
    FIXED = "cap_fixed_supply"
    RESPONSE = "cap_response"
    REPEAL = "repeal_later"


class Product(StrEnum):
    BRIDGE = "deferred_deposit"
    FLEX = "alternative_charge"
    EXIT = "closed"


START = date(2018, 1, 1)
FORK = date(2019, 2, 1)
END = date(2020, 1, 1)
SYNTHETIC = "Synthetic demo"


def next_month(day: date) -> date:
    return date(day.year + (day.month == 12), day.month % 12 + 1, 1)


def months(start: date, stop: date):
    while start < stop:
        yield start
        start = next_month(start)


@dataclass(frozen=True)
class Config:
    households: int = 10_000
    seed: int = 42
    repeal: date = date(2019, 8, 1)
    cap_bp: int = 3600
    bridge_bp: int = 1000
    flex_bp: int = 800
    bridge_limit: int = 50_000
    flex_limit: int = 18_000
    minimum: int = 3_000
    late_fee: int = 0
    hassle: int = 900
    gap_weight_bp: int = 3500
    gift_limit: int = 12_000
    flex_access_pct: int = 65
    tax_bp: int = 1000
    loss_bp: int = 100
    funding_bp: int = 50
    shared_budget: bool = True
    fixed_members: bool = True

    def __post_init__(self):
        if self.households < 1 or not 0 <= self.seed < 2**64:
            raise ValueError("Provide a positive population and a 64-bit unsigned seed")
        if not FORK < self.repeal < END or self.repeal.day != 1:
            raise ValueError("Repeal must be a month from 2019-03 to 2019-12")
        if not 0 <= self.flex_access_pct <= 100:
            raise ValueError("Access must be between 0 and 100 percent")
        for key, value in vars(self).items():
            if key.endswith("_bp") and not 0 <= value <= 10_000:
                raise ValueError(f"{key} must be in [0, 10000]")
        if min(self.late_fee, self.gift_limit, self.hassle) < 0:
            raise ValueError("Costs and limits cannot be negative")
        if not 0 < self.minimum <= min(self.bridge_limit, self.flex_limit):
            raise ValueError("Invalid contract limits")
        if not (self.fixed_members and self.shared_budget):
            raise ValueError("Only fixed, pooled households are supported")


def capped(scenario: Scenario, day: date, cfg: Config) -> bool:
    return (day >= FORK and scenario != Scenario.BASE
            and not (scenario == Scenario.REPEAL and day >= cfg.repeal))


def fee(principal, product: Product, day: date, cap: bool, cfg: Config):
    """Integer cents. Round ordinary charges half up and round a binding cap down."""
    if day.day != 1 or product not in (Product.BRIDGE, Product.FLEX):
        raise ValueError("Unsupported contract. Use a single payment from first to first")
    rate = cfg.bridge_bp if product == Product.BRIDGE else cfg.flex_bp
    charge = (principal * rate + 5000) // 10_000
    if product == Product.BRIDGE and cap:
        days = (next_month(day) - day).days
        return np.minimum(charge, principal * cfg.cap_bp * days // 3_650_000)
    return charge


def review_contract(principal: int, charge: int, day: date, due: date, cfg: Config,
                    *, product=Product.BRIDGE, jurisdiction="DEMO", renewal=False,
                    remote=False, early=False) -> str:
    """Boundary checker for the synthetic schedule only. No legal inference."""
    if jurisdiction != "DEMO" or renewal or early or remote or day.day != 1 or due != next_month(day):
        return "unsupported"
    if principal <= 0 or charge < 0 or product not in (Product.BRIDGE, Product.FLEX):
        return "unsupported"
    if day < FORK or product != Product.BRIDGE:
        return "out_of_scope"
    return "above_cap" if charge * 3_650_000 > principal * cfg.cap_bp * (due - day).days else "within_cap"
