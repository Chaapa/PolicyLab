"""Six-month manual exercise, using the same settlement and credit engine."""
from datetime import date

import numpy as np
import pandas as pd

from .economy import World, step
from .rules import START, Config, Product, Scenario, months


def manual(late_fee: int = 0):
    cfg = Config(households=3, minimum=1, hassle=0, tax_bp=0, flex_limit=15_000,
                 gift_limit=0, late_fee=late_fee)
    hh = pd.DataFrame(dict(household_id=[1, 2, 3], initial_cash=[10_000, 60_000, 25_000],
                           reach_1=True, reach_2=True, flex_score=0))
    events, balances = [], []
    for case in ("A", "B"):
        w = World.open(hh, cfg)
        for f in w.firms:
            f.capital = 100_000
        if case == "B":
            w.firms[0].product = Product.EXIT
        for d in months(START, date(2018, 7, 1)):
            inputs = {k: np.full(3, v, dtype=np.int64) for k, v in dict(
                income=180_000, lost_wages=0, transfers=0, tax=0, essentials=175_000,
                shock=40_000 if d == START else 0, gift_limit=0).items()}
            e, _, checks = step(hh, w, d, Scenario.BASE, cfg, inputs)
            e["due_total"] = e.principal + e.fee_due + e.unpaid + e.late_due
            events.append(e.assign(case=case, late_fee=late_fee))
            balances.append(dict(**checks, case=case, late_fee=late_fee))
    return pd.concat(events, ignore_index=True), pd.DataFrame(balances)
