"""PolicyLab 0.36. Rent contracts, the annual ledger and the publication agree."""
from copy import deepcopy
from dataclasses import asdict,replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.audit import check_year
from policylab.society.bills import analyze
from policylab.society.families import Families
from policylab.society.law import compile_law,from_text
from policylab.society.politics import stakes
from policylab.society.property import PRIVATE,SELF,COOP,FREE
from policylab.society.rent_aid import assess,TOTALS
from policylab.society.series import replicate,validate
from policylab.society.service import experiment
from tools import society_relief as study

PUBLISHED = Path(__file__).parents[1]/"docs/review-0.37/relief"
TEXT = "Компенсировать аренду сверх 30% дохода семьи до $300 в месяц."


@pytest.fixture(scope="module")
def world():
    return study.opening(800,42)


def test_contracts_and_rounding_ignore_household_size_and_self_dealing():
    # Identical $1,000 contracts. H9 holds the title to its own unit.
    h = SimpleNamespace(live=np.array([True]*9+[False]),unit=np.arange(10),
                        gross=np.array([0,40000,39999,39996,28000,100,100,31001,0,0]))
    b = SimpleNamespace(rent=np.full(10,1000),investor=np.array([-1]*8+[8,-1]),
                        title=lambda h:np.array([PRIVATE,PRIVATE,0,COOP,1,SELF,FREE,0,PRIVATE,0]))
    f = SimpleNamespace(h=h,units=b)
    a = assess(f,{"rent_aid":300})
    assert a.tenant.tolist()==[True]*5+[False,False,True,False,False]
    assert a.claim.tolist()==[3600,0,0,1,3600,0,0,2699,0,0]
    assert a.gap[0]==12000 and a.annual[8]==0
    assert assess(f,{"rent_aid":3000,"rent_aid_target":{"burden":0}}).claim[0]==12000
    with pytest.raises(ArithmeticError):
        a.settle(a.claim+1)


def test_targets_reduce_the_ceiling_before_intersecting_it_with_the_gap(world):
    f = Families(world)
    f.h.region[:5] = [0,0,0,0,1]
    units = f.h.unit[:5]
    f.units.owner[units] = PRIVATE
    f.units.investor[units] = -1
    f.units.rent[units] = [2000,2000,1060,2000,2000]
    f.h.gross[:5] = np.array([2500,3500,3500,4500,2500])*12
    law = study.bill("targeted")
    law["clauses"][0]["district"] = f.layout.districts[0].code
    rules = compile_law(law,f.layout)["rules"]
    a = assess(f,rules)
    assert a.ceiling[:5].tolist()==[3600,1800,1800,0,0]
    assert a.claim[:5].tolist()==[3600,1800,120,0,0]
    people = np.flatnonzero(f.p.alive & (f.p.age>=18))
    effects = stakes(f,rules,people)[0]
    assert np.all(effects[f.p.home[people]==1]>0)
    assert np.all(effects[f.p.home[people]==4]<0)


@pytest.mark.parametrize("text",[
    TEXT,"Cover rent above 30% of household income up to $300 per month.",
    "С 2028 по 2030 год компенсировать аренду сверх 35% дохода семьи до $500 в месяц при доходе семьи ниже $4500 в месяц.",
])
def test_text_and_editor_keep_the_same_schedule(world,text):
    parsed = analyze(text)
    assert parsed["ready"]
    doc = from_text(parsed)
    built = compile_law(doc,world.layout)
    for k in ("terms","rules","start","end","ballot"):
        assert parsed[k]==built[k]
    assert doc["clauses"][0]["burden"]==(35 if "35%" in text else 30)
    assert not parsed["ballot"]


@pytest.mark.parametrize("patch",[
    {"value":0},{"value":3001},{"value":123.5},{"burden":-1},{"burden":101},{"burden":True},
    {"burden":30.5},{"tenure":"owner"},{"tenure":"tenant"},{"taper":1800},{"below":1800,"taper":1800},
])
def test_malformed_rule_fails_closed(world,patch):
    doc = study.bill("standard")
    doc["clauses"].insert(0,dict(key="child",value=10))
    doc["clauses"][1].update(patch)
    with pytest.raises(ValueError,match="Норма 2"):
        compile_law(doc,world.layout)


@pytest.mark.parametrize("text",[TEXT.replace("30%","120%"),TEXT.replace("300","3001"),
                                 TEXT.replace("30%","30"),TEXT.replace("месяц","год"),TEXT+" Только студентам."])
def test_partial_or_ambiguous_request_is_not_executed(text):
    p = analyze(text)
    assert p["gaps"] and not p["ready"] and p["rules"]=={}


