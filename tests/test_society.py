"""Cohort, institutional and legislative invariants for the annual simulator."""
from copy import deepcopy
import json
import re

import numpy as np
import pytest

from policylab.society.bills import CATALOG, EXAMPLE, analyze, recognize
from policylab.society.families import Families
from policylab.society.politics import CHANNELS, Politics, passage
from policylab.society.property import SELF
from policylab.society.service import DEFAULTS, experiment, snapshot
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.library import ROOT, read_block
from policylab.state.markets import Random
from policylab.state.policy import BASE
from policylab.state.production import MONETARY
from policylab.state.server import Service


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(800,**MONETARY),baseline_only=True)


@pytest.fixture(scope="module")
def reduced(settled):
    return experiment(settled,dict(text=EXAMPLE.replace("100","12"),years=10))


def test_editor_examples_resolve_and_reach_archived_headings():
    source = (ROOT/"web/society.js").read_text(encoding="utf-8").split("const socChannels")[0]
    texts = re.findall(r"\['[^']+','([^']+)'\]",source)
    keys = set()
    for text in texts:
        p = analyze(text)
        assert p["ready"] and p["groups"] and not p["gaps"]
        assert p["terms"][0]["mechanism"]
        assert all(read_block(item["id"])["citation"]==item["ref"] for item in p["sources"])
        assert set(p["rules"]) == {t["key"] for t in p["terms"]} | set(p["modifiers"])
        keys.update(t["key"] for t in p["terms"])
    assert keys==set(CATALOG)
    p = analyze(EXAMPLE)
    assert p["rules"]==dict(cap=100)
    assert {"38-35-109","7-103-102","Art. II §25"} <= {r["ref"] for r in p["sources"]}


@pytest.mark.parametrize("text,expected",[
    ("Ban companies from owning more than 100 residential properties within the state.",{"cap":100}),
    ("Не более 20 квартир на компанию",{"cap":20}),
    ("Запретить фирмам владеть свыше 0 жилых объектов",{"cap":0}),
    ("Companies may not own more than 8 homes statewide",{"cap":8}),
    ("Установить подоходный налог 6,25%",{"income":625}),
    ("Raise minimum wage to $20 per hour",{"wage":2000}),
    ("Pay $150 per child per month and $80 per senior",{"child":150,"senior":80}),
    (EXAMPLE+" Ограничить рост аренды до 2% в год.",{"cap":100,"rent_growth":200}),
    ("Ограничить расходы на агитацию до $0",{"campaign":0}),
])
def test_bilingual(text,expected):
    assert analyze(text)["rules"]==expected


@pytest.mark.parametrize("text",[
    EXAMPLE+" Исключить фонды муниципалитетов.",
    EXAMPLE+" И запретить иностранные инвестиции.",
    EXAMPLE+" "+EXAMPLE, "Компании могут владеть более 100 жилыми объектами",
    "Запретить компаниям владеть более 100 жилыми объектами в Денвере",
    "Запретить компаниям владеть более 100,000 жилыми объектами",
    "Запретить компаниям владеть более 3.5 квартирами", "Запретить физлицам владеть 10 домами",
    "Не запретить компаниям владеть более 100 квартирами",
    "Pay $300 per child if income < 4500", "Raise income tax by 2%", "pay $1800 per child",
    "Поднять налог на 1%", "Отменить все налоги", "Minimum wage $1 an hour",
    "Снизить подоходный налог до 6%", "Ввести налог на наследство 101%",
    "Pay $10 per child and build roads", "<svg onload='alert(1)'>", EXAMPLE+" НДФЛ 5%",
])
def test_incomplete_bill_never_partly_runs(settled,text):
    output = experiment(settled,dict(text=text))
    p = output["proposal"]
    assert p["gaps"] and not p["ready"] and not p["rules"] and "paths" not in output


def test_relevant_suggestions_and_scope():
    p = analyze("Открыть 10 школ")
    assert "Ученики" in p["groups"]
    assert any("school" in item["reason"] for item in p["sources"])
    assert analyze("Налог на прибыль 7%")["rules"]=={"business":700}
    assert "исключени" in analyze(EXAMPLE+" Кроме фондов.")["gaps"][0]["reason"]
    assert analyze("Налог на наследство 5%")["ballot"]


def test_ballot_committee_and_veto():
    assert not passage(5,65,35,True,False,60,100)[0]
    assert not passage(6,32,35,True,False,60,100)[0]
    assert not passage(6,33,17,True,False,60,100)[0]
    assert passage(6,33,18,True,False,40,100)[0]
    assert passage(6,44,24,False,False,0,100)[0]
    assert not passage(6,43,24,False,False,0,100)[0]
    assert not passage(6,33,18,True,True,50,100)[0]
    assert passage(6,33,18,False,True,51,100)[0]


