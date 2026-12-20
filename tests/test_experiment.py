from dataclasses import replace
from datetime import date
import json

import numpy as np
import pandas as pd
import pytest

from policylab.economy import World, step
from policylab.experiments import read_events, run, simulate
from policylab.metrics import GROUPS, OUTCOME_FIELDS, compare, outcomes, period_summary
from policylab.population import build, draw
from policylab.rules import FORK, Config, Scenario


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    path = tmp_path_factory.mktemp("paired")
    cfg = Config(households=321, seed=2026, repeal=date(2019, 6, 1))
    metrics, _ = run(cfg, path)
    return cfg, path, metrics


def test_whole_households_and_random_keys():
    cfg = Config(households=500)
    hh, members = build(cfg)
    assert members.person_id.is_unique and hh.household_id.is_unique
    assert hh.profile.nunique() == 6 and hh.weight.eq(1).all()
    g = members.groupby("household_id")
    np.testing.assert_array_equal(g.size(), hh["size"])
    np.testing.assert_array_equal(g.wage.sum(), hh.wage_1 + hh.wage_2)
    np.testing.assert_array_equal(g.transfer.sum(), hh.transfer)
    ids = hh.household_id.to_numpy()
    keys = draw(42, ids, "2019-10", "shift")
    assert np.array_equal(keys[::2], draw(42, ids[::2], "2019-10", "shift"))
    for alt in (draw(43, ids, "2019-10", "shift"), draw(42, ids, "2019-10", "shift", 1)):
        assert not np.array_equal(keys, alt)


def test_repeat_and_row_permutation_with_rationing():
    cfg = Config(households=420, seed=7)
    hh, _ = build(cfg)
    def advance(frame):
        world = World.open(frame, cfg)
        world.firms[0].capital = 20_000
        world.firms[1].capital = 15_000
        ledger = []
        denied = 0
        for m in range(1, 7):
            e, firms, audit = step(frame, world, date(2019, m, 1), Scenario.BASE, cfg)
            assert audit["min_capital_left"] >= 0
            denied += sum(f["denied"] for f in firms)
            ledger.append(e)
        assert denied > 0
        return pd.concat(ledger).sort_values(["household_id", "period"], ignore_index=True)
    ref = advance(hh)
    pd.testing.assert_frame_equal(ref, advance(build(cfg)[0]))
    pd.testing.assert_frame_equal(ref, advance(hh.sample(frac=1, random_state=4)))


def test_nonbinding_cap_and_price_only():
    cfg = Config(households=150, bridge_bp=100)
    hh, _ = build(cfg)
    results = {s: [] for s in (Scenario.BASE, Scenario.FIXED)}
    for branch, e, _, _ in simulate(cfg, hh, scenarios=tuple(results)):
        if branch != "shared":
            results[branch].append(e)
    a, b = [pd.concat(v, ignore_index=True) for v in results.values()]
    pd.testing.assert_frame_equal(a, b)
    diff = compare(outcomes(a), outcomes(b))
    assert diff["cost"]["same"] == cfg.households
    assert diff["any_unpaid"]["delta_pp"] == 0
    original = replace(cfg, bridge_bp=1000)
    w = World.open(hh, original)
    x, old, _ = step(hh, w.fork(), FORK, Scenario.BASE, original)
    y, fixed, _ = step(hh, w.fork(), FORK, Scenario.FIXED, original)
    for first, second in zip(old, fixed):
        for key in ["capital", "room", "product", "fixed", "change", "review"]:
            assert first[key] == second[key]
    assert x.offer_1.equals(y.offer_1) and x.price_2.equals(y.price_2)
    assert (x.price_1 > y.price_1).any()


def test_forks_contracts_and_common_events(demo):
    cfg, folder, _ = demo
    frames = {s: read_events(folder, s) for s in Scenario}
    a = frames[Scenario.BASE]
    for e in frames.values():
        assert len(e) == 24 * cfg.households
        assert not e.duplicated(["household_id", "period"]).any()
        assert e.period.is_monotonic_increasing
        fields = ["period", "household_id", "income", "lost_wages", "transfers", "tax",
                  "shock", "gift_limit", "essentials"]
        pd.testing.assert_frame_equal(a[fields], e[fields])
        pd.testing.assert_frame_equal(a[a.period < "2019-02"], e[e.period < "2019-02"])
        assert (e[["cash", "principal", "fee_due", "unpaid", "late_due"]] >= 0).all().all()
        assert (e.principal_paid <= e.principal0).all()
        for field in ("cash", "principal", "fee_due", "unpaid", "late_due", "issued", "lender"):
            lagged = e.groupby("household_id")[field].shift(fill_value=0)
            valid = e.period != "2018-01"
            assert (lagged[valid] == e[field + "0"][valid]).all()
    mask = a.period < cfg.repeal.strftime("%Y-%m")
    pd.testing.assert_frame_equal(frames[Scenario.RESPONSE][mask], frames[Scenario.REPEAL][mask])
    for name, scenario, day in [("before_cap", Scenario.FIXED, "2019-02"),
                                ("before_repeal", Scenario.REPEAL, "2019-06")]:
        state = pd.read_parquet(folder / f"{name}.parquet")
        assert state.principal.sum() > 0
        e = frames[scenario]
        opening = e[e.period == day]
        for field in ("cash", "principal", "fee_due", "lender", "unpaid"):
            np.testing.assert_array_equal(state[field], opening[field + "0"])


