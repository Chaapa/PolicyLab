"""Childcare staffing, group sizes, public spending and household time."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.audit import credit, services
from policylab.society.calendar import Calendar
from policylab.society.care_market import arrange
from policylab.society.families import Families
from policylab.society.law import compile_law
from policylab.society.series import validate
from policylab.society.service import calculate, DEFAULTS
from policylab.society.settings import Conditions, FOUNDATION
from policylab.state.markets import Random
from tools import society_care as study
from tools.society_families import opening
from tools.society_recovery import BILL

PUBLISHED = Path(__file__).resolve().parents[1]/"docs/review-0.34/care"


@pytest.mark.parametrize("name,bad",[("careMode",-1),("careMode",5),("careMode",True),
                                    ("careWage",0),("careOverhead",51),("careBudget",-1),
                                    ("careWage",20.0),("careBudget",10001)])
def test_bad_options(name,bad):
    with pytest.raises(ValueError):
        Conditions.parse({name:bad})


def market(mode,cash=0,local=True,age=3,staff=True,opening=10000,floor=1516,**settings):
    # A family with one adult, one child, and a second household with one carer.
    p = SimpleNamespace(id=np.array([1,2,3]),home=np.array([0,0,1]),age=np.array([33,age,32]),
                        alive=np.ones(3,bool),wage=np.full(3,50000),potential=np.full(3,60000),
                        work=np.ones(3,bool),careWorker=np.array([False,False,staff]))
    h = SimpleNamespace(key=np.arange(2),region=np.array([0,0 if local else 1]),kids=np.array([1,0]),
                        adults=np.ones(2,int),arrears=np.array([100,0]),live=np.ones(2,bool),
                        cash=np.array([20200+cash,15000]))
    c = Conditions(**dict(dict(timeHours=60,careMode=mode,careHours=60,nurseryHours=100,
                               nannyHours=100,publicLimit=0,funding=1),**settings))
    f = SimpleNamespace(p=p,h=h,conditions=c,plants=SimpleNamespace(construction_wage=np.zeros(3,int)),
                        districtHomes=np.array([100,0]),original=100,budget=opening)
    t = Calendar(f,np.array([0,2]))
    arrange(t,f,Random(42,0,2027),floor)
    t.assign(f)
    assert f.budget==opening-t.market["carePublic"]
    assert t.market["carePublic"]==t.market["careDiscount"]+t.market["careExpansion"]
    assert not (t.shift+t.free+t.care>c.timeHours).any()
    assert h.cash[0]>=20200
    return t


def test_targeting_pays_for_missing_hours_and_preserves_family_reserve():
    for k in (1,2,3):
        case = market(k)
        assert case.short[0]==60 and not case.purchased.any() and not case.market["carePublic"]
    t = market(4)
    assert t.short[0]==0 and t.purchased[0]==60 and t.care[0]==60
    assert t.services["nursery"][1][0]==0 and t.discounts["nursery"][0]==60*6*12
    assert t.shift.tolist()==[0,0,12] and t.staff_pay[2]==12*20*12
    assert t.market["careHelped"]==1 and t.market["careInputs"]==60*2*12
    assert market(4,cash=30*6*12).market["careDiscount"]==30*6*12
    assert market(4,cash=60*6*12).market["careDiscount"]==0


def test_staff_cannot_be_borrowed_from_another_district_or_used_twice():
    for options in (dict(local=False),dict(staff=False)):
        t = market(4,**options)
        assert not t.purchased.any() and not t.staff_pay.any() and not t.market["carePublic"]
    t = market(1,cash=100000)
    assert t.services["nursery"][0][0]==100 and t.services["nanny"][0][0]==20
    assert t.providers["nanny"]["available"]==[40,0] and t.shift[2]==40
    limited = market(4,age=1,careBudget=500)
    assert limited.purchased[0]==10000//(22*12)
    t = market(4,age=1,careBudget=500,opening=50000)
    assert t.services["nanny"][0][0]==60 and not t.services["nursery"][0].any()
    assert t.market["careStaffHours"]==720 and t.free[2]==0


def test_budget_uses_available_credit_and_refunds_incomplete_groups():
    t = market(4,opening=7*6*12,nannyHours=0)
    assert t.market["careAuthorized"]==7*6*12 and t.market["careUnused"]==2*6*12
    assert t.purchased[0]==5 and t.market["carePublic"]==5*6*12
    assert market(4,opening=-1).market["carePublic"]==0
    assert market(4,opening=-100,publicLimit=10).market["careAuthorized"]==900
    for mode in (2,3,4):
        t = market(mode,careBudget=0,cash=500)
        assert not t.market["carePublic"] and t.purchased[0]==5


def test_extra_capacity_and_half_price_never_charge_for_undelivered_hours():
    t = market(2,cash=100000,nannyHours=0,nurseryHours=50)
    assert t.purchased[0]==120 and t.market["careAdded"]==70*12
    assert t.market["careExpansion"]==70*2*12 and not t.market["careDiscount"]
    assert t.services["nursery"][1][0]==120*6*12
    half = market(3,cash=50000,nannyHours=0)
    assert half.discounts["nursery"][0]==half.services["nursery"][1][0]==100*3*12
    floor = market(1,cash=100000,floor=2550)
    assert floor.market["careWage"]==26 and floor.providers["nursery"]["rate"]==8
    assert floor.providers["nanny"]["rate"]==28 and floor.market["careSurplus"]>=0


@pytest.fixture(scope="module")
def world():
    return opening(750,342)


@pytest.mark.parametrize("mode",[1,2,3,4])
def test_actual_workers_household_accounts_and_government(world,mode):
    f = Families(world,conditions=replace(FOUNDATION,careMode=mode,incomeLink=100))
    staff = 0
    for year in range(2027,2031):
        f.year(year,{"dividend":500,"wage":2101})
        r,t = f.history[-1],f.calendar
        assert credit(*f.history[-2:])
        assert np.all(t.shift+t.care+t.site+t.course+t.worked+t.absent<=t.month)
        assert np.all(f.p.wage>=t.staff_pay)
        assert np.all(f.p.work[t.shift>0])
        assert r["carePayroll"]==int(t.staff_pay.sum())==r["careStaffHours"]*22
        assert r["careReceipts"]==r["carePayroll"]+r["careInputs"]+r["careSurplus"]
        assert not r["wealthError"] and not sum(r["sectors"].values())
        assert services(json.loads(json.dumps(r,sort_keys=True)))
        staff += r["careStaff"]
        for key in ("carePayroll","carePublic","careSurplus","careInputs","careStaffHours","careUnused"):
            assert not services(dict(r,**{key:r[key]+1}))
        bad = deepcopy(r)
        bad["providers"]["nursery"]["shifts"][0] += 1
        assert not services(bad)
    assert staff>0

def test_all_paths_and_equal_rates_survive_json_ordering(world):
    cfg = replace(FOUNDATION,careMode=4,nurseryRate=25,nannyRate=25)
    result = calculate(world,compile_law(BILL,world.layout),years=3,follow=1,branch=0,
                       channels=DEFAULTS["channels"],conditions=cfg)
    for path in result["paths"].values():
        for r in path["rows"][1:]:
            assert services(json.loads(json.dumps(r,sort_keys=True)))
            assert r["carePublic"]<=r["careBudget"]==75000


def test_published_comparisons_and_plans():
    checked = study.verify(PUBLISHED)
    assert len(checked["results"])==30 and len(study.plans())==6
    for name,pair in study.PAIRS.items():
        spec = json.loads((PUBLISHED/f"{name}.json").read_text(encoding="utf-8"))
        a,b = validate(spec)["plans"]
        assert a["conditions"]["careMode"]==study.CASES[pair[0]].careMode
        assert dict(a,conditions=dict(a["conditions"],careMode=study.CASES[pair[1]].careMode))==b
