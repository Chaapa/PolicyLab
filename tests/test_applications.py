"""PolicyLab 0.37. Annual applications, current eligibility and actual transfers."""
from copy import deepcopy
from dataclasses import asdict,replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.applications import process
from policylab.society.audit import check_year
from policylab.society.bills import analyze,APPLICATIONS
from policylab.society.law import compile_law,from_text
from policylab.society.rent_aid import Assessment,TOTALS
from policylab.society.series import replicate,validate
from policylab.society.service import experiment
from tools import society_applications as study,society_relief


PUBLISHED = Path(__file__).parents[1]/"docs/review-0.37"
TEXT = "Компенсировать аренду сверх 30% дохода семьи до $300 в месяц по заявлению."
FULL = dict(takeup=100,documents=100,capacity=1000,delay=0)


@pytest.fixture(scope="module")
def world():
    return study.opening(800,42)


@pytest.mark.parametrize("text",[TEXT,"Cover rent above 30% of household income up to $300 per month on application.",
    TEXT[:-1]+" при доходе семьи ниже $4500 в месяц."])
def test_text_and_form(world,text):
    parsed = analyze(text)
    assert parsed["ready"]
    doc = from_text(parsed)
    built = compile_law(doc,world.layout)
    assert doc["clauses"][0]["applications"]==APPLICATIONS
    assert parsed["rules"]==built["rules"]
    assert parsed["rules"].get("rent_aid_below")==doc["clauses"][0].get("below")==(4500 if "4500" in text else None)
    doc["clauses"][0]["applications"]["capacity"] = 20
    assert APPLICATIONS["capacity"]==150


@pytest.mark.parametrize("bad",[None,False,[],{},dict(FULL,extra=5),dict(FULL,takeup=-1),
    dict(FULL,documents=101),dict(FULL,capacity=1001),dict(FULL,capacity=0.25),dict(FULL,delay=True),dict(FULL,delay=11)])
def test_invalid_procedure_rejected(world,bad):
    doc = study.bill("auto")
    doc["clauses"][0]["applications"] = bad
    with pytest.raises(ValueError):
        compile_law(doc,world.layout)
    with pytest.raises(ValueError):
        compile_law(dict(version=1,clauses=[dict(key="child",value=10,applications=FULL)]),world.layout)


def office(n):
    h = SimpleNamespace(live=np.ones(n,dtype=bool),unit=np.arange(n),key=np.arange(n))
    family = SimpleNamespace(h=h,original=n)
    amount = np.full(n,3600)
    a = Assessment(30,3600,h.live.copy(),np.full(n,12000),np.full(n,28000),amount.copy(),amount.copy(),amount.copy())
    # All applicants are tied within a year, so index order is the final tie-break.
    rng = SimpleNamespace(year=2027,get=lambda ids,label,bound:np.zeros_like(ids))
    return family,a,rng


def test_oldest_ready_first_no_duplicate_even_when_renewal_would_rank_first():
    f,a,rng = office(4)
    one = dict(FULL,capacity=250)
    approved,queue,r = process(f,a,one,rng,{})
    assert approved.claim.tolist()==[3600,0,0,0] and list(queue)==[1,2,3]
    assert r["rentApplicants"]==4 and r["rentWaiting"]==3
    assert approved.decisions.record(1)["status"]=="backlog"
    rng.year += 1
    result,remaining,r = process(f,a,one,rng,queue)
    assert r["rentApplicants"]==1 and r["rentReviewed"]==1
    assert list(remaining)==[2,3,0] and list(queue)==[1,2,3]
    assert result.claim.tolist()==[0,3600,0,0]
    assert result.decisions.record(0)["filed"]==2028
    assert result.decisions.record(1)["filed"]==2027


def test_recheck_changed_contract_income_target_and_household_identity():
    f,a,rng = office(6)
    waiting,queue,r = process(f,a,dict(FULL,delay=1),rng,{})
    assert not waiting.claim.any() and r["rentWaiting"]==6
    assert waiting.decisions.record(3)["status"]=="waiting"
    f.h.live[4] = False
    f.h.key[5] += 100
    f.h.unit[3] = 9
    a.tenant[0] = False
    a.gap[1] = 0
    a.ceiling[2] = 0
    a.gross[3] = 35000
    a.claim[:] = [0,0,0,1500,0,3600]
    rng.year += 1
    result,left,r = process(f,a,dict(FULL,takeup=0),rng,queue)
    assert not left and r["rentDeparted"]==2 and r["rentRefused"]==3 and r["rentUnfiled"]==1
    assert r["rentIncomeChanged"]==r["rentUnitChanged"]==r["rentOffice"]["revised"]==1
    assert [result.decisions.record(i)["status"] for i in range(4)]==["contract","burden","target","approved"]
    decision = result.decisions.record(3)
    assert decision["originalUnit"]==4 and decision["unit"]==10
    assert decision["originalGross"]==28000 and decision["originalAmount"]==3600
    assert result.claim.sum()==decision["potential"]==1500


def test_documents_are_frozen_at_filing_and_no_entitlement_accrues():
    f,a,rng = office(3)
    _,queue,r = process(f,a,dict(FULL,documents=0,capacity=333),rng,{})
    assert len(queue)==3 and r["rentOffice"]["capacity"]==0
    rng.year += 1
    result,queue,r = process(f,a,FULL,rng,queue)
    assert r["rentRefused"]==r["rentIncomplete"]==3 and not queue and not result.claim.any()
    assert r["rentOffice"]["incompleteAmount"]==10800
    rng.year += 1
    result,_,r = process(f,a,FULL,rng,queue)
    assert r["rentRefused"]==0 and result.claim.sum()==10800


