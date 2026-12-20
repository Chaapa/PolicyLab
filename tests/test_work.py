"""Annual application pool, job transitions, funded payments and bank reconciliation."""
from copy import deepcopy
from types import SimpleNamespace
import json

import numpy as np
import pytest

from policylab.society.audit import check_year
from policylab.society.enterprises import SecuredFinance
from policylab.state.industry import allocate
from policylab.society.families import Families
from policylab.society.funding import apportion,service
from policylab.society.service import experiment
from policylab.society.settings import Conditions
from policylab.society.work import Recruitment,retain
from policylab.state.markets import Random
from policylab.state.policy import BASE
from tools.society_families import opening
from tools.society_work import BILL,verify


@pytest.fixture(scope="module")
def world():
    return opening(1300,44)


@pytest.fixture(scope="module")
def result(world):
    return experiment(world,dict(years=6,law=BILL,conditions=dict(hiringCycle=2,funding=1,publicLimit=5000)))


@pytest.mark.parametrize("key,value",[("hiringCycle",3),("hiringCycle",True),("funding",-1),
                                      ("publicLimit",1.5),("publicLimit",-1)])
def test_bad_work_settings(key,value):
    with pytest.raises(ValueError):
        Conditions.parse({key:value})


def test_retention_uses_location_occupation_skill_and_floor():
    f=SimpleNamespace(id=np.arange(2),region=np.array([0,1]),sector=np.array([1,1]))
    p=SimpleNamespace(employer=np.array([0,0,1,1,-1]),home=np.arange(5),trade=np.array([1,1,1,0,1]),
                      work=np.zeros(5,bool),contract=np.array([2300,1600,1800,1900,0]))
    h=SimpleNamespace(region=np.array([0,0,0,1,1]))
    seats=np.array([1,2])
    assert retain(f,p,h,np.arange(5),seats,np.arange(5),2000)==1
    assert seats.tolist()==[0,2] and p.employer.tolist()==[-1,0,-1,-1,-1]
    assert p.contract[1]==2000 and p.work.tolist()==[False,True,False,False,False]


def test_calendar_rolls_december_contracts_and_hours(world):
    f=Families(world,conditions=Conditions(hiringCycle=1))
    w=world.ending_worlds[0]
    p=f.p
    prior=p.employer.copy()
    rate=p.contract.copy()
    primary=world.residents.focal.to_numpy()
    assert np.array_equal(rate[primary],world.base.households.wage.to_numpy()[-f.original:][w.h.worker])
    assert np.array_equal(p.schedule[primary],w.h.hours[w.h.worker])
    f.year(2027,{})
    row=f.history[-1]
    keep=(prior>=0)&(p.employer[:len(prior)]==prior)
    assert 0<keep.sum()<=row["retainedJobs"]
    assert np.array_equal(p.contract[:len(prior)][keep],np.maximum(rate[keep],BASE.wage))
    assert not row["rehired"] and sum(m["paidLeave"] for m in row["months"])>0
    assert int(p.wage.sum())==row["payroll"]


def test_rehire_requires_real_vacancy_and_reset_of_leave():
    p=SimpleNamespace(id=np.array([45]),home=np.array([0]),trade=np.array([0]),work=np.array([False]),
                      employer=np.array([0]),contract=np.array([2650]),schedule=np.array([119]),
                      potential=np.array([45000]),craft=np.array([70]),plan=np.array([0]))
    f=SimpleNamespace(id=np.arange(2),region=np.array([0,0]),sector=np.array([0,0]),staff=np.ones(2,int),
                      max_jobs=np.ones(2,int),base_wage=np.array([2300,3200]),utilization=np.array([10000,0]),
                      closed=np.array([False,False]),equity_in=np.zeros(2,int))
    tracker=Recruitment(SimpleNamespace(f=f,districts=1),p,SimpleNamespace(region=np.array([0])),
                        np.arange(1),Random(44,0,2027),BASE.wage,2)
    for month in range(1,13):
        if month==3:
            f.utilization[1]=10000
        people,firms,rate,hours,pay=tracker.open(Random(44,month,2027),BASE)
        assert firms.tolist()==([0] if month==1 else [] if month==2 else [1])
        if month==1:
            assert rate[0]==2650
            f.closed[0]=True
        closed=dict(closed_now=np.array([month==1,False]),defaulted=np.array([12500,0]))
        stats=tracker.close(month,closed,pay,SimpleNamespace(security=np.array([9100,0])))
        assert stats["rehired"]==int(month==3)
        if month==1:
            assert not tracker.leave[0] and not tracker.used[0]
    row=tracker.report()
    assert row["joblessMonths"]==row["displaced"]==row["peopleBack"]==1
    case=row["closureCase"]
    assert case["months"][1]==dict(firm=0,pay=0)
    assert case["principal"]-case["recovered"]==3400 and p.contract[0]==3200


