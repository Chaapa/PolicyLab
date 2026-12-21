"""Income-source accounting, continuity and independent comparison checks."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.audit import income_balances
from policylab.society.calendar import Calendar
from policylab.society.families import Families
from policylab.society.income import nonlabor, outside_offer, split
from policylab.society.kinship import extend
from policylab.society.law import compile_law
from policylab.society.series import replicate, validate
from policylab.society.service import calculate, DEFAULTS
from policylab.society.settings import Conditions, FOUNDATION, INITIAL
from policylab.state.library import digest
from policylab.state.regions import ACTIVE
from tools.society_families import opening
from tools.society_recovery import BILL
from tools.society_transition import verify, read, check_pairs, stability
from tools.transition_panel import groups
from tools.transition_rent import attribute, verify as verify_rent

PUBLISHED = Path(__file__).resolve().parents[1]/"docs/review-0.35/income"


@pytest.mark.parametrize("bad",[-1,101,True,50.0,"100"])
def test_income_weight_requires_percentage(bad):
    assert INITIAL.incomeLink==FOUNDATION.incomeLink==0
    with pytest.raises(ValueError):
        Conditions.parse(dict(incomeLink=bad))


def test_profiles_anchored_to_existing_cells_and_archives():
    people = ACTIVE.people
    d = json.loads((people/"income-sources.json").read_text())
    m = json.loads((people/"acs.json").read_text())
    assert d["cells"]==digest(people/"cells.csv")==m["cells_sha256"]
    assert d["sources"]=={k:m["sources"][k]["sha256"] for k in ("csv_hco.zip","csv_pco.zip")}
    assert len(d["profiles"])==len((people/"cells.csv").read_text().splitlines())-1==64
    for p in d["profiles"]:
        assert p["hourly"]>0 and p["records"]>=20 and len(p["mixes"])==4
        assert 10000<=p["annualHoursBP"]<=520000 and type(p["pooledHours"]) is bool
        for mix in p["mixes"]:
            shares = [mix[k] for k in ("secondary","retirement","other")]
            assert min(shares)>=0 and sum(shares)<=d["scale"]


def test_whole_dollars_leave_empty_household_unassigned():
    home = np.array([1,0,1,1,0,2])
    eligible = np.array([True,False,True,True,True,False])
    assigned = split(home,eligible,np.array([20,11,17]))
    assert assigned.tolist()==[4,0,4,3,20,0]
    assert not split(home,~np.ones(6,bool),np.array([3,5,7])).any()


@pytest.fixture(scope="module")
def world():
    return opening(500,42)


def test_opening_is_unchanged_and_paid_only_once(world):
    control = Families(world)
    linked = Families(world,conditions=Conditions(incomeLink=100))
    start,p = linked.opening_income,linked.p
    assert np.array_equal(control.h.gross,linked.h.gross)
    assert np.array_equal(control.p.work,p.work)
    assert np.array_equal(sum(start["sources"].values())+start["focal"],start["gross"])
    assert start["sources"]["unassigned"].sum()>0
    assert not p.linkPay[start["primary"] | ~p.work].any()
    assert not p.linkPension[p.work | (p.age<66)].any()
    assert not p.linkOther[p.age<18].any()
    assert p.linkPay.sum()==start["sources"]["openPay"].sum()>0
    assert p.linkPension.sum()==start["sources"]["openPension"].sum()>0
    assert p.linkOther.sum()==start["sources"]["openOther"].sum()>0


def test_offer_lost_after_interruption_and_hours_limit_pay():
    p = SimpleNamespace(linkPay=np.array([24000,30000,1]),linkHours=np.array([80,90,10]),
                        potential=np.array([40000]*3),linkPotential=np.array([40000]*3))
    pay,hours = outside_offer(p,np.array([40000,0,40000]),1500,100)
    assert pay.tolist()==[24000,0,1800]
    assert hours.tolist()==[80,150,10]
    diary = SimpleNamespace(free=np.array([40,160,50]),worked=np.zeros((12,3),int))
    plant = SimpleNamespace(external=pay,outsideHours=hours)
    Calendar.outside(diary,plant)
    assert plant.external.tolist()==[12000,0,1800]
    assert (diary.worked==[40,0,10]).all()
    pay,hours = outside_offer(p,np.array([40000]*3),1500,50)
    assert pay[:2].tolist()==[32000,40000] and hours[:2].tolist()==[115,150]


def test_other_income_follows_original_adult_and_pensions_need_eligibility():
    p = SimpleNamespace(home=np.array([0,1]),alive=np.array([True,True]),
                        work=np.array([False,True]),age=np.array([68,67]),
                        potential=np.array([30000,30000]),linkOther=np.array([600,0]),
                        linkPension=np.array([26000,0]))
    f = SimpleNamespace(p=p,h=SimpleNamespace(live=np.ones(2,bool)),conditions=Conditions(incomeLink=100))
    assert [a.tolist() for a in nonlabor(f)]==[[26000,0],[600,0]]
    p.home[0] = 1
    p.work[1] = False
    extend(p,1,home=0,alive=True,age=25)
    assert [a.tolist() for a in nonlabor(f)]==[[0,41200],[0,600]]
    p.alive[0] = False
    assert [a.tolist() for a in nonlabor(f)]==[[0,15200],[0,0]]


def test_income_across_four_paths_and_corrupted_counters(world):
    cfg = replace(FOUNDATION,incomeLink=100)
    result = calculate(world,compile_law(BILL,world.layout),years=4,follow=1,branch=0,
                       channels=DEFAULTS["channels"],conditions=cfg)
    assert json.dumps(result,allow_nan=False)
    for path in result["paths"].values():
        for r in path["rows"][1:]:
            assert income_balances(r)
            assert r["sectorError"]==r["wealthError"]==0
            assert -r["sectors"]["outsideIncome"]==100*r["continuedOther"]>0
            assert not income_balances(dict(r,continuedOther=r["continuedOther"]+1))
            assert not income_balances(dict(r,sectors=dict(r["sectors"],outsideIncome=0)))
        first = path["rows"][1]
        assert not income_balances(dict(first,incomeJumps=first["incomeComparable"]+1))
        bad = deepcopy(first)
        bad["incomeBridge"]["accounts"]["unassigned"] += 1
        assert not income_balances(bad)


def test_intersection_does_not_hide_zeroes_and_classifies_members_first():
    a = np.ones(5,bool)
    p = dict(live=a,stable=a.copy(),jobs=a.copy(),gross=[a.astype(int),a.astype(int)])
    b = deepcopy(p)
    b["live"][4] = b["stable"][3] = b["jobs"][2] = False
    b["gross"][1][1] = 0
    masks,positive = groups([p,b])
    assert [np.flatnonzero(m).tolist() for m in masks.values()]==[[0,1],[2],[3]]
    assert not positive[1] and masks["sameWorkers"][1]


def test_published_cohorts_and_funding_are_reproducible():
    result = verify(PUBLISHED)
    assert len(verify_rent(PUBLISHED)["results"])==4
    assert len(result["results"])==72 and len(result["long"])==20
    rows = read(PUBLISHED,"transition.csv")
    rows[6]["n"] -= 1
    with pytest.raises(ValueError):
        check_pairs(rows)
    years = read(PUBLISHED,"stability.csv")
    years[0]["sectorError"] = 1
    with pytest.raises(ValueError):
        stability(years)


def test_rent_threshold_is_inclusive_and_effects_are_symmetric():
    a = np.array([[1000,1000],[40000,50000],[0,0],[0,0],[0,0]])
    b = np.array([[1300,1000],[40000,50000],[0,0],[0,0],[20000,0]])
    forward,back = attribute(a,b),attribute(b,a)
    assert forward["matchedA"]==50 and forward["matchedB"]==0
    assert forward["other"]==pytest.approx(-50)
    for k in ("rent","external","localAndSite","pension","other"):
        assert forward[k]==pytest.approx(-back[k])


@pytest.mark.parametrize("case",["reference","combined"])
def test_paired_plans_isolate_income_switch(case):
    spec = validate(json.loads((PUBLISHED/f"{case}-plan.json").read_text(encoding="utf-8")))
    a,b = spec["plans"]
    assert dict(a,conditions=dict(a["conditions"],incomeLink=100))==b
    assert a["conditions"]["incomeLink"]==0
    spec["config"]["households"] = 500
    comparisons = replicate(validate(spec),142)["panels"]["BA.absent"]
    for row in comparisons[1:]:
        d = row["delta"]
        assert d["income"]==d["payroll"]+d["continuedOther"]+d["pensions"]
        assert d["continuedOther"]>0