def test_delay_change_does_not_move_old_deadline_or_block_ready_applicants():
    f,a,rng = office(2)
    a.claim[1] = 0
    _,queue,_ = process(f,a,dict(FULL,delay=2,capacity=0),rng,{})
    a.claim[1] = 3600
    rng.year += 1
    result,queue,r = process(f,a,FULL,rng,queue)
    assert result.claim.tolist()==[0,3600]
    assert r["rentWaiting"]==1 and queue[0].ready==2029
    rng.year += 1
    _,queue,r = process(f,a,dict(FULL,capacity=0),rng,queue)
    assert r["rentApplicants"]==1 and r["rentOffice"]["ready"]==2
    assert r["rentWaiting"]==2 and r["rentOffice"]["oldest"]==2
    automatic,queue,r = process(f,a,None,rng,queue)
    assert not queue and r["rentCancelled"]==2 and automatic is a


def test_shipped_example_matches_the_research_plan():
    path = Path(__file__).parents[1]/"bills/rent-applications.json"
    assert json.loads(path.read_text(encoding="utf-8"))==study.bill("queue")


def test_automatic_and_same_year_full_participation_agree(world):
    def run(policy):
        doc = study.bill("auto")
        if policy:
            doc["clauses"][0]["applications"] = policy
        return experiment(world,dict(law=doc,years=2,inspect=12,conditions=asdict(study.BASE)))["paths"]
    auto,full = run(None),run(FULL)
    for k in auto:
        for a,b in zip(auto[k]["rows"][1:],full[k]["rows"][1:],strict=True):
            for field in (*TOTALS,"budget","stressed","aid","homes","rentQualified","rentPotential"):
                assert a[field]==b[field]
            assert not b["rentWaiting"] and not b["rentRefused"]
            assert "rentOffice" not in a
    assert full["law"]["rows"][1]["inspected"]["rentAid"]["application"]["status"]=="approved"


@pytest.fixture(scope="module")
def scenario(world):
    doc = study.bill("queue")
    doc["clauses"][0]["end"] = 2028
    doc["clauses"].append(dict(study.STANDARD,start=2030))
    return experiment(world,dict(law=doc,years=4,conditions=asdict(study.BASE),inspect=12))


def test_queue_branches_expiry_and_restart(scenario):
    json.dumps(scenario,allow_nan=False)
    for k in ("base","absent"):
        assert not any(r["rentWaiting"] or r["rentAid"] for r in scenario["paths"][k]["rows"][1:])
    a,b,end,restart = scenario["paths"]["law"]["rows"][1:]
    assert a["rentApplicants"]==a["rentWaiting"]>0 and a["rentAid"]==a["rentReviewed"]==0
    assert 0<b["rentWaiting"] and b["rentReviewed"]==b["rentLate"]==64
    assert b["rentOffice"]["ready"]>64 and b["rentRefused"]>0
    assert b["rentOffice"]["opening"]==a["rentWaiting"]
    assert end["rentCancelled"]==b["rentWaiting"] and end["rentWaiting"]==0
    assert "rentOffice" not in restart and restart["rentAid"]>0 and not restart["rentCancelled"]


@pytest.mark.parametrize("key",["rentApplicants","rentRefused","rentReviewed","rentDeparted",
                                "rentWaiting","rentPotential","rentIncomplete","waitingAmount","revised"])
def test_audit_catches_lost_application_or_dollar(world,scenario,key):
    prev,row = scenario["paths"]["law"]["rows"][1:3]
    r = deepcopy(row)
    if key=="revised":
        r["rentOffice"]["revised"] = r["rentReviewed"]+1
    elif key=="waitingAmount":
        r["rentOffice"][key] += 1
    else:
        r[key] += 1
    with pytest.raises(ArithmeticError,match="execution"):
        check_year(prev,r,world.layout)


def test_refusal_and_budget_cut_are_distinct(world):
    doc = study.bill("instant")
    doc["clauses"].append(dict(key="dividend",value=2500))
    out = experiment(world,dict(law=doc,years=1,conditions=asdict(replace(study.BASE,publicLimit=0))))
    r = out["paths"]["law"]["rows"][1]
    assert r["rentIncomplete"]==r["rentRefused"]>0 and r["rentDenied"]>0
    assert r["rentPotential"]==r["rentOffice"]["unfiledAmount"]+r["rentOffice"]["incompleteAmount"]+r["rentDenied"]+r["rentAid"]


def test_published_application_controls_and_replay():
    summary = study.verify(PUBLISHED)
    rows = study.read(PUBLISHED)
    assert len(summary["results"])==8 and len(rows)==40*4*6
    auto = {(r["seed"],r["year"]):r for r in rows if r["case"]=="auto"}
    checked = 0
    for old in society_relief.read(PUBLISHED/"relief"):
        if old["case"]=="standard" and old["seed"] in study.GROUPS["replay"]:
            new = auto[old["seed"],old["year"]]
            assert all(old[k]==new[k] for k in (old.keys() & new.keys())-{"case"})
            checked += 1
    assert checked==120
    bad = deepcopy(rows)
    bad[-1]["rentWaiting"] += 1
    with pytest.raises(ValueError,match="queue"):
        study.aggregate(bad)
    plan = study.plans()["capacity"]
    plan.update(count=1,years=2)
    plan["config"].update(households=800,seed=42)
    row = replicate(validate(plan),42)
    v = row["panels"]["BA.law"]
    assert v[1]["delta"]["rentWaiting"]==0
    assert v[2]["delta"]["rentReviewed"]<0<v[2]["delta"]["rentWaiting"]
