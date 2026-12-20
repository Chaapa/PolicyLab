from datetime import date
import numpy as np
import pandas as pd
import pytest

from policylab.economy import World, reconcile, step
from policylab.fixtures import manual
from policylab.lenders import allocate
from policylab.population import build, draw
from policylab.rules import (FORK, Config, Product, Scenario, capped, fee,
                             next_month, review_contract)


@pytest.mark.parametrize("fine,expected", [(0, 26200), (2500, 28700)])
def test_three_families(fine, expected):
    events, checks = manual(fine)
    assert len(events) == 36 and len(checks) == 12
    assert checks.filter(like="_error").to_numpy().max() == 0
    jan = events[events.period == "2018-01"].set_index(["case", "household_id"])
    cols = ["cash", "principal", "unpaid", "due_total"]
    assert jan.loc[("A", 1), cols].tolist() == [0, 25000, 0, 27500]
    assert jan.loc[("B", 1), cols].tolist() == [0, 15000, 10000, expected]
    assert jan.loc[("A", 1), "charge"] - jan.loc[("B", 1), "charge"] == 1300
    assert not events[events.household_id == 2].loan.any()
    assert jan.loc[("B", 3), "loan"] == 10000
    for hid in (2, 3):
        frame = events[events.household_id == hid]
        pd.testing.assert_frame_equal(*(g[cols+["charge", "lender"]].reset_index(drop=True)
                                        for _, g in frame.groupby("case")))


def test_lottery_is_stable_and_bounded():
    ids = np.array([4, 1, 8, 2])
    amounts = np.array([100, 200, 200, 350])
    def funded(indices):
        order = draw(12, ids[indices], "2019-03", "lottery")
        mask = allocate(np.ones(4, bool), amounts[indices], 350, order, ids[indices])
        assert 0 < amounts[indices][mask].sum() <= 350
        return set(ids[indices][mask])
    assert funded([0, 1, 2, 3]) == funded([2, 3, 0, 1])


def test_rule_scope():
    cfg = Config()
    assert not capped(Scenario.RESPONSE, date(2019, 1, 31), cfg)
    assert capped(Scenario.FIXED, FORK, cfg)
    assert not capped(Scenario.REPEAL, cfg.repeal, cfg)
    assert fee(36500, Product.BRIDGE, FORK, True, cfg) == 1008
    assert fee(36500, Product.FLEX, FORK, True, cfg) == 2920
    assert fee(36500, Product.BRIDGE, FORK, False, cfg) == 3650
    def check(price=1008, d=FORK, **kw):
        return review_contract(36500, price, d, next_month(d), cfg, **kw)
    assert check() == "within_cap"
    assert check(1009) == "above_cap"
    assert check(d=date(2019, 1, 1)) == check(product=Product.FLEX) == "out_of_scope"
    for kw in (dict(renewal=True), dict(early=True), dict(remote=True),
               dict(jurisdiction="US-CO"), dict(d=date(2019, 2, 2))):
        assert check(**kw) == "unsupported"
    with pytest.raises(ValueError):
        fee(100, Product.EXIT, FORK, True, cfg)


def test_exit_partial_repayment_and_no_double_collection():
    cfg = Config(households=1)
    hh, _ = build(cfg)
    hh.loc[0, ["initial_cash", "flex_score"]] = [0, 100]
    hh["reach_1"] = True
    w = World.open(hh, cfg)
    def settle(when, income, bills):
        x = dict(income=income, lost_wages=0, transfers=0, tax=0, essentials=bills,
                 shock=0, gift_limit=0)
        return step(hh, w, when, Scenario.RESPONSE, cfg,
                    {k: np.array([v]) for k, v in x.items()})
    jan, _, _ = settle(date(2019, 1, 1), 100000, 120000)
    assert jan.loan[0] == 20000
    w.firms[0].fixed = 1000000
    feb, firms, _ = settle(FORK, 12000, 0)
    assert firms[0]["product"] == "closed"
    assert feb.principal[0] == 8000 and feb.fee_due[0] == 2000
    assert feb.issued[0] == 201901
    mar, firms, _ = settle(date(2019, 3, 1), 11000, 0)
    assert mar.cash[0] == 1000 and not mar.principal[0]
    assert firms[0]["fees_paid"] == 2000
    apr, firms, _ = settle(date(2019, 4, 1), 0, 0)
    assert apr.cash[0] == 1000 and not apr.fees_paid[0]
    apr.loc[0, "cash"] += 1
    with pytest.raises(ArithmeticError):
        reconcile(apr, firms)
