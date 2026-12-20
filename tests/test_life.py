"""Settlement of term accounts, scarce time and every household's wealth bridge."""
from copy import deepcopy
from types import SimpleNamespace
import json

import numpy as np
import pytest

from policylab.society.audit import credit, life
from policylab.society.calendar import Calendar
from policylab.society.families import Families
from policylab.society.ownership import totals
from policylab.society.series import validate
from policylab.society.service import experiment
from policylab.society.settings import Conditions
from tools.society_families import opening
from tools.society_life import BILL, CASES, PAIRS, verify


@pytest.mark.parametrize("key,value",[("depositYears",0),("depositYears",6),("depositYears",True),
                                      ("timeHours",-1),("timeHours",241),("studyHours",0),
                                      ("studyHours",1.5),("careHours",121)])
def test_bad_calendar_or_term(key,value):
    with pytest.raises(ValueError):
        Conditions.parse({key:value})


def test_care_is_shared_and_time_is_conserved_before_tuition():
    c = Conditions(timeHours=100,studyHours=60,careHours=50)
    p = SimpleNamespace(id=np.arange(6),age=np.array([35,36,5,37,5,9]),
                        alive=np.ones(6,bool),home=np.array([0,0,0,1,1,1]))
    h = SimpleNamespace(live=np.ones(2,bool),kids=np.array([1,2]))
    f = SimpleNamespace(p=p,h=h,conditions=c,plants=SimpleNamespace(construction_wage=np.zeros(6,int)))
    t = Calendar(f,np.array([0,1,3]))
    assert t.enroll(0) and not t.enroll(1) and not t.enroll(3)
    t.assign(f)
    assert t.need.tolist()==[100,150] and t.short.tolist()==[0,50]
    assert 0<t.care[0]<t.care[1] and t.care[:2].sum()==100
    assert (t.course+t.care+t.free).tolist()==[100,100,0,100,0,0]
    assert t.denied.tolist()==[False,True,False,True,False,False]
    plant = SimpleNamespace(external=np.array([30000,45000,0,0,0,0]))
    t.outside(plant)
    assert plant.external[0]==30000*t.free[0]//150
    with pytest.raises(ArithmeticError):
        t.post(1,np.array([0]),np.array([1]),np.array([1]))


@pytest.fixture(scope="module")
def world():
    return opening(750,44)


def step(f,y):
    f.year(y,{"dividend":500})
    assert credit(*f.history[-2:])
    r = f.history[-1]
    assert not (r["error"] or r["wealthError"] or sum(r["sectors"].values()))
    return r


def test_principal_follows_the_person_without_topping_up(world):
    f = Families(world,conditions=Conditions(accountLimit=3000,depositYears=3,divorce=90,exits=30))
    r = step(f,2027)
    w = f.wallets
    assert r["newDeposits"]==r["placed"]==r["locked"]>0
    assert not (r["matured"] or r["retainedSavers"])
    saved = {int(w.ids[j]):w.record(j) for j in np.flatnonzero(w.carry)}
    homes = dict(zip(w.ids,w.home,strict=True))
    moved = False
    for y in (2028,2029):
        r = step(f,y)
        assert r["depositOpening"]==f.history[-2]["locked"]
        assert r["releasedEarly"]>0
        assert np.all((w.carried==0)|(w.fresh==0))
        for j in np.flatnonzero(w.carried):
            a = w.record(j)
            if a["person"] not in saved:
                continue
            old = saved[a["person"]]
            assert a["bank"]==old["bank"] and a["due"]==old["due"]==2029
            assert a["placed"]==a["carried"]==old["placed"]
            assert a["principal"]==(0 if y==2028 else a["placed"])
            moved |= homes[a["person"]]!=w.home[j]
    assert moved and r["matured"]>0
    assert np.all(f.p.savings[~f.p.alive]==0)
    assert np.all((f.p.due==0)|(f.p.due>2029))


