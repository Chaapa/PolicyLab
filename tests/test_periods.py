"""Regression checks for the neutral opening and the selected-month analysis."""
import json

import pandas as pd
import pytest

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.periods import concentration, monthly_outcomes, summary_window
from policylab.state.policy import BASE
from policylab.state.server import Service


@pytest.fixture(scope="module")
def paired():
    return simulate(Experiment(households=600, start=4),
                    BASE.amend(dict(child=150, dividend=23, wage=2000, entry=15)))


def test_opening_is_independent_of_previous_comparisons(monkeypatch):
    # Keep the web startup path but use a smaller panel in this test.
    monkeypatch.setattr("policylab.state.server.Experiment",
                        lambda **opts: Experiment(**{"households": 320, **opts}))
    service = Service()
    initial = service.get("/api/start", {})
    assert initial["serial"] == 0 and initial["result"]["policy"] == initial["base"]
    assert service.baseline.base is service.baseline.law
    assert (initial["window"]["lo"], initial["window"]["hi"]) == (1, 12)
    scenario = service.execute({"changes": {"dividend": 100}})
    assert scenario["window"]["lo"] == 4
    assert scenario["window"]["all"]["stats"]["benefits"]["won"] > 0
    assert service.get("/api/start", {})["window"] == initial["window"]
    assert service.get("/api/window", {"run": ["0"]}) == initial["window"]
    query = {"run": [str(scenario["serial"])], "from": ["4"], "to": ["5"]}
    window = service.get("/api/window", query)
    assert window["all"]["stats"]["benefits"]["meanB"] == 20000
    service.execute({"changes": {"income": 310}})
    with pytest.raises(ValueError):
        service.get("/api/window", query)


def test_unaffected_months_and_accounting(paired):
    first = summary_window(paired, 1, 3)
    assert first["holdings"][0] == first["holdings"][1]
    assert all(a == b for a, b in first["components"].values())
    for item in first["all"]["stats"].values():
        assert item["won"] == item["lost"] == 0
    with pytest.raises(ValueError):
        simulate(paired.cfg, paired.policy, baseline_only=True)
    for bounds in [(0, 3), (6, 4), (11, 13)]:
        with pytest.raises(ValueError):
            summary_window(paired, *bounds)


def test_period_aggregation_and_person_counts(paired):
    year = summary_window(paired, 1, 12)
    quarters = [summary_window(paired, i, i+2) for i in [1, 4, 7, 10]]
    n = len(paired.residents)
    direct = year["all"]["stats"]["benefits"]
    assert direct["won"] == n
    assert sum(q["all"]["stats"]["benefits"]["won"] for q in quarters) == n*3
    assert direct["b"] == 900*(23*n+150*paired.residents.child.sum())
    for j in (0, 1):
        for k, values in year["components"].items():
            assert sum(q["components"][k][j] for q in quarters) == values[j]
        assert year["holdings"][j]["pools"] == quarters[-1]["holdings"][j]["pools"]
    for rows in year["groups"].values():
        assert sum(g["n"] for g in rows) == n
        for g in rows:
            for j, side in enumerate(["a", "b"]):
                components = g["budget"]
                net = sum(values[j] * (1 if k in {"wages", "other_income", "benefits"} else -1)
                          for k, values in components.items())
                assert net == pytest.approx(g["stats"]["margin"][side], abs=.01)
        for key in ["margin", "taxes", "benefits", "wages", "housing", "needs"]:
            for j, side in enumerate(["a", "b"]):
                amount = sum(g["stats"][key][side] for g in rows if g["stats"][key])
                assert amount == pytest.approx(year["components"][key][j], abs=.01)
    assert len(year["groups"]) == 12
    json.dumps(year, allow_nan=False)


def test_month_rows_and_window_measures(paired):
    for row in monthly_outcomes(paired):
        window = summary_window(paired, row["month"], row["month"])
        for k in ("won","lost","largeWin","largeLoss","meanA","meanB","aboveA","aboveB","medianChange"):
            assert row[k] == pytest.approx(window["all"]["stats"]["margin"][k])
        for j, panel in enumerate((paired.base, paired.law)):
            month = panel.ledger.loc[panel.ledger.month == row["month"]].iloc[0]
            assert window["economy"][j]["production"] == month.exports+month.consumption-month.inputs


def test_concentration_and_reference_holders(paired):
    assert concentration(pd.Series([0, -4]), "F")["top10"] is None
    h = concentration(pd.Series([55, -9, 45], index=[1, 2, 3]), "H")
    assert h["top10"] == pytest.approx(55) and h["deficit"] == 9
    assert h["leaders"][0]["id"] == "H1"
    for snapshot in summary_window(paired, 6, 8)["holdings"]:
        assert sum(p["share"] for p in snapshot["pools"].values()) == pytest.approx(100)
        for obj in snapshot["assets"].values():
            assert 0 <= obj["top1"] <= obj["top10"] <= obj["top50"] <= 100
            assert 0 <= obj["gini"] <= 1


def test_owner_settings_change_assumptions():
    def owners(units, cost):
        run = simulate(Experiment(households=850, units_per_owner=units, upkeep=cost),
                       baseline_only=True)
        return summary_window(run, 1, 12)["actors"][-1]
    default = owners(12, 42)
    stress = owners(12, 110)
    assert default["group"] == "Rental owners"
    assert default["n"] > owners(30, 42)["n"]
    assert stress["belowA"] > default["belowA"]
    assert stress["meanA"] < 0 < default["meanA"]
