"""Regression checks for the timing, price and incidence of expected work."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.audit import outlook
from policylab.society.calendar import Calendar
from policylab.society.choices import TRAIN
from policylab.society.families import Families
from policylab.society.law import compile_law
from policylab.society.outlook import Outlook, update
from policylab.society.series import validate
from policylab.society.service import calculate, DEFAULTS
from policylab.society.settings import Conditions
from tools import society_outlook as study
from tools.society_families import opening
from tools.society_recovery import BILL

PUBLISHED = Path(__file__).resolve().parents[1]/"docs/review-0.37/outlook"


@pytest.mark.parametrize("name,value",[("outlook",True),("outlook",-1),("outlook",3),
                                       ("recentWeight",0),("recentWeight",101),("recentWeight",50.0)])
def test_bad_forecast_settings(name,value):
    with pytest.raises(ValueError):
        Conditions.parse({name:value})


def test_first_observation_is_not_blended_with_an_invented_zero():
    old,now = np.array([0,31,150,90]),np.array([115,30,0,180])
    seen = np.array([False,True,True,True])
    assert update(old,now,seen,50).tolist()==[115,31,75,135]
    assert update(old,now,seen,100).tolist()==now.tolist()


def example(mode=2,study_hours=40):
    p = SimpleNamespace(id=np.array([1,2,3]),home=np.zeros(3,int),alive=np.ones(3,bool),
                        age=np.array([33,35,8]),diaries=np.array([2,1,0]),
                        expectedHours=np.array([1800,600,0]),expectedPay=np.array([36000,12000,0]))
    f = SimpleNamespace(p=p,h=SimpleNamespace(kids=np.array([1]),live=np.ones(1,bool)),
                        conditions=Conditions(outlook=mode,timeHours=180,studyHours=study_hours,careHours=100),
                        plants=SimpleNamespace(construction_wage=np.zeros(3,int)))
    t = f.calendar = Calendar(f,np.array([0,1]))
    x = Outlook(f,t.idx,np.zeros((2,6)),TRAIN)
    f.decisions = SimpleNamespace(outlook=x)
    return f,t,x


def test_incremental_cost_excludes_hours_already_lost_to_care():
    f,t,x = example(mode=1)
    assert x.available.tolist()==[1560,1560]
    assert x.lost.tolist()==[480,0]
    assert x.cost.tolist()==[9600,0]
    assert x.penalty.tolist()==pytest.approx([12*9600/10800,0])
    assert t.free.tolist()==[180,180,0] and not t.course.any()
    t.assign(f)
    assert t.care.tolist()==[50,50,0] and not x.transfer.any()


def test_sharing_moves_hours_once_and_cannot_create_new_places():
    f,t,x = example()
    t.assign(f)
    assert t.care.tolist()==[18,82,0]
    assert x.transfer.tolist()==[-32,32,0]
    assert x.lost.tolist()==[336,0] and x.cost.tolist()==[6720,0]
    assert not t.short.any() and not t.purchased.any()
    assert np.array_equal(t.care+t.free,[180,180,0])


def test_no_pressure_for_blocked_option_or_impossible_schedule():
    f,t,_ = example()
    scores = np.zeros((2,6))
    scores[0,TRAIN] = -np.inf
    assert not Outlook(f,t.idx,scores,TRAIN).penalty.any()
    t.room[:] = t.study-1
    assert not Outlook(f,t.idx,np.zeros_like(scores),TRAIN).eligible.any()


@pytest.fixture(scope="module")
def world():
    return opening(950,42)


def path(run,mode,years=3,**changes):
    family = Families(run,conditions=replace(study.BASE,outlook=mode,**changes))
    for year in range(2027,2027+years):
        family.year(year,{})
    return family


def test_forecast_does_not_consume_a_future_job_or_course(world):
    baseline = path(world,0)
    a = path(world,2)
    b = path(world,2,recentWeight=100)
    for k in ("trainees","payroll","workHours","careUsed","strategies","skillGain","carePublic","endWealth"):
        assert baseline.history[1][k]==a.history[1][k]==b.history[1][k]
        assert a.history[2][k]==b.history[2][k]
    assert a.history[1]["forecastPeople"]==0 and a.history[1]["outlookCase"] is None
    assert a.history[2]["reconsidered"]>0 and a.history[2]["careMoved"]>0
    assert a.history[3]["forecastHours"]!=b.history[3]["forecastHours"]
    assert path(world,2,2,timeHours=0).history==path(world,0,2,timeHours=0).history


def test_forecast_tracks_regular_pay_and_survives_household_changes(world):
    f = Families(world,conditions=replace(study.BASE,outlook=2,recentWeight=100,arrivals=50))
    f.year(2027,{})
    t,p = f.calendar,f.p
    construction = np.pad(f.plants.construction_wage,(0,len(p.id)-len(f.plants.construction_wage)))
    assert t.staff_pay.sum()>0
    assert np.array_equal(p.expectedHours,t.worked.sum(axis=0))
    assert np.array_equal(p.expectedPay+t.staff_pay+construction,p.wage)
    previous = {int(p.id[i]):(int(p.expectedHours[i]),int(p.expectedPay[i])) for i in t.idx}
    f.year(2028,{})
    x = f.decisions.outlook
    assert (~x.seen[x.idx]).any()
    for i in x.idx:
        assert bool(x.seen[i])==(int(p.id[i]) in previous)
        assert (x.hours[i],x.pay[i])==previous.get(int(p.id[i]),(0,0))


@pytest.mark.parametrize("mode",[1,2])
def test_explanations_and_audit_cover_all_branches(world,mode):
    result = calculate(world,compile_law(BILL,world.layout),years=3,follow=1,branch=0,
                       channels=DEFAULTS["channels"],conditions=replace(study.BASE,outlook=mode))
    for path in result["paths"].values():
        for r in path["rows"][1:]:
            assert outlook(json.loads(json.dumps(r)))
            assert not r["budgetError"] and not r["wealthError"]
            if mode==1:
                assert not r["careMoved"] and not r["careAdjusted"]
            d = r["profile"]["decision"]
            if d:
                assert d["outlook"]["person"]==r["profile"]["person"]
                for i,v in enumerate(d["scores"]):
                    if v is not None:
                        assert v==pytest.approx(sum(d[k][i] for k in ("base","memory","social","strategy","timeCost")),abs=.031)
        assert not outlook(dict(r,choseWork=r["reconsidered"]+1))
        assert not outlook(dict(r,forecastError=-1))
        assert not outlook(dict(r,careMoved=r["careMoved"]+1))
        bad = deepcopy(r)
        bad["outlookCase"]["cost"] += 1
        assert not outlook(bad)


def test_published_diaries_and_comparison_plans():
    data = study.verify(PUBLISHED)
    assert len(data["results"])==2*5*4
    for group in study.GROUPS:
        rows = data["results"]
        for year in study.YEARS:
            baseline = rows[f"{group}.control.{year}"]
            both = rows[f"{group}.joint.{year}"]
            assert both["smoothError"]==both["forecastError"]
            assert baseline["scored"]>0 if year>2027 else baseline["scored"]==0
            if year<=2028:
                assert baseline["smoothError"]==baseline["lastError"]
            else:
                assert baseline["lastCloser"]>0 and baseline["smoothCloser"]>0
    for name,pair in study.PAIRS.items():
        spec = validate(json.loads((PUBLISHED/f"{name}.json").read_text(encoding="utf-8")))
        a,b = spec["plans"]
        assert a["draft"]==b["draft"] and a["channels"]==b["channels"]
        assert [Conditions.parse(x["conditions"]) for x in (a,b)]==[study.CASES[k] for k in pair]
        assert sum(v!=b["conditions"][k] for k,v in a["conditions"].items())==1