@pytest.fixture(scope="module")
def joint(world):
    f = Families(world,conditions=Conditions(**CASES["joint"]))
    for y in range(2027,2034):
        r = step(f,y)
        w,h,t = f.wallets,f.h,f.calendar
        assert np.all(w.carry[w.wave!=0]==0)
        assert np.array_equal(w.placed,w.early+w.principal+w.net+w.covered+w.carry)
        assert np.array_equal(f.deposits(),totals(w.home,w.carry,len(h.live)))
        assert np.array_equal(f.book.closing,f.wealth())
        assert np.array_equal(f.book.closing-f.book.opening,sum(f.book.flows.values()))
        assert np.all(f.book.closing[~h.live]==0)
        assert np.all(t.worked+t.absent<=t.free)
        assert np.array_equal(t.care+t.course+t.site+t.free,180*(f.p.alive & (f.p.age>=18)))
        assert r["studyUsed"]==480*r["trainees"]
        assert r["workStudents"] and r["timeCase"]["study"]==40
        assert r["gained"] and r["fell"]
        assert r["riseCase"]["change"]>0>r["dropCase"]["change"]
        assert r["matchedHomes"]==r["gained"]+r["fell"]+r["unchanged"]
    return f.history


def test_annual_income_and_assets_remain_separate(joint):
    assert joint[1]["locked"] and joint[2]["retainedSavers"] and joint[3]["matured"]
    for row in joint[1:]:
        for b in (row["riseCase"],row["dropCase"]):
            assert b["opening"]+sum(b["flows"].values())==b["closing"]
            assert b["change"]==sum(b["end"][k]-v for k,v in b["start"].items())
            assert b["end"]["mortgage"]<=0 and b["end"]["arrears"]<=0
        for a in row["lenders"]:
            assert a["saverCarry"]<=a["cash"]
            if a["closed"]:
                assert not a["saverCarry"]


def test_reject_misreported_schedules_balances_and_principal(joint):
    for key in ("locked","depositOpening","newDeposits","studyUsed","freeHours","timeShort",
                "startWealth","endWealth","matchedHomes","wealthError"):
        bad = deepcopy(joint[2])
        bad[key] += 1
        assert not credit(joint[1],bad),key
    for key in ("saverNew","saverOpening","estateExit","saverCarry"):
        bad = deepcopy(joint[2])
        bad["lenders"][0][key] += 100
        assert not credit(joint[1],bad),key
    for key in ("riseCase","dropCase"):
        bad = deepcopy(joint[2])
        bad[key]["flows"]["wages"] += 1
        assert not life(joint[1],bad)


def test_late_household_lookup_never_changes_decisions(world):
    params=dict(years=3,conditions=CASES["joint"],law=BILL,follow=3)
    for invalid in [True,0,1.2,-4]:
        with pytest.raises(ValueError):
            experiment(world,dict(params,inspect=invalid))
    origin = experiment(world,params)
    extra = experiment(world,dict(params,inspect=751))
    assert extra["scope"]["inspect"]==751
    json.dumps(extra,allow_nan=False)
    for name,p in extra["paths"].items():
        seen = False
        for r,standard in zip(p["rows"][1:],origin["paths"][name]["rows"][1:],strict=True):
            inspected = r.pop("inspected")
            assert r==standard
            if inspected:
                assert inspected["household"]==751
                if inspected["active"]:
                    assert sum(a["locked"] for a in inspected["accounts"])==inspected["end"]["savings"]
                    assert sum(a["care"] for a in inspected["calendar"]["people"])+inspected["calendar"]["short"]==inspected["calendar"]["need"]
                    seen = True
        assert seen


def test_study_and_one_variable_at_a_time():
    result = verify()
    x = result["summary"]
    assert x["annual"]["heldFirst"]==0 and x["term"]["heldFirst"]>0
    assert x["joint"]["workStudents"] and x["joint"]["timeBudget"]
    assert x["short"]["studyUsed"]==240*x["short"]["trainees"]
    for key,names in PAIRS.items():
        spec = result["pairs"][key]
        assert validate(spec)==spec
        left,right = [p["conditions"] for p in spec["plans"]]
        assert sum(left[k]!=right[k] for k in left)==1
        for plan,name in zip(spec["plans"],names,strict=True):
            assert Conditions.parse(plan["conditions"])==Conditions(**CASES[name])
