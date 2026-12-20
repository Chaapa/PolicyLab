"""Event replay, funding constraints, control, individual income and the study."""
from copy import deepcopy
import csv
import json

import numpy as np
import pytest

from policylab.society.audit import check_year
from policylab.society.exchange import bid_limits, service
from policylab.society.families import Families
from policylab.society.ownership import reorganize,exposure,control_groups
from policylab.society.property import PRIVATE,COOP
from policylab.society.service import experiment,SAVED
from policylab.society.settings import Conditions
from policylab.society.titles import Titles
from policylab.state.markets import Random
from tools.society_families import opening
from tools.society_property import replay,verify,plan,CASES,scheduled


@pytest.fixture(scope="module")
def world():
    return opening(1000,42)


@pytest.fixture(scope="module")
def path(world):
    return experiment(world,dict(years=10,conditions=dict(auction=1,affiliate=1,filing=500,opaque=100,crosscheck=15),
                       law=dict(version=1,clauses=[dict(key="cap",value=10,end=2029),
                                dict(key="cap",value=10,basis="controller",start=2030)])))


@pytest.mark.parametrize("field,value",[("auction",2),("auction",True),("leverage",81),
                                        ("investorFund",-1),("opaque",101)])
def test_bad_parameters(field,value):
    with pytest.raises(ValueError):
        Conditions.parse({field:value})


def test_rebuild_each_firm_in_all_four_paths(path):
    for p in path["paths"].values():
        counts=replay(p)
        assert len(counts)==11
        for y,r in zip(p["titles"]["years"],p["rows"]):
            assert sum(y["debt"])==r["debt"]+r["investorDebt"]
            assert not r.get("sectorError")
            if r["year"]>2026:
                assert sum(r["sectors"].values())==0
    all_moves=[m for p in path["paths"].values() for y in p["titles"]["years"] for m in y["moves"]]
    assert {"build","tenant","affiliate"}.issubset({m["kind"] for m in all_moves})
    assert all(m["price"]>=m["second"] for m in all_moves if m.get("second") is not None)
    json.dumps(path,allow_nan=False)


@pytest.mark.parametrize("tamper",["cash","buyer","debt","value","truncate"])
def test_replay_detects_damaged_history(path,tamper):
    p=deepcopy(path["paths"]["law"])
    y=p["titles"]["years"][1]
    if tamper=="cash":
        y["moves"][0]["cash"]+=1
    elif tamper=="buyer":
        next(m for m in y["moves"] if m["kind"]=="affiliate")["buyer"]="outside"
    elif tamper=="debt":
        y["debt"][0]+=1
    elif tamper=="value":
        p["rows"][1]["firms"][0]["value"]+=1
    else:
        y["price"].pop()
    with pytest.raises(ValueError):
        replay(p)


def test_an_available_loan_cannot_lower_the_cash_bid():
    cash=np.array([0,85000,900000,50000])
    net=np.array([6000,6200,3650,0])
    cost=np.array([240,260,270,240])
    plain=bid_limits(cash,net,cost,0)
    financed=bid_limits(cash,net,cost,np.full(4,42000))
    assert (financed>=plain).all() and (financed<=cash+42000).all()
    assert financed[1]>plain[1] and financed[2]==plain[2] and not financed[-1]


def listing(world,cash=75000,facility=50000):
    f=Families(world,conditions=Conditions(auction=1,companies=2))
    b,h=f.units,f.h
    b.owner.fill(COOP)
    b.investor.fill(-1)
    rng=Random(42,0,2027)
    j=int(np.flatnonzero(rng.get(b.ids[:f.original],"offer to chains",100)<12)[0])
    b.owner[j]=PRIVATE
    b.balance[:]=[cash,0]
    b.price[j]=100000
    b.rent[j]=1300
    b.facility=facility
    h.loan.fill(0)
    h.term.fill(0)
    h.investor=np.zeros(len(h.live),bool)
    b.journal=Titles(b,h)
    return b,h,rng,j


def test_company_loan_actual_shortfall_and_full_repayment(world):
    b,h,rng,j=listing(world)
    x=b.expand(h,rng,{})
    b.record(h,"market")
    m=b.journal.moves[0]
    assert m["kind"]=="bid" and m["unit"]==j+1 and m["buyer"]=="C1"
    assert 0<m["borrowed"]==b.lien[j]==50000-b.facility==x["investorIssued"]<=50000
    assert m["cash"]==75000 and m["price"]==x["acquisitionCost"]==75000+m["borrowed"]
    assert b.company_values()[0]==m["price"]-m["borrowed"]
    b.balance[0]=1000000
    amounts=[service(b,h) for _ in range(20)]
    assert sum(r["investorPrincipal"] for r in amounts)==m["borrowed"]
    assert not b.lien.any() and b.facility==50000+sum(r["investorInterest"] for r in amounts)


