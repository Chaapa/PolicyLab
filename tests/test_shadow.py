"""Paired shadow transactions, distribution of public orders and clean controls."""
from dataclasses import replace
import json

import numpy as np
import pytest

from policylab.society.bills import EXAMPLE, analyze
from policylab.society.families import Families
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS, SAVED, experiment
from policylab.society.settings import INITIAL, Conditions
from policylab.society.shadow import Procurement
from policylab.state.engine import simulate, Experiment
from policylab.state.industry import allocate
from policylab.state.production import MONETARY


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(2500,start=1,**MONETARY),baseline_only=True)


def test_procurement_requires_office_stock_and_payment():
    stock=np.array([80,80,40])
    sellers=np.arange(3)
    tie=np.array([1,2,3])
    normal=allocate(100,stock,tie)
    for seats,expected in [([17,5,21,6],True),([8,5,21,6],False)]:
        tender=Procurement(3,{0:17},{},2030,seats)
        bought=tender(sellers,100,stock,tie,12000)
        assert bought.sum()==100 and (bought<=stock).all()
        assert bool(bought[0]>normal[0])==expected
        assert tender.extra.sum()==(bought[0]-normal[0])*12000
        assert tender.extra.sum()<=25*12000
        assert not tender(sellers,0,stock,tie,10000).any()
    # A single official can only reserve their own share.
    one=Procurement(3,{0:17},{},2030,np.arange(100))
    assert one(sellers,100,stock,tie,10000)[0]<=normal[0]+1
    with pytest.raises(ArithmeticError):
        Procurement(3,{0:17,1:17},{},2030,np.arange(100))


def test_exclusion_expires_and_does_not_destroy_goods():
    sellers=np.arange(3)
    supply=np.array([35,20,5])
    tender=Procurement(3,{0:9},{0:2030},2030,[9,8])
    order=tender(sellers,45,supply,sellers,3000)
    assert order.tolist()==[0,20,5] and tender.unfilled==20*3000
    assert supply.tolist()==[35,20,5]
    new=Procurement(3,{},{0:2030},2031,[9,8])
    assert new(sellers,45,supply,sellers,3000).sum()==45
    assert not new.excluded.any()


def test_linked_payments_use_actual_accounts_and_replay(settled):
    cfg=replace(INITIAL,citizen=200,official=240,payrollRisk=300,contractRisk=400,
                crosscheck=65,debar=3,audit=45)
    f=Families(settled,conditions=cfg)
    politics=Politics()
    bill=analyze(EXAMPLE)
    politics.session(f,bill,2026,DEFAULTS["channels"])
    excluded={}
    for year in range(2027,2034):
        before=f.p.illegal.sum()
        f.year(year,{})
        r=f.history[-1]
        assert f.p.illegal.sum()-before==r["illegalNet"]
        assert r["illegalNet"]+r["restored"]==r["civilianLoss"]+r["publicLoss"]+r["bribeCash"]+r["kickbackCash"]
        assert 0<=r["payrollBack"]<=r["payrollTax"]<=r["evasionLoss"]<=r["tax"]
        assert r["payrollTax"]<=f.h.income_tax.sum()
        assert r["undeclaredPay"]<=f.plants.local_wages.sum()
        assert r["ownerCut"]<=r["payrollTax"]//3
        assert 0<=r["favoredOrders"]<=r["orders"]
        assert r["linkedProved"]<=r["convicted"]<=r["investigated"]
        assert not r["crimeError"] and not r["sectorError"]
        assert {a["firm"] for a in r["tenderAwards"] if a["barred"]}=={j for j,y in excluded.items() if y>=year}
        assert all(not a["orders"] for a in r["tenderAwards"] if a["barred"])
        kickbacks=[x for x in r["jointCases"] if x["kind"]=="contract"]
        assert len(set(x["office"] for x in kickbacks))==len(kickbacks)==r["kickbacks"]
        assert sum(x["amount"] for x in kickbacks)==r["kickbackCash"]
        assert sum(x["returned"] for x in kickbacks)==r["kickbackBack"]
        for x in r["jointCases"]:
            j=x["business"]-1
            assert x["owner"]==f.plants.lead[j]+1 and x["owner"]!=x["household"]
            assert x["person"]!=x["partner"]
            if x["kind"]=="payroll":
                assert x["wages"]>0 and x["partnerShare"]==x["amount"]//3
                assert not x["office"]
            else:
                assert 0<x["amount"]<=f.plants.tenders[j]//2000
                assert x["amount"]<=f.plants.dividends[j]//4
                if x["status"]=="proved":
                    excluded[j+1]=year+cfg.debar
                    assert x["until"]==excluded[j+1]
        politics.session(f,bill,year,DEFAULTS["channels"])
    for key in ["kickbacks","kickbackBack","favoredOrders","newBans","barredFirms",
                "payrollCases","payrollBack","extraSignals","linkedProved","repeatDeals"]:
        assert sum(r[key] for r in f.history[1:])>0,key


