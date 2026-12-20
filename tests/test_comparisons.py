"""Proposal-independent elections and contrasts against discussion only."""
import json

import pytest

from policylab.society.service import experiment
from policylab.state.engine import simulate, Experiment
from policylab.state.production import MONETARY


@pytest.fixture(scope="module")
def economy():
    return simulate(Experiment(1000,42,start=1,**MONETARY),baseline_only=True)


@pytest.mark.parametrize("agenda",[0,1])
def test_absent_is_blind_to_all_terms(economy,agenda):
    settings=dict(years=6,conditions=dict(agenda=agenda))
    a=experiment(economy,dict(settings,text="Pay $120 per child"))
    b=experiment(economy,dict(settings,law=dict(version=1,clauses=[
        dict(key="cap",value=10,start=2029,end=2030),dict(key="crosscheck",value=83)])))
    assert a["paths"]["absent"]==b["paths"]["absent"]
    assert a["paths"]["base"]!=b["paths"]["base"]
    data=a["paths"]["absent"]
    assert data["firstApplied"] is data["effective"] is None
    available=set()
    for r in data["rows"]:
        v=r["politics"]
        assert not r["active"] and not v["execution"] and not v["formal"] and not v["vote"]
        assert v["support"] is v["passed"] is r["opinion"] is None
        assert not v["checks"] and all("yes" not in m for m in v["roster"])
        assert v["officeholders"] and sum(v["house"])==economy.layout.house
        if v["initiative"]:
            available.update(v["initiative"]["nominations"])
    assert {"child","crosscheck"}<=available
    json.dumps(a,allow_nan=False)


def test_deltas_dates_and_no_imputed_support(economy):
    out=experiment(economy,dict(law=dict(version=1,clauses=[
        dict(key="child",value=137,start=2030,end=2031)]),years=6))
    assert out["introduced"]==2026 and out["paths"]["law"]["firstApplied"]==2030
    votes=[r["year"] for r in out["paths"]["voted"]["rows"]
           if r["politics"]["formal"] and r["politics"]["passed"]]
    assert out["approved"]==(votes[0] if votes else None)
    contrasts=out["comparisons"]
    assert contrasts["implementation"]["firstDifference"]["aid"]==2030
    assert "opinion" not in contrasts["discussion"]["rows"][1]["delta"]
    assert set(contrasts)=={"discussion","implementation","process","voteVsSchedule"}
    for c in contrasts.values():
        for i,rec in enumerate(c["rows"]):
            left,right=(out["paths"][c[k]]["rows"][i] for k in ("left","right"))
            assert rec["year"]==left["year"]==right["year"]
            assert rec["delta"]["budget"]==left["budget"]-right["budget"]
            assert rec["delta"]["owners"]==left["owners"]-right["owners"]