def test_summaries_reconstructed_from_journal(demo):
    cfg, folder, metrics = demo
    periods = pd.read_parquet(folder / "periods.parquet")
    balances = pd.read_parquet(folder / "balances.parquet")
    firms = pd.read_parquet(folder / "firms.parquet")
    groups = pd.read_parquet(folder / "groups.parquet")
    assert len(balances) == len(periods) == 96
    assert balances.filter(like="_error").to_numpy().max() == 0
    assert (firms.principal <= firms.capital).all()
    assert (firms.issued <= firms.room).all()
    for s in Scenario:
        e = read_events(folder, s)
        for period, frame in e.groupby("period"):
            r = periods[(periods.scenario == s) & (periods.period == period)].iloc[0]
            for k, v in period_summary(frame).items():
                assert r[k] == v
            assert int(frame.unpaid.sum()) == r.unpaid
            assert int(frame.loan.sum()) == r.issued
            sub = firms[(firms.period == period) & (firms.scenario == s)]
            assert frame.fees_paid.sum() == sub.fees_paid.sum()
            assert frame.principal.sum() == sub.principal.sum()
        selected = e[e.period >= "2019-02"]
        b = outcomes(selected)
        if s == Scenario.BASE:
            a = b
        for key, value in compare(a, b).items():
            assert metrics[s][key] == value
        for field in GROUPS:
            g = groups[(groups.scenario == s) & (groups.field == field) & (groups.metric == "cost")]
            assert g.n.sum() == cfg.households
            assert g.lower.sum() == metrics[s]["cost"]["lower"]
            assert (g.lower + g.same + g.higher == g.n).all()
        sample = read_events(folder, s, household_id=23, first="2019-12", columns=OUTCOME_FIELDS)
        assert len(sample) == 1 and sample.iloc[0].household_id == 23
    assert "Synthetic demo" in (folder / "report.html").read_text(encoding="utf-8")
    info = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert info["calibration"] is None
    assert len(info["hashes"]["donors.csv"]) == 64


def test_exact_reproducibility(demo, tmp_path):
    cfg, folder, metrics = demo
    again, _ = run(cfg, tmp_path)
    assert metrics == again
    for name in ("manifest.json", "metrics.json", "report.html", "before_cap.json"):
        assert (tmp_path / name).read_bytes() == (folder / name).read_bytes()
    for name in ("events", "periods", "firms", "groups", "balances", "outcomes", "contracts", "annual"):
        pd.testing.assert_frame_equal(pd.read_parquet(folder / f"{name}.parquet"),
                                      pd.read_parquet(tmp_path / f"{name}.parquet"))


def test_open_contracts_and_year_end_stocks(demo):
    cfg, folder, _ = demo
    contracts = pd.read_parquet(folder / "contracts.parquet")
    annual = pd.read_parquet(folder / "annual.parquet")
    assert len(annual) == 2 * len(Scenario) * cfg.households
    assert not contracts.duplicated(["scenario", "household_id", "vintage"]).any()
    assert not contracts[contracts.issue_date == "2019-12-01"].closed.any()
    assert contracts[contracts.closed].closed_on.notna().all()
    for s in Scenario:
        e = read_events(folder, s)
        end = e[e.period == "2019-12"]
        rows = contracts[contracts.scenario == s]
        assert len(rows) == (e.loan > 0).sum()
        assert rows.outstanding.sum() == end.principal.sum()
        assert rows.uncollected.sum() == end.fee_due.sum()
        assert rows.fees_paid.sum() == e.fees_paid.sum()
        cohort = annual[annual.scenario == s]
        assert cohort.net.sum() == e.income.sum() + e.transfers.sum() - e.tax.sum()
        assert cohort[cohort.year == "2019"].unpaid.sum() == end.unpaid.sum()


def test_streamlit_controls(demo, monkeypatch):
    from streamlit.testing.v1 import AppTest
    from pathlib import Path
    _, folder, _ = demo
    monkeypatch.setenv("POLICYLAB_RUN", str(folder))
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=20)
    assert not app.exception
    app.toggle[0].set_value(False).run()
    assert not app.exception
    app.toggle[1].set_value(True).run()
    assert not app.exception
    policy = next(i for i in app.selectbox if i.label == "Policy")
    policy.select("Cap with later repeal").run()
    assert not app.exception
    example = next(i for i in app.selectbox if i.label == "Example")
    example.select("Enter household ID").run()
    next(i for i in app.number_input if i.label == "Household ID").set_value(23).run()
    assert not app.exception
    app.slider[0].set_value(35)
    next(i for i in app.button if i.label == "Run changes").click().run(timeout=20)
    assert not app.exception
    next(i for i in app.button if i.label == "Restore defaults").click().run()
    assert app.slider[0].value == 65
    assert not app.exception


@pytest.mark.parametrize("kwargs", [dict(households=0), dict(flex_access_pct=101),
                                    dict(seed=-1), dict(repeal=FORK), dict(late_fee=-1)])
def test_bad_inputs(kwargs):
    with pytest.raises(ValueError):
        Config(**kwargs)
