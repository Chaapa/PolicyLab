"""Paired stochastic residents, scarce opportunities and actual pay consequences."""
from dataclasses import replace
import json

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment
from policylab.state.analysis import summarize, trace
from policylab.state.engine import simulate
from policylab.state.horizon import Horizon
from policylab.state.markets import payment
from policylab.state.policy import BASE
from policylab.state.server import Service
from policylab.state.talents import (MAX_LEVEL, RAISE_BP, allocate_reviews,
                                     chance, promotion_probability)

ROLLS = ["access_roll", "contact_roll", "learning_roll", "task_roll", "promotion_roll"]
CHECKS = [
    ("has_peer", "connected", "contact"), ("practice", "learned", "learning"),
    ("active", "completed", "task"), ("review", "passed", "promotion")
]


@pytest.fixture(scope="module")
def cfg():
    return Experiment(900, seed=126, start=6, behavior_model=1, agent_model=1, payout=50,
                      ownership_model=1, review_access=65)


@pytest.fixture(scope="module")
def paired(cfg):
    return simulate(cfg, BASE.amend(dict(entry=20, sharing=2000, wage=2000, child=65)))


def test_same_draws_and_real_divergence(paired):
    a,b = paired.base.personal, paired.law.personal
    assert len(a) == len(b) == len(paired.residents)*12
    pd.testing.assert_frame_equal(a.loc[a.month < 6], b.loc[b.month < 6])
    pd.testing.assert_frame_equal(a[ROLLS], b[ROLLS])
    assert not a.job.equals(b.job)
    assert not a.level.equals(b.level)
    assert paired.residents.person.is_unique
    assert paired.residents.goal.nunique() == 4
    peer = paired.residents.set_index("person")
    linked = peer[peer.contact != 0]
    assert (linked.index != linked.contact).all()
    for k in ("child","focal"):
        np.testing.assert_array_equal(linked[k],peer.loc[linked.contact,k])


def test_controls_and_alternate_luck(cfg):
    a = simulate(cfg)
    b = simulate(cfg, baseline_only=True)
    other = simulate(replace(cfg,agent_draw=1), baseline_only=True)
    pd.testing.assert_frame_equal(a.base.personal,a.law.personal)
    pd.testing.assert_frame_equal(a.base.personal,b.base.personal)
    pd.testing.assert_frame_equal(a.base.ledger,b.base.ledger)
    pd.testing.assert_frame_equal(a.residents,other.residents)
    pd.testing.assert_frame_equal(a.people,other.people)
    for k in ROLLS:
        assert not a.base.personal[k].equals(other.base.personal[k])
    assert not a.base.personal.promoted.equals(other.base.personal.promoted)
    pd.testing.assert_series_equal(a.base.households.shock,other.base.households.shock)
    assert not a.base.households.wages.equals(other.base.households.wages)


def test_learning_and_promotion_follow_prior_months(paired):
    for panel in (paired.base, paired.law):
        e = panel.personal
        n = len(paired.residents)
        assert not e.loc[e.month <= 2, "promoted"].any()
        assert e.promoted.any() and (e.passed & ~e.promoted).any()
        for gate, result, name in CHECKS:
            assert (e[result] == (e[gate] & (e[name+"_roll"] < e[name+"_bp"]))).all()
            assert e[name+"_bp"].between(0,9500).all()
            assert e[name+"_roll"].between(0,9999).all()
        def carry(start, delta, limit):
            before=e[start].to_numpy()[:-n]
            np.testing.assert_array_equal(e[start].to_numpy()[n:], np.minimum(limit,before+delta[:-n]))
        carry("craft", 3*(e.learned & ~e.study_team).to_numpy(), 100)
        carry("team", 3*(e.learned & e.study_team).to_numpy(), 100)
        carry("experience", e.active.to_numpy(), 1000)
        carry("level", e.promoted.to_numpy(), MAX_LEVEL)
        assert e.level.between(0,MAX_LEVEL).all()
        assert e.loc[e.mentor,"connected"].all()
        assert (e.loc[e.promoted, "seat_rank"] <= e.loc[e.promoted, "slots"]).all()
        assert (e.loc[e.passed & ~e.promoted, "seat_rank"] > e.loc[e.passed & ~e.promoted, "slots"]).all()
        assert e.loc[e.promoted,["active","completed","tenured","surviving","eligible","review","passed"]].all().all()
        assert (e.review == (e.eligible & e.review_roll.lt(paired.cfg.review_access*100))).all()
        assert (e[e.job>=0].groupby(["month","job"]).review_roll.nunique() == 1).all()
        not_worker = e.loc[~np.tile(paired.residents.focal,12)]
        assert not not_worker.active.any() and not_worker.learned.any()
        assert not not_worker.promoted.any() and (not_worker.job == -1).all()


