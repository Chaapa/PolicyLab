"""Continuity of the paired experiment beyond the first December."""
import json

import numpy as np
import pytest

from policylab.state import horizon
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.horizon import Horizon
from policylab.state.policy import BASE
from policylab.state.server import Service


@pytest.fixture(scope="module")
def comparison():
    return simulate(Experiment(360, start=6, ownership_model=1, behavior_model=1, payout=50),
                    BASE.amend(dict(entry=20, sharing=2000)), program="resident = 15 if month == 1 else 0")


def test_first_year_is_the_published_journal(comparison):
    series = Horizon(comparison)
    row = series.step(1)
    for path, panel in zip(row["paths"], (comparison.base, comparison.law)):
        assert path["treasury"] == panel.ledger.treasury.sum()
        assert path["profit_pay"] == panel.ledger.profit_pay.sum()
        assert path["debt"] == panel.ledger.debt.iat[-1]
        assert path["jobs"] == panel.ledger.jobs.iat[-1]
        assert path["mean"] == panel.households.margin.sum() / comparison.cfg.households
        assert path["error"] == 0
    assert row["paths"][1]["profit_pay"] > 0
    assert not comparison.law.ledger.resident_outlay.any()
    assert row["gained"] == row["cumulative_gain"]
    assert row["lost"] == row["cumulative_loss"]


def test_december_stocks_survive_while_annual_counters_reset(comparison, monkeypatch):
    series = Horizon(comparison)
    settle = horizon.settle
    observed = []

    def spy(world, cfg, rule, month, program, *, year):
        if month == 1:
            original = comparison.ending_worlds[len(observed)]
            assert world is not original
            assert year == 2027
            for k in ("bills", "rent_due", "deposit", "job", "cash", "renewal", "review_age"):
                np.testing.assert_array_equal(getattr(world.h, k), getattr(original.h, k))
            for k in ("capital", "closed", "id"):
                np.testing.assert_array_equal(getattr(world.f, k), getattr(original.f, k))
            for k, values in vars(original.memory).items():
                np.testing.assert_array_equal(getattr(world.memory, k), values)
            np.testing.assert_array_equal(world.l.balance, original.l.balance)
            for x in (world.h.income_ytd, world.h.tax_ytd, world.h.leave_taken, world.h.leave_credit,
                      world.f.tax_ytd, world.f.profit_ytd):
                assert not x.any()
        result = settle(world, cfg, rule, month, program, year=year)
        if month == 1:
            observed.append(result[-1]["resident_outlay"])
        return result

    monkeypatch.setattr(horizon, "settle", spy)
    row = series.step(2)
    assert observed == [0, len(comparison.residents) * 1500]
    assert series.step(2) is row
    assert all(p["error"] == 0 for p in row["paths"])
    for world, panel in zip(comparison.ending_worlds, (comparison.base, comparison.law)):
        np.testing.assert_array_equal(world.h.cash, panel.households.loc[panel.households.month == 12, "cash"])


def test_paired_path_is_reproducible(comparison):
    rows = Horizon(comparison).through(3)
    assert rows == Horizon(comparison).through(3)
    assert [r["year"] for r in rows] == [2026, 2027, 2028]
    assert sum(r["paths"][1]["mean"] - r["paths"][0]["mean"] for r in rows) == pytest.approx(
        rows[-1]["cumulative_mean"])
    assert json.dumps(rows, allow_nan=False)


def test_no_change_uses_new_draws_each_year():
    cfg = Experiment(175, start=12, payout=75, behavior_model=1)
    paired = Horizon(simulate(cfg)).through(3)
    assert paired == Horizon(simulate(cfg, baseline_only=True)).through(3)
    assert len({r["paths"][0]["mean"] for r in paired}) == 3
    for row in paired:
        assert row["paths"][0] == row["paths"][1]
        assert not row["gained"] and not row["lost"] and not row["cumulative_mean"]


def test_failed_year_does_not_commit_either_branch(comparison, monkeypatch):
    series = Horizon(comparison)
    advance = horizon.advance

    def error(world, cfg, rule, program, year, recapitalize=False):
        if program:
            raise ValueError("simulated failure")
        return advance(world, cfg, rule, program, year, recapitalize)

    monkeypatch.setattr(horizon, "advance", error)
    with pytest.raises(ValueError, match="simulated failure"):
        series.step(2)
    assert series.worlds is comparison.ending_worlds and len(series.rows) == 1
    monkeypatch.setattr(horizon, "advance", advance)
    assert series.step(2) == Horizon(comparison).step(2)


def test_horizon_web_requests_are_bounded_and_scoped():
    service = Service()
    inputs = dict(config=dict(households=220, start=5), changes=dict(sharing=1000))
    serial = service.execute(inputs)["serial"]
    for value in (True, 1.0, "2", 0, 3, 51):
        with pytest.raises(ValueError):
            service.extend(dict(run=serial, years=value))
    last = service.extend(dict(run=serial, years=2))
    assert last["year"] == 2027 and service.extend(dict(run=serial, years=2)) == last
    service.execute(dict(config=dict(households=220)))
    with pytest.raises(ValueError, match="no longer active"):
        service.extend(dict(run=serial, years=1))