def test_nonpayment_foreclosure_and_no_second_recovery(world):
    b,h,rng,j=listing(world)
    b.expand(h,rng,{})
    b.record(h,"market")
    principal=int(b.lien[j])
    b.price[j]=10000
    assert not service(b,h)["investorSeized"]
    second=service(b,h)
    assert second["investorSeized"]==1 and second["seizedDebt"]==principal
    assert b.owner[j]==PRIVATE and not b.lien.any()
    assert b.journal.moves[-1]["loss"]==principal-8500
    before=b.facility
    assert service(b,h)["seizedRecovery"]==0 and b.facility==before


def test_cash_priority_no_fund_and_no_double_sale(world):
    b,h,rng,j=listing(world,facility=0)
    assert not b.expand(h,rng,{})["acquired"] and b.owner[j]==PRIVATE
    b.balance[:]=[150000,170000]
    x=b.expand(h,rng,{})
    b.record(h,"market")
    m=b.journal.moves[0]
    assert x["acquired"]==1 and m["bids"]==2 and m["price"]>=m["second"]>=100000
    assert not m["borrowed"] and not b.expand(h,rng,{})["acquired"]
    b,h,rng,j=listing(world,cash=400000)
    assert b.expand(h,rng,{})["acquired"] and b.facility==50000


def test_discovery_only_opens_registered_links(world):
    f=Families(world,conditions=Conditions(affiliate=1,filing=500,opaque=100,crosscheck=0))
    b=f.units
    b.balance[:]=100000000
    b.controller[:]=0
    r=reorganize(b,f.h,Random(42,0,2027),dict(cap=10))
    assert r["linksHidden"]==r["newAffiliates"]>0
    assert not np.array_equal(control_groups(b),control_groups(b,True))
    old=exposure(b,10,True)
    assert not reorganize(b,f.h,Random(42,0,2028),dict(cap=10,consolidated=True))["linksFound"]
    assert exposure(b,10,True)==old
    v=reorganize(b,f.h,Random(42,0,2029),dict(cap=10,consolidated=True,crosscheck=100))
    assert v["linksFound"]==r["linksHidden"] and exposure(b,10,True)>old
    assert np.array_equal(control_groups(b),control_groups(b,True))
    b.controller[:]=-1
    assert all(control_groups(b)[j]==control_groups(b)[b.parent[j]] for j in np.flatnonzero(b.parent>=0))


def test_income_rebuild_and_scoreboard(world,path):
    for p in path["paths"].values():
        x=p["rows"][1]["incomeBridge"]
        assert x["accounts"]["n"]>=x["tenants"]["n"]>=x["stable"]["n"]>=x["fixedJobs"]["n"]>0
        assert x["fixedJobs"]["employedBefore"]==x["fixedJobs"]["employedAfter"]
        for key in ["focus","accounts","tenants","stable","fixedJobs"]:
            a=x[key]
            if a is None:
                assert key=="focus"
                continue
            assert a["gross"]==a["prior"]+a["growth"]==a["local"]+a["external"]+a["site"]+a["pension"]
            assert a["prior"]==a["other"]+a["focal"]
        a,b=p["rows"][:2]
        bad=deepcopy(b)
        bad["facility"]+=1
        with pytest.raises(ArithmeticError):
            check_year(a,bad,world.layout)


def test_study_matches_single_experiment(world):
    for case in ("auction","opaque"):
        saved=scheduled(world,case,3)
        p=experiment(world,dict(years=10,conditions=CASES[case],law=plan(case,3)))["paths"]["law"]
        assert saved["firmDebt"]==p["rows"][-1]["investorDebt"]
        assert saved["owners"]==p["rows"][-1]["owners"]
        assert saved["debt"]==p["rows"][-1]["debt"]
        assert saved["company"]==p["rows"][-1]["biggest"]
        assert saved["acquired"]==sum(y["acquired"] for y in p["rows"][1:])


def test_published_property_study():
    verify()
    with (SAVED/"property.csv").open(encoding="utf-8") as file:
        rows=list(csv.DictReader(file))
    assert len(rows)==120 and all(int(v["replayed"])==11 and not int(v["error"]) for v in rows)
    assert any(int(v["investorIssued"])>0 for v in rows)
    assert any(int(v["actual2032"])>int(v["visible2032"]) for v in rows)


def test_income_source_order_and_total_burden():
    from tools.society_income import contributions,verify
    low=np.array([12000,36000])
    high=np.array([60000,80000])
    a=[low,high]
    b=[high,low]
    rents=[np.array([1500,1000]),np.array([2200,1200])]
    first,rest=contributions(rents,a,b)
    rev,other=contributions(rents,b,a)
    assert np.array_equal(first,other) and np.array_equal(rest,rev)
    assert (first+rest==0).all() and (first!=0).any()
    assert len(verify())==60