def test_only_active_years_have_grants_and_no_carry_over(world):
    rows = [dict(study.STANDARD,end=2027),
            dict(study.STANDARD,start=2028,end=2028,when=dict(metric="stress",op="gt",value=100)),
            dict(study.STANDARD,start=2029,end=2029,burden=0)]
    result = experiment(world,dict(law=dict(version=1,clauses=rows),years=4))
    law = result["paths"]["law"]["rows"][1:]
    assert [r["rentAid"]>0 for r in law]==[True,False,True,False]
    assert [r["profile"]["rentAid"]["share"] for r in law if r.get("rentAssessment")]==[30,0]
    for r in law[1::2]:
        assert "rentAid" not in r["profile"] and "rentAssessment" not in r
    for key in ("base","absent"):
        assert not any(r["rentAid"] for r in result["paths"][key]["rows"][1:])
    for r in result["paths"]["voted"]["rows"][1:]:
        assert bool(r["rentAid"])==r["active"]
    json.dumps(result,allow_nan=False)


@pytest.fixture(scope="module")
def rationed(world):
    doc = study.bill("standard")
    doc["clauses"].append(dict(key="dividend",value=2500))
    cfg = replace(study.BASE,publicLimit=0)
    return experiment(world,dict(law=doc,years=1,conditions=asdict(cfg),inspect=12))


def test_funded_amount_is_the_actual_transfer(world,rationed):
    r = rationed["paths"]["law"]["rows"][1]
    assert 0<r["rentAid"]<r["rentClaim"] and r["rentDenied"]==r["rentClaim"]-r["rentAid"]
    assert 0<r["rentDenied"]<=r["aidDenied"]
    assert r["aid"]==r["rentAid"]+r["benefits"]["dividend"]["amount"]
    assert r["rentAssessment"]["example"]["claim"]>0
    assert r["rentFunded"]==r["benefits"]["rent_aid"]["fundedHomes"]
    assert r["inspected"]["rentAid"]["home"]==12
    assert r["inspected"]["rentAid"]["paid"]<=r["inspected"]["flows"]["grants"]
    assert r["budgetError"]==r["sectorError"]==0
    solo = experiment(world,dict(text=TEXT,years=1,conditions=asdict(study.BASE),inspect=12))
    t = solo["paths"]["law"]["rows"][1]
    assert t["inspected"]["flows"]["grants"]==t["inspected"]["rentAid"]["paid"]>0
    assert t["rentAid"]==t["aid"]==t["rentClaim"]
    assert solo["comparisons"]["implementation"]["rows"][1]["delta"]["rentAid"]==t["rentAid"]
    assert solo["paths"]==experiment(world,dict(law=study.bill("standard"),years=1,
                                             conditions=asdict(study.BASE),inspect=12))["paths"]


@pytest.mark.parametrize("item",[*TOTALS,"example"])
def test_annual_checks_reject_broken_grant_balances(world,rationed,item):
    prev,row = rationed["paths"]["law"]["rows"]
    r = deepcopy(row)
    if item=="example":
        r["rentAssessment"]["example"]["gap"] += 1
    else:
        r[item] = -1
    with pytest.raises(ArithmeticError,match="execution"):
        check_year(prev,r,world.layout)

def test_published_relief_comparisons_and_plans():
    data = study.verify(PUBLISHED)
    assert len(data["results"])==6 and data["size"]==10000
    rows = study.read(PUBLISHED)
    assert len(rows)==40*3*6
    controls = json.loads((PUBLISHED/"controls.json").read_text(encoding="utf-8"))
    study.check_controls(rows,controls)
    case = next(v for v in controls if v["seed"]==659)
    old,new = [case["paths"][k]["base"] for k in ("standard","targeted")]
    assert new["budget"]-old["budget"]==old["embezzlement"]-new["embezzlement"]==7937
    case["paths"]["targeted"]["absent"]["budget"] += 1
    with pytest.raises(ValueError,match="no-proposal"):
        study.check_controls(rows,controls)
    wrong = [dict(rows[0],rentClaim=rows[0]["rentClaim"]+1),*rows[1:]]
    with pytest.raises(ValueError,match="Unbalanced"):
        study.aggregate(wrong)
    for name,pair in study.PAIRS.items():
        spec = validate(json.loads((PUBLISHED/f"{name}.json").read_text(encoding="utf-8")))
        assert [p["draft"]["law"] for p in spec["plans"]]==[study.bill(c) for c in pair]
        assert spec["count"]==20 and spec["config"]["seed"]==742 and spec["years"]==6
    spec.update(count=1,years=1)
    spec["config"].update(households=800,seed=42)
    row = replicate(validate(spec),42)
    a = row["panels"]["A.implementation"][1]["delta"]
    b = row["panels"]["B.implementation"][1]["delta"]
    assert a["rentAid"]>b["rentAid"]>0
    assert row["panels"]["BA.law"][1]["delta"]["rentAid"]==b["rentAid"]-a["rentAid"]
