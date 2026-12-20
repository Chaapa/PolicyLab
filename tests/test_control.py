"""Adversarial holdings, insufficient cash and independent cross-checks."""
from copy import deepcopy
from dataclasses import replace
import json

import numpy as np
import pytest

from policylab.society.audit import check_year
from policylab.society.bills import analyze
from policylab.society.families import Families
from policylab.society.law import compile_law, from_text
from policylab.society.ownership import exposure, groups, penalties, reorganize
from policylab.society.property import PRIVATE
from policylab.society.service import experiment, SAVED
from policylab.society.settings import INITIAL, Conditions
from policylab.state.engine import simulate, Experiment
from policylab.state.markets import Random
from policylab.state.production import MONETARY
from tools.society_stress import verify


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(3000,42,start=1,**MONETARY),baseline_only=True)


def test_controlled_limit_in_both_editors(settled):
    text = "Не более 80 квартир на компанию с учётом общего контроля за 3 года"
    p = analyze(text)
    assert p["rules"]==dict(cap=80,consolidated=True,phase=3)
    assert analyze("Companies may not own more than 80 homes under common control")["rules"]==dict(cap=80,consolidated=True)
    assert compile_law(from_text(p),settled.layout)["rules"]==p["rules"]
    assert not analyze("Платить $100 на ребёнка с учётом общего контроля")["ready"]
    assert not analyze(text+" за исключением нескольких компаний")["ready"]
    with pytest.raises(ValueError):
        compile_law(dict(version=1,clauses=[dict(key="cap",basis="other",value=10)]),settled.layout)
    for params in (dict(affiliate=2),dict(filing=-1),dict(affiliate=True)):
        with pytest.raises(ValueError):
            Conditions.parse(params)


def test_reorganisation_requires_assets_and_real_payment(settled):
    f = Families(settled,conditions=replace(INITIAL,affiliate=1))
    b = f.units
    old = deepcopy(b)
    rng = Random(f.seed,0,2027)
    result = reorganize(b,f.h,rng,{"cap":80})
    assert result["newAffiliates"]==b.n-old.n>0
    assert result["reassigned"]==(old.owner!=b.owner).sum()>0
    assert int(old.balance.sum()-b.balance.sum())==result["structureCost"]==(25000+3600)*(b.n-old.n)
    assert np.array_equal(b.controller[b.owner[b.owner>=0]],old.controller[old.owner[old.owner>=0]])
    assert np.array_equal(old.price,b.price) and (b.balance>=0).all()
    assert exposure(b,80,True)==exposure(old,80,False)>exposure(b,80,False)
    for rules in [dict(cap=0),dict(cap=80,consolidated=True),{}]:
        assert not reorganize(deepcopy(old),f.h,rng,rules)["newAffiliates"]
    old.balance[:]=0
    assert not reorganize(old,f.h,rng,dict(cap=80))["newAffiliates"]


def test_unknown_parents_and_joint_fines(settled):
    assert len(set(groups(np.array([-1,-1,50,50,65]))))==4
    f=Families(settled,conditions=replace(INITIAL,companies=2))
    b=f.units
    b.controller[:]=0
    b.balance[:]=[120,350]
    assert b.n==2
    cap=int(b.portfolios().max())
    due,paid=penalties(b,cap,True)
    assert due==1200*exposure(b,cap,True)>470
    assert paid.sum()==470 and (paid<=b.balance).all()
    assert penalties(b,cap,False)[0]==0


def test_related_buyers_share_remaining_capacity(settled):
    f=Families(settled)
    b=f.units
    b.controller[:]=0
    b.balance[:]=1000000000
    b.rent[b.owner==PRIVATE]=10000
    cap=int(b.portfolios().sum())+1
    f.h.investor=np.zeros(len(f.h.live),bool)
    result=b.expand(f.h,Random(f.seed,0,2027),dict(cap=cap,consolidated=True))
    assert result["acquired"]==1 and b.portfolios().sum()==cap
    assert not exposure(b,cap,True)


@pytest.fixture(scope="module")
def switch(settled):
    law=dict(version=1,clauses=[dict(key="cap",value=80,end=2028),dict(key="cap",value=80,basis="controller",start=2029)])
    return experiment(settled,dict(law=law,years=4,conditions=dict(affiliate=1)))


def test_split_then_close_with_funded_sales(switch):
    rows=switch["paths"]["law"]["rows"]
    assert rows[1]["hiddenBySplit"]>0 and rows[1]["biggest"]<=80<rows[1]["groupLargest"]
    assert rows[3]["consolidated"] and not rows[3]["newAffiliates"] and rows[3]["groupLargest"]<=80
    assert rows[3]["forced"]>0 and not rows[3]["hiddenBySplit"]
    assert all(not r["sectorError"] and not r["firmError"] for r in rows[1:])
    assert switch["paths"]["law"]["audit"]["gaps"]==2
    assert not any(r["newAffiliates"] for r in switch["paths"]["base"]["rows"][1:])
    json.dumps(switch,allow_nan=False)


@pytest.mark.parametrize("tamper",["cash","registration","roster","lease","votes","monthly","control","signals"])
def test_audit_rejects_mutated_outcomes(settled,switch,tamper):
    a,b=switch["paths"]["law"]["rows"][:2]
    r=deepcopy(b)
    if tamper=="cash":
        r["sellers"]+=1
    elif tamper=="registration":
        r["structureCost"]+=10
    elif tamper=="roster":
        r["politics"]["roster"][0]["person"]=r["politics"]["roster"][1]["person"]
    elif tamper=="lease":
        r["rents"]=r["paid"]+1
    elif tamper=="votes":
        r["politics"]["lower"]+=1
    elif tamper=="monthly":
        r["months"][0]["error"]=1
    elif tamper=="control":
        r["groupExcess"]=0
    else:
        r["convicted"]=r["investigated"]+1
    with pytest.raises(ArithmeticError):
        check_year(a,r,settled.layout)


def test_published_stress_data():
    verify(SAVED)
    study=json.loads((SAVED/"stress.json").read_text(encoding="utf-8"))
    data={k:v["averages"] for k,v in study["scenarios"].items()}
    assert data["split"]["firstGroup"]>data["split"]["firstDirect"]
    assert data["group"]["firstGroup"]<=80 and not data["group"]["firstHidden"]
    assert data["switch"]["firstHidden"]>0==data["switch"]["gap2029"]
    assert data["illiquid"]["firstUnsold"]>0 and data["deficit"]["debt"]>0
    assert data["unfunded"]["corruption"]>0==data["unfunded"]["investigated"]