def test_earned_pay_and_capacity(paired):
    for panel in [paired.base,paired.law]:
        h,f,ledger = panel.households,panel.firms,panel.ledger
        assert (f.promotions <= f.review_slots).all()
        assert (f.promotions <= f.candidates).all()
        assert h.promoted.sum() == f.promotions.sum() == ledger.promotions.sum()
        assert (h.wage == h.offer_rate+payment(h.offer_rate,h.career_level*RAISE_BP)).all()
        assert (h.wages == (h.hours+h.leave)*h.wage).all()
        assert h.career_premium.max()>0
        assert (f.groupby("month").payroll.sum() == h.groupby("month").wages.sum()).all()
        assert not ledger.residual.any() and not ledger.household_error.any()
        assert h.task_output_bp.isin([-400,-100,0,400,800]).all()


def test_order_independent_seat_lottery():
    firms=np.array([0,1,0,1,0,-1])
    passed=np.array([True,True,True,False,True,False])
    slots=np.array([1,1])
    tie=np.array([11,1,11,0,20,0])
    ids=np.array([4,8,2,7,9,10])
    wins,rank=allocate_reviews(firms,passed,slots,tie,ids)
    assert ids[wins].tolist()==[8,2]
    assert rank.tolist()==[2,1,1,0,3,0]
    ix=np.array([5,2,4,0,3,1])
    other=allocate_reviews(firms[ix],passed[ix],slots,tie[ix],ids[ix])
    np.testing.assert_array_equal(rank[ix],other[1])


def test_skill_improves_chances_without_guarantees():
    z=np.zeros(101,dtype=int)
    p=promotion_probability(20,np.arange(101),z+50,z+6,z,z,z)
    assert np.all(np.diff(p)>=0)
    assert 0 < p[15] < p[50] < p[90] < 10000
    assert chance(95,z+10000).max()==9500
    assert not chance(0,z+10000).any()


def test_zero_rates_and_no_reviews(cfg):
    base = replace(cfg, learning_chance=0, task_chance=0, contact_chance=0)
    x = simulate(base, baseline_only=True)
    e = x.base.personal
    assert not e[["learned","completed","connected","review","promoted"]].any().any()
    assert not x.base.households.career_premium.any()
    y=simulate(replace(cfg,review_access=0,practice_access=0),baseline_only=True)
    assert not y.base.personal[["review","practice","promoted"]].any().any()
    assert y.base.personal.eligible.any()
    stats = summarize(y)["agents"]["paths"][0]["checks"]["promotion"]
    assert stats["expected"] is None and stats["observed"] is None


def test_reference_model_can_still_be_reproduced():
    x = simulate(Experiment(185),baseline_only=True)
    assert x.base.personal is None and summarize(x)["agents"] is None
    assert trace(x,1)["decisions"] is None
    assert "career_premium" not in x.base.households


def test_agent_records_and_statistics(paired):
    s=summarize(paired)
    json.dumps(s,allow_nan=False)
    for label,info in s["agents"]["examples"].items():
        item=trace(paired,s["examples"][label])
        assert len(item["decisions"][1][str(info["person"])]) == 12
        assert info["person"] in [p["person"] for p in item["members"]]
        json.dumps(item, allow_nan=False)
    for panel,out in zip((paired.base,paired.law), s["agents"]["paths"]):
        assert sum(b["workers"] for b in out["bands"])==s["labor_pool"]
        assert sum(b["advanced"] for b in out["bands"])==out["advanced"]
        assert sum(b["awards"] for b in out["bands"])==out["awards"]
        assert out["awards"]==panel.personal.promoted.sum()
        for k,r in out["checks"].items():
            # Sampling tolerance in percentage points, fixed seeds.
            assert abs(r["expected"]-r["observed"])<5, k


def test_skill_memory_survives_new_year(paired):
    path = Horizon(paired)
    result = path.through(3)
    for a,b in zip(paired.ending_worlds, path.worlds):
        for k in ("craft","team","experience","level"):
            assert np.all(getattr(b.agents,k)>=getattr(a.agents,k))
        assert np.any(b.agents.experience>a.agents.experience)
    for row in result:
        for record in row["paths"]:
            assert record["error"]==0 and record["lessons"]>0
            assert 0<=record["promotions"]<=record["reviews"]


def test_service_modes_and_rejected_settings():
    for key,value in [("agent_draw",-1),("agent_draw",1000000),("promotion_chance",96),
                      ("agent_model",2),("contact_chance",True),("task_chance",1.5),
                      ("practice_access",101),("review_access",-1)]:
        with pytest.raises(ValueError):
            Experiment(**{key:value})
    api=Service()
    result=api.execute(dict(config=dict(households=180,agent_model=1,agent_draw=2)))
    info=api.get("/api/household",dict(run=[str(result["serial"])],id=["1"]))
    assert len(info["decisions"][0])==len(info["members"])
    assert result["result"]["agents"]["paths"][0]==result["result"]["agents"]["paths"][1]
