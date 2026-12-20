"""One fund, one clock, real purchases and a fixed panel of initial residents."""
from copy import deepcopy
from types import SimpleNamespace
import csv
import json

import numpy as np
import pytest

from policylab.society.audit import credit
from policylab.society.calendar import Calendar
from policylab.society.childcare import arrange, slots
from policylab.society.crisis import resolve
from policylab.society.families import Families
from policylab.society.series import cohorts, validate
from policylab.society.settings import Conditions
from policylab.state.markets import Random
from tools.society_families import opening
from tools.society_recovery import CASES, PAIRS, SAVED, summarize, verify


@pytest.mark.parametrize("name,bad",[("reopenYears",-1),("reopenYears",6),("nurseryRate",0),
    ("nannyRate",101),("nurseryHours",30001),("nannyHours",-1),("courseScale",True),("courseScale",2)])
def test_bad_options(name,bad):
    with pytest.raises(ValueError):
        Conditions.parse({name:bad})


def test_reopen_only_after_full_wait_and_full_payment():
    bank = SimpleNamespace(capital=np.array([-5,-1,0]),reserves=np.array([50,55,60]),
                           initial_equity=np.full(3,10),closed=np.zeros(3,bool),backstop=21)
    records = [{},{},{}]
    initial = bank.reserves.copy()
    z = resolve(bank,records,1,2)
    assert z["banksClosed"]==3 and not z["banksReopened"] and z["safetyLeft"]==21
    z = resolve(bank,records,1,2)
    assert z["banksClosed"]==3 and not z["reopenDenied"]
    assert all(r["idleYears"]==1 for r in records)
    z = resolve(bank,records,1,2)
    assert z["banksReopened"]==2 and z["reopenDenied"]==1
    assert z["reopenSpent"]==.21 and not z["safetyLeft"] and not z["recapitalized"]
    assert bank.capital.tolist()==[-5,10,10]
    assert (bank.reserves-initial).tolist()==[0,11,10]
    z = resolve(bank,records,1,2)
    assert z["banksClosed"]==1 and not z["banksReopened"] and z["reopenDenied"]==1
    assert [b["idleYears"] for b in records]==[3,0,0]


def test_immediate_rescue_and_late_restart_do_not_use_the_same_money():
    bank = SimpleNamespace(capital=np.array([0,-3,8]),reserves=np.full(3,50),
                           initial_equity=np.full(3,10),closed=np.array([True,False,False]),backstop=14)
    r = resolve(bank,[{},{},{}],2,1)
    assert r["recapitalized"]==r["reopenDenied"]==1 and not r["banksReopened"]
    assert r["safetyLeft"]==1 and bank.closed.tolist()==[True,False,False]


def test_order_and_partial_capacity_are_local():
    z = np.array([0,1,0,0,1])
    paid,used,demand = slots(z,np.array([7,3,6,6,0]),np.array([9,100]),
                            np.array([0,0,1,2,0]),np.arange(5))
    assert paid.tolist()==[0,3,3,6,0]
    assert used.tolist()==[9,3] and demand.tolist()==[19,3]


def test_price_age_cash_and_no_repeat_purchase():
    # One two-year-old, an infant, a school child and a household with no surplus.
    p = SimpleNamespace(id=np.arange(8),home=np.repeat(np.arange(4),2),
                        age=np.array([33,2,34,1,28,8,36,3]),alive=np.ones(8,bool),
                        wage=np.full(8,40000),potential=np.full(8,42000))
    h = SimpleNamespace(key=np.arange(4),region=np.zeros(4,int),kids=np.ones(4,int),
                        adults=np.ones(4,int),arrears=np.full(4,100),live=np.ones(4,bool),
                        cash=np.array([50000,50000,20200+14*12*5,20200]))
    c = Conditions(timeHours=100,nurseryHours=1000,nannyHours=1000,careHours=40)
    f = SimpleNamespace(p=p,h=h,conditions=c,plants=SimpleNamespace(construction_wage=np.zeros(8,int)),
                        districtHomes=np.array([100]))
    t = Calendar(f,np.arange(0,8,2))
    start = h.cash.copy()
    arrange(t,f,Random(42,0,2027))
    t.assign(f)
    assert t.services["nursery"][0].tolist()==[80,0,0,0]
    assert t.services["nanny"][0].tolist()==[0,80,5,0]
    assert (start-h.cash).tolist()==[80*6*12,80*14*12,5*14*12,0]
    assert h.cash.min()==20200
    assert t.care[::2].tolist()==[0,0,35,80]
    assert np.array_equal(t.care[::2]+t.purchased+t.short,t.need)


@pytest.fixture(scope="module")
def world():
    return opening(750,42)