def test_legislature_and_adoption(reduced):
    base,law,voted=[reduced["paths"][k]["rows"] for k in ("base","law","voted")]
    assert base[0]["population"]==law[0]["population"]==voted[0]["population"]
    assert law[0]["politics"]["house"]==voted[0]["politics"]["house"]
    passed = None
    prior = None
    for before,after in zip(base,voted):
        p = after["politics"]
        assert sum(p["house"])==65 and sum(p["senate"])==35
        assert sum(p["house"][k] for k in p["alliance"])>=33
        assert sum(p["senate"][k] for k in p["alliance"])>=18
        assert p["election"]==((after["year"]-2026)%2==0)
        if prior and not p["election"]:
            assert prior["house"]==p["house"] and prior["senate"]==p["senate"]
        if prior and not p["executive"]:
            assert p["governor"]==prior["governor"]
        if not passed:
            assert all(v==before[k] for k,v in after.items() if k!="politics")
        if p["vote"]:
            assert not passed
            assert len(p["actors"])==6
            assert sum(p["votes"])==p["turnout"]<=p["electorate"]
            assert sum(p["funding"])==sum(a["spending"] for a in p["actors"])
            assert all(a["spending"]+a["lobby"]<=a["budget"] for a in p["actors"])
            if p["passed"]:
                passed=p["year"]+1
        if after["active"]:
            assert passed and passed<=p["year"] and after["biggest"]<=12
        prior=p
    assert passed==reduced["effective"]


def test_property_sales_and_credit(reduced):
    law=reduced["paths"]["law"]["rows"]
    assert reduced["affected"]>0
    assert law[1]["forced"]==reduced["affected"]
    for row,prev in zip(law[1:],law):
        assert row["forced"]==row["buyouts"]+row["coop"]
        assert row["biggest"]<=12
        assert row["sellers"]==row["down"]+row["issued"]+row["cooperativeCost"]
        assert row["debt"]==prev["debt"]+row["issued"]-row["retired"]-row["amortized"]
        assert not row["error"] and not row["mortgageError"]
        assert all(0<=f["units"]<=12 for f in row["firms"])


def test_demography_liquidity_and_inheritance(settled):
    family = Families(settled)
    for year in range(2027,2077):
        family.year(year,{"inherit":1200,"cap":0})
        prev,row = family.history[-2:]
        assert row["population"]==prev["population"]+row["births"]-row["deaths"]+row["arrived"]-row["leftState"]
        assert sum(row["regions"])==sum(row["generations"])==row["population"]
        assert row["homes"]==prev["homes"]+row["departures"]-row["families"]-row["estates"]+row["enterHomes"]-row["exitHomes"]
        assert row["budget"]==(prev["budget"]-row["careCost"]+row["unclaimed"]+row["inheritTax"]+row["tax"]-row["aid"]
                                +row["justiceNet"]+row["complianceFines"]+row["industrialNet"])
        assert not any(row[k] for k in ("firmError","lenderError","budgetError","crimeError"))
        assert row["owners"]>=row["mortgages"] and row["corporate"]==0
        assert 0<=row["gini"]<=1 and not row["error"]
    events=family.history[1:]
    for key in ["births","deaths","moved","departures","families","invested","returns","inherited","inheritTax","heirs","inheritedUnits"]:
        assert any(r[key]>0 for r in events),key
    assert family.receipts and sum(map(sum,row["mobility"]))>0
    assert len(np.unique(family.p.id))==len(family.p.id)
    assert not (family.p.union & ~family.p.work).any()


def test_channels_control_and_money(settled):
    bill=analyze(EXAMPLE.replace("100","5"))
    family=Families(settled)
    channels=dict.fromkeys(CHANNELS,True)
    on=Politics().session(deepcopy(family),bill,2026,channels)
    off=Politics().session(deepcopy(family),bill,2026,dict.fromkeys(CHANNELS,False))
    assert sum(on["funding"])>0 and any(x["lobby"]>0 for x in on["actors"])
    assert not sum(off["funding"]) and not off["pressure"] and not off["audience"]
    assert all(not a["flip"] and a["change"]==a["seats"]==0 for a in off["actors"])
    assert on["support"]!=off["support"]
    for key,actor in (("media",5),("union",1)):
        without=Politics().session(deepcopy(family),bill,2026,dict(channels,**{key:False}))
        assert on["actors"][actor]["change"]==round(on["support"]-without["support"],3)
        assert on["actors"][actor]["without"]==without["passed"]


def test_benefits_and_campaign_limits(settled):
    benefit=experiment(settled,{"text":"Pay $120 per child","years":1})
    row=benefit["paths"]["law"]["rows"][1]
    assert row["aid"]==row["children"]*120*12
    data=experiment(settled,{"text":"Limit campaign spending to $1000 per group","years":2})
    assert data["paths"]["law"]["rows"][2]["campaign"]<=5000
    assert data["paths"]["base"]["rows"][2]["campaign"]>5000


def test_no_mutations_replay_and_preview(settled,reduced):
    before=settled.ending_worlds[0].h.cash.copy()
    run=experiment(settled,dict(text=EXAMPLE.replace("100","12"),years=10))
    assert run==reduced
    assert np.array_equal(before,settled.ending_worlds[0].h.cash)
    assert not run.get("study")
    assert "paths" not in experiment(settled,dict(text=EXAMPLE,preview=True))
    json.dumps(run,allow_nan=False)
    assert snapshot(settled)["proposal"]["sources"][0]["excerpt"]


def test_live_validation_and_bill_branch():
    app=Service()
    app.current=simulate(Experiment(120),BASE.amend(dict(child=300)))
    app.serial=2
    params=dict(run=2,text=EXAMPLE,years=1,branch=1)
    assert app.society(params)["scope"]["branch"]==1
    for bad in [dict(run=1),dict(run=True),dict(years=51),dict(years=True),dict(follow=121),
                dict(channels={}),dict(override=True),dict(text=""),dict(text="x"*2001)]:
        with pytest.raises(ValueError):
            app.society(dict(params,**bad))