@pytest.mark.parametrize("change,zero",[
    ({"orders":0},["kickbacks","orders","favoredOrders"]),
    ({"official":0},["kickbacks","corruption","newBans"]),
    ({"citizen":0},["kickbacks","payrollCases","civilianCases"]),
    ({"contractRisk":0,"payrollRisk":0},["kickbacks","payrollCases","linkedProved"]),
    ({"audit":0,"crosscheck":100},["linkedProved","newBans","payrollBack","kickbackBack","auditCost"]),
    ({"debar":0},["newBans","barredFirms"]),
])
def test_control_switches_do_not_create_money(settled,change,zero):
    f=Families(settled,conditions=replace(INITIAL,**change))
    politics=Politics()
    proposal=analyze(EXAMPLE)
    for year in range(2026,2030):
        if year>2026:
            f.year(year,{})
            r=f.history[-1]
            assert all(not r[k] for k in zero)
            assert not r["sectorError"]
        politics.session(f,proposal,year,DEFAULTS["channels"])
    assert sum(r["crimes"] for r in f.history[1:])>0


def test_new_rules_and_time_window(settled):
    text=("Пакет: с 2028 по 2029 год установить сверку доходов и закупок 90%. "
          "Отстранить подрядчиков от госзакупок на 5 лет.")
    p=analyze(text)
    assert p["ready"] and p["rules"]==dict(crosscheck=90,debar=5)
    assert analyze("Set cross-check rate to 90%. Exclude contractors from procurement for 5 years.")["rules"]==p["rules"]
    assert not analyze(text+" Только в одном городе.")["ready"]
    assert not analyze(text.replace("90%","105%"))["ready"]
    out=experiment(settled,dict(text=text,years=4))
    json.dumps(out,allow_nan=False)
    assert [r["crosscheck"] for r in out["paths"]["law"]["rows"][1:]]==[20,90,90,20]
    assert [r["debar"] for r in out["paths"]["law"]["rows"][1:]]==[2,5,5,2]
    assert out["paths"]["base"]["rows"][1]["jointCases"]==out["paths"]["law"]["rows"][1]["jointCases"]
    for bad in (dict(debar=-1),dict(crosscheck=True),dict(payrollRisk=501),dict(contractRisk=1.5)):
        with pytest.raises(ValueError):
            Conditions.parse(bad)


def test_published_scenario_switches():
    results=json.loads((SAVED/"comparison.json").read_text(encoding="utf-8"))["longRuns"]
    assert results["records"]["settings"]==dict(crosscheck=90)
    assert results["recordsFunded"]["settings"]==dict(crosscheck=90,audit=30)
    for key in ("favoredOrders","payrollCases","kickbacks"):
        assert results["standard"]["averages"][key]>0==results["noDeals"]["averages"][key]
