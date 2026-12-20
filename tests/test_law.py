"""One schedule for text, form and imported annual laws."""
import json
from pathlib import Path

import numpy as np
import pytest

from policylab.society.bills import CATALOG, EXAMPLE, analyze
from policylab.society.families import Families
from policylab.society.law import awards, catalog, compile_law, condition_result, from_text
from policylab.society.property import PRIVATE, FREE, SELF
from policylab.society.service import experiment
from policylab.state.engine import simulate, Experiment
from policylab.state.production import MONETARY
from policylab.state.regions import District, Layout


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(600,start=1,**MONETARY),baseline_only=True)


def law(*rows):
    return {"version":1,"clauses":list(rows)}


def test_instruments_and_round_trip(settled):
    menu = catalog(settled.layout)["instruments"]
    assert set(menu)==set(CATALOG)
    for k,item in menu.items():
        value = item["max"] if item["base"]!=item["max"] else item["min"]
        proposal = compile_law(law(dict(key=k,value=value)),settled.layout)
        assert proposal["ready"] and proposal["sources"]
        assert proposal["rules"][k]==CATALOG[k].maximum
    sample = "Пакет: с 2028 по 2031 год платить $200 на ребенка при доходе семьи ниже $4500 в месяц. Установить подоходный налог 6,25%."
    for text in [EXAMPLE,sample]:
        p = analyze(text)
        assert p["ready"]
        exported = json.loads(json.dumps(from_text(p)))
        compiled = compile_law(exported,settled.layout)
        for k in ("ballot","rules","start","end","terms"):
            assert p[k]==compiled[k]
        a = experiment(settled,dict(text=text,years=5))
        b = experiment(settled,dict(law=exported,years=5))
        assert a["paths"]==b["paths"] and b["proposal"]["law"]==exported


@pytest.mark.parametrize("bad",[
    dict(key="child",value=True),dict(key="wage",value=10),
    dict(key="income",value=5.555),dict(key="business",value=float("nan")),
    dict(key="audit",value=10,district="N"),dict(key="child",value=220,district="none"),
    dict(key="child",value=200,below=1500,taper=1500),dict(key="dividend",value=100,taper=300),
    dict(key="child",value=200,tenure="all"),dict(key="sharing",value=5,phase=2),
    dict(key="unknown",value=50),dict(key="cap",value=200,phase=0),
    dict(key="audit",value=12,start=2029,end=2028),dict(key="oversight",value=30,start=True),
    dict(key="income",value=5,when=dict(metric="stress",op="gt",value=101)),
    dict(key="audit",value=5,when=dict(metric="illegalNet",op="gte",value=1000)),
    dict(key="audit",value=4,when=dict(metric="removed",op=">",value=1)),
    dict(key="child",value=20,unexpected=4),dict(key="child",value=20,when={}),
])
def test_one_bad_clause_blocks_entire_package(settled,bad):
    with pytest.raises(ValueError,match="Норма 2"):
        experiment(settled,dict(law=law(dict(key="fine",value=120),bad),preview=True))


def test_conflicting_inputs_and_overlap(settled):
    rows = law(dict(key="audit",value=15,end=2029),dict(key="audit",value=18,start=2029))
    for payload in [dict(law=rows),dict(law=law()),dict(law=None),dict(law=dict(rows,version=True)),
                    dict(law=rows,text=EXAMPLE),dict(law=dict(rows,extra=True))]:
        with pytest.raises(ValueError):
            experiment(settled,dict(payload,preview=True))
    rows["clauses"][1]["start"]=2030
    assert experiment(settled,dict(law=rows,preview=True))["proposal"]["ready"]


def test_taper_housing_and_dynamic_district(settled):
    f = Families(settled)
    f.layout = Layout(tuple(District(f"A{i}",str(i),str(i),0,4,1,1) for i in range(5)),3)
    c = dict(key="child",value=200,below=4000,taper=2000,district="A4",tenure="tenant")
    options = compile_law(law(c),f.layout)
    f.h.region[:7] = [4,4,4,4,4,4,3]
    f.units.owner[:7] = [PRIVATE,PRIVATE,PRIVATE,PRIVATE,FREE,SELF,PRIVATE]
    f.h.gross[:7] = np.array([1000,2000,3000,4000,1000,1000,1000])*12
    assert awards(f,options["rules"],"child")[:7].tolist()==[2400,2400,1200,0,0,0,0]
    assert set(catalog(f.layout)["districts"])=={f"A{i}" for i in range(5)}


def test_exact_lag_and_missing_observations():
    prior = dict(homes=3,owners=1,units=4,stressed=0,budget=-100)
    assert condition_result(dict(metric="owners",op="gt",value=33.33),prior)[1]
    assert condition_result(dict(metric="vacancy",op="lte",value=25),prior)==(25,True)
    assert condition_result(dict(metric="budget",op="lt",value=-100),prior)==(-100,False)
    assert condition_result(dict(metric="removed",op="gte",value=0),prior)==(None,None)


def test_schedule_is_paid_only_when_authorized(settled):
    doc=json.loads((Path(__file__).parents[1]/"bills/society-schedule.json").read_text())
    out=experiment(settled,dict(law=doc,years=10))
    for k,branch in out["paths"].items():
        rows=branch["rows"]
        for before,r in zip(rows,rows[1:]):
            log=r["politics"]["execution"]
            assert r["active"]==any(e["state"]=="active" for e in log)
            assert not r["budgetError"] and not r["sectorError"]
            assert r["aid"]==sum(v["amount"] for v in r["benefits"].values())
            if k=="base":
                assert not r["active"] and not r["aid"]
            if k=="law":
                if r["year"]==2027:
                    assert log[2]["state"]=="unknown"
                else:
                    assert log[2]["observed"]==before["removed"]
                    assert log[3]["observed"]==before["budget"]
                assert r["crosscheck"]==(85 if before.get("removed",0)>=1 else 20)
        if k=="law":
            assert rows[4]["politics"]["execution"][0]["state"]=="active"
            assert rows[5]["politics"]["execution"][1]["state"]=="active"
            assert not rows[10]["aid"] and rows[1]["aid"]>0
    assert "study" not in out
    json.dumps(out,allow_nan=False)


def test_conditional_caps_campaign_and_sunset(settled):
    doc=law(dict(key="cap",value=10,start=2027,end=2028,phase=2),
            dict(key="cap",value=5,start=2029,end=2030,phase=3),
            dict(key="campaign",value=0,start=2030,end=2031),
            dict(key="child",value=110,when=dict(metric="stress",op="gt",value=100)))
    out=experiment(settled,dict(law=doc,years=6,conditions=dict(cooperative=0)))
    rows=out["paths"]["law"]["rows"]
    assert [r["deadline"] for r in rows[1:]]==[2028,2028,2031,2031,None,None]
    assert rows[2]["campaign"]>0==rows[4]["campaign"]<rows[6]["campaign"]
    assert all(not r["aid"] for r in rows[1:])
    assert not rows[-1]["active"] and not rows[-1]["complianceFines"]


def test_rents_are_payments_and_not_vacancy_ratios(settled):
    f = Families(settled)
    f.h.cash[:] = 0
    f.h.fund[:] = 0
    from policylab.state.markets import Random
    assert f.units.settle(f.h,Random(42,0,2027),{})["rents"]==0
    f = Families(settled)
    f.h.cash[:] = 1000000
    title = f.units.title(f.h)
    tenant = f.h.live & (title!=SELF)&(title!=FREE)
    due = int(f.units.rent[f.h.unit[tenant]].sum())*12
    assert f.units.settle(f.h,Random(42,0,2027),{})["rents"]==due>0
