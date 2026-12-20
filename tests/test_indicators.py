"""Accounting, sampling and behavior behind the interactive reports."""
import json
from dataclasses import replace

import numpy as np
import pytest

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.indicators import indices
from policylab.state.periods import custom_cohort, summary_window
from policylab.state.policy import BASE
from policylab.state.server import Service


@pytest.fixture(scope="module")
def panel():
    return simulate(Experiment(households=600, start=4), BASE.amend(dict(sales=1050, child=100)))


def test_same_price_reference_and_actual_receipts(panel):
    base, policy = indices(panel)
    assert base[:3] == policy[:3]
    assert base[0]["prices"] == pytest.approx(100)
    assert policy[3]["prices"] > base[3]["prices"]
    shares = panel.people.district.value_counts(normalize=True)
    for path, rows in [(panel.base, base), (panel.law, policy)]:
        for month, row in enumerate(rows, 1):
            h = path.households.query("month == @month").merge(panel.people[["id", "district"]], on="id")
            buyers = h[h.shop >= 0]
            averages = (buyers.shopping + buyers.sales_tax).groupby(buyers.district).mean()
            cost = (averages * shares).sum()
            assert row["transactions"] == len(buyers)
            assert row["basket"] == pytest.approx(cost)
            assert row["prices"] == pytest.approx(cost / base[0]["basket"] * 100)
            assert row["real"] == pytest.approx(base[0]["basket"] * row["capacity"])
            assert row["net"] == pytest.approx(h.margin.sum() / len(panel.residents))
            assert row["working"] == pytest.approx(100 * h.employed.sum() / panel.residents.focal.sum())
            assert row["shops2"] == pytest.approx(100 * h.shop_options.ge(2).mean())
            assert row["seekers"] == int(h.seeking.sum())
            assert row["leases2"] is None if not h.seeking.any() else 0 <= row["leases2"] <= 100
    json.dumps([base, policy], allow_nan=False)


def test_unobserved_prices_and_leases_are_not_zero(panel):
    h = panel.law.households.copy()
    missing = panel.people.id[panel.people.district == panel.people.district.iat[0]]
    h.loc[h.month.eq(10) & h.id.isin(missing), "shop"] = -1
    h.loc[h.month.eq(10), "seeking"] = False
    rows = indices(replace(panel, law=replace(panel.law, households=h)))[1]
    assert all(rows[9][k] is None for k in ["prices", "real", "capacity", "basket", "leases2"])
    assert rows[9]["transactions"] > 0 and rows[10]["prices"] > 0


def test_intersecting_groups_reconcile_to_full_population(panel):
    ages = list(panel.residents.age.unique()[:2])
    result = custom_cohort(panel, 5, 9, {"age": ages, "tenure": ["Renter"]})
    selected, rest = result["focus"], result["other"]
    expected = panel.residents.age.isin(ages) & panel.residents.home.isin(
        panel.people.id[panel.people.tenure == "Renter"])
    assert selected["n"] == expected.sum()
    assert selected["homes"] == panel.residents.home[expected].nunique()
    total = summary_window(panel, 5, 9)["all"]
    assert selected["n"] + rest["n"] == total["n"]
    for k, s in total["stats"].items():
        for field in ("a", "b", "won", "lost"):
            assert selected["stats"][k][field] + rest["stats"][k][field] == pytest.approx(s[field])
    for i, side in enumerate(("meanA", "meanB")):
        for group in (selected, rest):
            assert sum(v["net"] for v in group["timeline"][i][4:9]) == pytest.approx(
                group["stats"]["margin"][side])
    json.dumps(result, allow_nan=False)


def test_empty_group_or_worker_pool_and_invalid_filters(panel):
    kids = custom_cohort(panel, 1, 12, {"age": ["Under 18"]})["focus"]
    assert kids["workers"] == 0 and kids["stats"]["wages"] is None and kids["jobsB"] is None
    assert kids["stats"]["benefits"]["meanB"] == 9 * 10000
    no_kids = panel.people.family[panel.people.family != "With children"].iat[0]
    assert custom_cohort(panel, 1, 6, {"age": ["Under 18"], "family": [no_kids]})["focus"] is None
    assert custom_cohort(panel, 1, 6, {"family": list(panel.people.family.unique())})["other"] is None
    for filters in [None, {}, {"missing": ["Renter"]}, {"age": []}, {"age": "Under 18"}, {"age": ["unknown"]}]:
        with pytest.raises(ValueError):
            custom_cohort(panel, 1, 12, filters)
    with pytest.raises(ValueError):
        custom_cohort(panel, 8, 7, {"age": ["Under 18"]})


@pytest.mark.parametrize("setting,choice,field", [
    ("shop_model", 1, "shop"), ("shop_model", 2, "shop"),
    ("lease_model", 1, "landlord"), ("lease_model", 2, "landlord")])
def test_behavior_affects_assignments_and_keeps_paths_matched(panel, setting, choice, field):
    cfg = replace(panel.cfg, **{setting: choice})
    trial = simulate(cfg)
    assert trial.people.equals(panel.people)
    assert indices(trial)[0] == indices(trial)[1]
    assert np.any(trial.base.households[field] != panel.base.households[field])
    assert trial.law.ledger.residual.eq(0).all()
    with pytest.raises(ValueError):
        replace(cfg, **{setting: 3})


def test_server_cohort_identifies_the_matching_experiment(panel):
    service = Service()
    service.current, service.serial = panel, 4
    query = dict(run=4, lo=5, hi=8, filters={"tenure": ["Renter"]})
    assert service.cohort(query)["focus"]["n"] == panel.people.loc[panel.people.tenure.eq("Renter"), "size"].sum()
    for invalid in [dict(query, run=True), dict(query, run=3), dict(query, hi=13), dict(query, seed=2)]:
        with pytest.raises(ValueError):
            service.cohort(invalid)