def test_distribution_and_coupon_rounding():
    claims=np.array([6_000_000_001,6_000_000_001,4_000_000_000],dtype=np.int64)
    shares=apportion(8_000_000_001,claims,np.array([2,0,1]))
    assert shares.tolist()==[3_000_000_000,3_000_000_001,2_000_000_000]
    notes=np.array([6,4,3])
    coupons=[service(-49,31,m,notes) for m in range(1,13)]
    assert sum(a for a,_ in coupons)==31*4+18*8
    assert np.array_equal(sum(b for _,b in coupons),4*notes)


def test_limited_budget_reduces_actual_payments_and_ties_up_liquidity(world,result):
    records=result["paths"]["law"]["rows"]
    assert records[1]["aidDenied"]>0
    assert records[1]["localDebt"]>0 and records[2]["localInterest"]>0
    for before,r in zip(records,records[1:]):
        assert r["publicLimit"]==5000*1300
        assert r["aidRequested"]==r["population"]*2500*12
        assert r["aid"]==r["benefits"]["dividend"]["amount"]
        assert r["benefits"]["dividend"]["requested"]==r["aidRequested"]
        assert r["regularDebt"]<=r["publicLimit"]
        assert sum(b["coupon"] for b in r["lenders"])==before.get("localDebt",0)*4
        assert r["mortgageRetained"]==r["mortgageInterest"]>0
        assert sum(r["sectors"].values())==0
        assert all(m["error"]==0 for m in r["months"])
        assert all(b["cash"]>=0 and b["cash"]+b["notes"]==b["reserves"] for b in r["lenders"])
        assert all(b["advances"]>=0 and b["receipts"]>=0 for b in r["lenders"])
        assert r["peopleBack"]<=r["peopleLost"]
    assert records[-1]["survival"][2]["opened"]==records[1]["newFirms"]>0
    assert any(r["rehired"] for r in records[1:])
    json.dumps(result,allow_nan=False)


def test_no_notes_no_regular_debt(world):
    f=Families(world,conditions=Conditions(hiringCycle=2,funding=1,publicLimit=0,creditSupply=0))
    for year in (2027,2028):
        f.year(year,{"dividend":2500})
        r=f.history[-1]
        assert not r["regularDebt"] and not r["localDebt"] and not r["localInterest"]
        assert r["aidDenied"] and r["publicDebt"]==r["emergencyDebt"]
        assert not r["productionCredit"]


@pytest.mark.parametrize("field",["hours","rehired","vacancies","coupon","cash","advances","mortgageRetained","aidDenied","localDebt","emergencyDebt"])
def test_annual_review_catches_modified_report(world,result,field):
    before,template=result["paths"]["law"]["rows"][1:3]
    row=deepcopy(template)
    if field in ("hours","vacancies","rehired"):
        row["months"][0][field]=-1 if field=="vacancies" else 10**8
    elif field in ("coupon","cash","advances"):
        row["lenders"][0][field]+=1
    else:
        row[field]+=1
    with pytest.raises(ArithmeticError):
        check_year(before,row,world.layout)


def test_published_comparisons():
    data=verify()
    group=data["income"]["common"]
    assert 0<group["reset"]["n"]<=data["income"]["own"]["reset"]["n"]
    assert group["monthly"]["sameFirm"]>group["reset"]["sameFirm"]
    assert data["stress"]["monthly"]["rehired"]>0
    assert data["stress"]["limited"]["aidDenied"]>0

@pytest.mark.parametrize("principal,expected",[(0,12000),(100,0)])
def test_notes_remove_liquid_reserves_until_maturity(principal,expected):
    bank=SecuredFinance.__new__(SecuredFinance)
    bank.notes=np.array([principal,0,0])
    bank.capital=np.array([10000,0,0])
    bank.reserves=bank.capital.copy()
    bank.deposits=np.zeros(3,int)
    bank.credit=bank.deposits.copy()
    bank.limits=bank.liquidity=np.array([15,15,15])
    bank.rates=np.zeros((3,1),int)
    bank.holders=np.array([-1])
    bank.old_rate=np.zeros(1,int)
    lot=np.array([1])
    f=SimpleNamespace(stock=lot*1000,supplies=lot*0,staff=lot,capital=lot*0,loan=lot*0,
                      machines=lot*0,lender=lot*(-1),id=lot*0)
    market=dict(quote=lot*1000,wholesale=lot,interest=lot*0)
    loan=bank.lend(f,market,lot*0,lot*12000,Random(1,1),allocate)
    assert loan[0]==expected and bank.short==12000-expected
    assert np.array_equal(bank.reserves,bank.capital)
