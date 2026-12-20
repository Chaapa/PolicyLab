"""Warm history, calibrated cell counts, paired uncertainty and safe reuse."""
from dataclasses import replace
import json

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment, population
from policylab.state.engine import simulate
from policylab.state.library import ROOT
from policylab.state.policy import BASE, PACKAGES
from policylab.state.precision import (OPENING, critical, evaluate, estimate,
                                      relevant, snapshot, t_probability)
from policylab.state.sampling import design, frame
from policylab.state.server import Service


@pytest.fixture(scope="module")
def prepared():
    return simulate(Experiment(450, **OPENING), BASE.amend(dict(child=200)))


@pytest.mark.parametrize("homes", [100, 177, 500, 2000, 10000, 50000])
def test_balanced_homes(homes):
    cfg = Experiment(homes, balanced=1)
    h = population(cfg)
    w, d = design(h.cell, 1)
    assert np.array_equal(h.cell,population(cfg).cell)
    assert len(w)==homes and d["covered"]==d["strata"]==64
    assert 0 < d["effective"] <= homes+1e-8
    assert d["smallest"] >= 1
    np.testing.assert_allclose(np.bincount(h.cell,weights=w),frame().weight,rtol=1e-11)
    assert not np.array_equal(h.cell,population(replace(cfg,seed=5)).cell)


def test_practice_after_training(prepared):
    p, e = prepared.residents, prepared.base.personal
    assert (p.initial_craft >= p.prior_craft).all() and (p.initial_team >= p.prior_team).all()
    assert p.initial_craft.mean()>p.prior_craft.mean()+15
    assert (p.initial_experience[p.focal] > p.prior_experience[p.focal]).all()
    assert (p.initial_experience[~p.focal]==0).all()
    assert p.routine.nunique()>80
    n=len(p)
    assert e.practice.sum() < .5*e.available.sum()
    assert (e.practice==(e.available & (e.explore_roll<e.explore_bp))).all()
    assert e.explore_bp.between(500,9500).all()
    assert (e.gain.gt(0)==e.learned).all() and e.gain.max()==2
    for name,team in [("team",True),("craft",False)]:
        expected=e[name] + e.gain*(e.study_team==team)
        np.testing.assert_array_equal(e[name].to_numpy()[n:],expected.to_numpy()[:-n])
    pd.testing.assert_frame_equal(e[e.month < 4],prepared.law.personal[prepared.law.personal.month < 4])
    assert np.array_equal(e.explore_roll,prepared.law.personal.explore_roll)
    assert not prepared.base.ledger.residual.any()


def test_conservatism_and_draws_keep_opening_fixed(prepared):
    cfg = prepared.cfg
    flexible = simulate(replace(cfg,habit_strength=0),baseline_only=True)
    strict = simulate(replace(cfg,habit_strength=100),baseline_only=True)
    disabled = simulate(replace(cfg,agent_draw=88,learning_chance=0),baseline_only=True)
    for r in (flexible,strict,disabled):
        pd.testing.assert_frame_equal(prepared.residents,r.residents)
    a,b = flexible.base.personal,strict.base.personal
    n = len(prepared.residents)
    assert (a.explore_bp[:n] >= b.explore_bp[:n]).all()
    assert a.gain.sum() > b.gain.sum()
    assert not disabled.base.personal.learned.any()
    cold=simulate(replace(cfg,training_years=0),baseline_only=True)
    assert cold.residents.prior_craft.equals(cold.residents.initial_craft)
    assert cold.base.personal.gain.sum() > 5*a.gain.sum()


def test_weighted_annual_denominators(prepared):
    r = snapshot(prepared)
    w = prepared.people.survey_weight.to_numpy()
    size = prepared.people["size"].to_numpy()
    assert r["error"]==0 and r["homes"]==len(w)
    for k,panel in [("base",prepared.base),("proposal",prepared.law)]:
        table=panel.households.groupby("id").agg({"margin":"sum","missed":"max"})
        assert r[k]["budget"]==pytest.approx((table.margin*w).sum()/(w*size).sum()/100)
        assert r[k]["short"]==pytest.approx(100*np.average(table.missed,weights=w*size))
        assert all(0<=r[k][outcome]<=100 for outcome in ("short","learning","career"))