def test_course_hours_only_change_skill_after_payroll(world):
    def one(case,**options):
        f = Families(world,conditions=Conditions(**dict(CASES[case],**options)))
        f.year(2027,{"dividend":500})
        return f
    flat,scaled = one("short"),one("scaled")
    assert np.array_equal(flat.p.wage,scaled.p.wage)
    assert np.array_equal(flat.decisions.trained,scaled.decisions.trained)
    assert np.array_equal(flat.wealth(),scaled.wealth())
    assert np.all(scaled.calendar.gain<=flat.calendar.gain)
    assert np.array_equal(flat.p.craft-scaled.p.craft,flat.calendar.gain-scaled.calendar.gain)
    assert np.array_equal(flat.p.potential-scaled.p.potential,410*(flat.p.craft-scaled.p.craft))
    assert 0<scaled.history[-1]["skillGain"]<flat.history[-1]["skillGain"]
    mid = one("scaled",studyHours=40)
    assert np.array_equal(one("both").p.craft,mid.p.craft)
    long = one("scaled",studyHours=80,timeHours=200).decisions.course[2]
    assert len(long) and np.all(long%2==0) and long.min()>=4 and long.max()<=12


@pytest.mark.parametrize("rollover",[66,5])
def test_household_time_provider_receipts_and_balances(world,rollover):
    options = dict(CASES["scaled"],rollover=rollover,safetyFund=1000 if rollover==5 else 100)
    f = Families(world,conditions=Conditions(**options))
    assert np.array_equal(cohorts(f)["childFamilies"],f.h.kids>0)
    for year in range(2027,2037):
        f.year(year,{"dividend":500})
        r,t = f.history[-1],f.calendar
        assert credit(*f.history[-2:])
        assert r["careReceipts"]==r["nurseryPaid"]+r["nannyPaid"]>0
        assert not sum(r["sectors"].values())
        assert r["sectors"]["childcare"]==100*r["careReceipts"]
        assert r["careNeeded"]==r["nannyUsed"]+r["nurseryUsed"]+r["careUsed"]+r["timeShort"]
        assert r["skillGain"]==t.gain.sum()
        for key in ("nanny","nursery"):
            assert np.array_equal(f.book.flows[key],-t.services[key][1])
        for b in r["lenders"]:
            if b["reopened"]:
                assert not (b["advances"] or b["saverStart"] or b["notes"])
        a = r["careCase"]
        assert a["need"]==a["short"]+sum(x["hours"] for x in a["paidCare"].values())+sum(p["care"] for p in a["people"])
    if rollover==5:
        closed,restored,opened = f.history[4:7]
        assert closed["banksClosed"]==restored["banksReopened"]==3
        assert not restored["depositors"] and not restored["returnEver"]
        assert 0<opened["returnEver"]==opened["returnSavers"]<=opened["returnBase"]==closed["returnBase"]
        assert restored["safetyOpening"]-restored["safetyLeft"]==round(restored["reopenSpent"]*100)
        bad = deepcopy(restored)
        bad["lenders"][0]["idleYears"] += 1
        assert not credit(closed,bad)
    else:
        assert all(not x["banksClosed"] and not x["banksReopened"] and not x["returnBase"] for x in f.history[1:])
        assert r["safetyOpening"]==r["safetyLeft"]==750*100*100
    for name in ("skillGain","careReceipts","nurseryUsed","timeShort","reopenSpent","banksReopened","returnBase"):
        bad = deepcopy(r)
        bad[name] += 999999
        assert not credit(f.history[-2],bad),name
    bad = deepcopy(r)
    bad["providers"]["nursery"]["receipts"][0] += 1
    assert not credit(f.history[-2],bad)


def test_study_pairs_and_total_shutdown():
    d = verify()
    assert d["panel"]>0 and d["summary"]["base"]["banksClosed"]==3
    assert d["summary"]["restart"]["returnEver"]>0
    assert d["summary"]["scaled"]["pointsPerCourse"]<d["summary"]["short"]["pointsPerCourse"]
    for k,names in PAIRS.items():
        spec = d["pairs"][k]
        assert validate(json.loads(json.dumps(spec)))==spec
        left,right = [p["conditions"] for p in spec["plans"]]
        assert sum(left[k]!=right[k] for k in left)==1
        assert all(Conditions(**a)==Conditions(**CASES[name]) for a,name in zip((left,right),names,strict=True))
    with (SAVED/"recovery.csv").open(encoding="utf-8") as file:
        rows=[{k:v if k=="case" else int(v) for k,v in x.items()} for x in csv.DictReader(file)]
    assert len(rows)==300
    for field in ("returnEver","spentCents","tracked","careReceipts","panelHours","studyUsed"):
        bad=deepcopy(rows)
        bad[0][field]+=10**10
        with pytest.raises(ValueError):
            summarize(bad)