def test_student_intervals_and_no_variance():
    # NIST two-sided critical values, plus a Cauchy distribution check.
    for df,alpha,t in [(1,.05,12.7062),(4,.1,2.13185),(19,.05,2.09302),(49,.01,2.67995)]:
        assert critical(df,alpha)==pytest.approx(t,abs=1e-5)
    assert t_probability(1,1)==pytest.approx(.5)
    assert t_probability(-2.262157,9)==pytest.approx(.05,abs=1e-6)
    x=estimate([1,2,3,4,5],.05,4)
    assert x["mean"]==3 and x["half"]==pytest.approx(2.776445/np.sqrt(2))
    assert x["adjusted"]==pytest.approx(x["p"]*4)
    for x in ([0]*5,[4]*8):
        s=estimate(x,.05,2)
        assert s["p"] is s["significant"] is s["low"] is None


def test_paired_statistics_and_saved_study():
    study=json.loads((ROOT/"runs/scale/panels.json").read_text())
    rows=study["rows"]
    assert len(rows)==80 and not any(r["error"] for r in rows)
    estimate95=evaluate(rows,10000,95)
    assert len(estimate95["panels"])==4 and estimate95["tests"]==16 and estimate95["gaps"]==24
    assert estimate95==json.loads((ROOT/"runs/scale/estimates.json").read_text())["95"]
    career=estimate95["panels"][0]["outcomes"]["career"]
    by={(r["seed"],r["homes"]):r["proposal"]["career"]-r["base"]["career"] for r in rows}
    pairs=[by[i,500]-by[i,10000] for i in range(42,62)]
    assert career["effect_gap"]["sd"]==pytest.approx(np.std(pairs,ddof=1))
    assert career["effect_gap"]["half"]>estimate(pairs,.05)["half"]
    assert career["base_gap"]["low"]>1.5
    assert evaluate(rows,10000,99)["panels"][0]["outcomes"]["career"]["base"]["half"]>career["base"]["half"]
    for bad in (rows[:-1],rows + rows[:1],[dict(r,error=2) for r in rows]):
        with pytest.raises(ValueError):
            evaluate(bad,10000,95)
    cfg=Experiment(**OPENING)
    assert all(r["proposal"] is None for r in relevant(study,replace(cfg,start=1),BASE,""))
    assert not relevant(study,replace(cfg,training_years=2),BASE,"")
    assert not relevant(study,cfg,BASE.amend(dict(child=31)),"")
    assert not relevant(study,replace(cfg,start=7),BASE.amend(PACKAGES["Workers and tenants"]),"")


def test_independent_comparison_is_reproducible():
    source=ROOT/"runs/scale"
    saved=json.loads((source/"validation-panels.json").read_text())
    assert {r["seed"] for r in saved["rows"]}==set(range(142,162))
    stats=evaluate(saved["rows"],15000,95)
    assert stats==json.loads((source/"validation-estimates.json").read_text())["95"]
    small,medium,large=stats["panels"]
    assert [r["homes"] for r in (small,medium,large)]==[5000,10000,15000]
    for k,tolerance in [("career",1.5),("learning",1),("short",.5)]:
        for g in ("base_gap","effect_gap"):
            result=small["outcomes"][k][g]
            assert -tolerance < result["low"] < result["high"] < tolerance
    assert small["outcomes"]["budget"]["base_gap"]["high"]>200
    assert medium["outcomes"]["budget"]["base_gap"]["low"]>-200
    assert medium["outcomes"]["budget"]["base_gap"]["high"]<200


def test_live_estimates_and_invalid_inputs():
    service=Service()
    job=service.execute(dict(config=dict(households=155,balanced=1,agent_model=1,training_years=2),
                             changes=dict(child=150)))
    assert job["sampling"] is None
    payload=dict(run=job["serial"],sizes=[100],repeats=5,step=False)
    assert service.precision(payload)==dict(done=1,total=10)
    original=service.current.base.ledger.copy()
    for done in range(2,11):
        state=service.precision(dict(payload,step=True))
        assert state["done"]==done
        if done<10:
            assert "results" not in state
    assert state==service.precision(payload)
    assert state["results"]["95"]["paired"]
    json.dumps(state,allow_nan=False)
    pd.testing.assert_frame_equal(original,service.current.base.ledger)
    for args in [dict(sizes=[100,100]),dict(sizes=[999]),dict(sizes=[True]),
                 dict(sizes=[100.5]),dict(step=1),dict(repeats=4),dict(repeats=51),dict(run=8)]:
        with pytest.raises(ValueError):
            service.precision(dict(payload,**args))
    for arg in [dict(training_years=11),dict(habit_strength=-1),dict(balanced=True)]:
        with pytest.raises(ValueError):
            Experiment(**arg)
