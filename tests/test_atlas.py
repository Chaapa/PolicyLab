"""Regression tests for the Colorado atlas, survey separation and fiscal totals."""
import json
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment
from policylab.state.analysis import summarize
from policylab.state.demography import LEVELS
from policylab.state.drafts import parse_bill, local_model
from policylab.state.engine import simulate
from policylab.state.library import digest
from policylab.state.policy import BASE
from policylab.state.regions import ACTIVE, available_models, catalog, law_folders, select
from policylab.state.server import Service, WEB
from policylab.state.surveys import sensitivity
from policylab.state.welfare import gini


def test_geography_and_routing(tmp_path):
    geometry = json.loads((WEB / "map.json").read_text(encoding="utf-8"))
    assert len(geometry["states"]) == 51 and len(geometry["world"]) >= 170
    assert next(r["local"] for r in geometry["states"] if r["code"] == "CO") == "Колорадо"
    assert sum(o["code"]=="CO" for o in geometry["states"]) == 1
    assert law_folders("US-CO") == [ACTIVE.laws]
    assert ACTIVE.people.parent == ACTIVE.laws.parent and ACTIVE.people != ACTIVE.laws
    for code in ["US","WORLD","US-CA","../CO"]:
        with pytest.raises(ValueError):
            select(code)
    for code in ["CO","NY"]:
        item = tmp_path / "US" / code
        item.mkdir(parents=True)
        (item/"region.json").write_text(json.dumps(dict(code="US-"+code, name=code, year=2026,
             laws="laws", population="population", simulation=code=="CO")))
    assert len(catalog(tmp_path)) == 2
    assert available_models(tmp_path) == [{"id": "US-CO", "name": "CO", "year": 2026}]
    # Marking an unimplemented adapter as enabled cannot make it a runnable model.
    manifest = tmp_path / "US" / "NY" / "region.json"
    manifest.write_text(json.dumps({**json.loads(manifest.read_text()), "simulation": True}))
    assert [item["id"] for item in available_models(tmp_path)] == ["US-CO"]
    assert law_folders("US-NY",tmp_path)==[tmp_path/"US"/"NY"/"laws"]
    assert set(law_folders("US",tmp_path))=={tmp_path/"US"/c/"laws" for c in ["NY","CO"]}


@pytest.fixture(scope="module")
def result():
    progress=[]
    cfg = Experiment(1200,seed=82,start=6)
    rule = BASE.amend(dict(senior=250,child=90,dividend=20,sales=400))
    r = simulate(cfg,rule,progress=lambda phase,m,data:progress.append((phase,m,data)))
    return r, summarize(r),progress


def test_population_and_benefits(result):
    r, s, updates = result
    assert len(updates)==25-r.cfg.start and updates[-1][0:2]==("Proposed bill",12)
    assert updates[-1][2]["jobs"]==r.law.ledger.jobs.iloc[-1]
    people = r.residents
    homes = r.people.set_index("id")
    assert people.person.is_unique
    assert (people.groupby("home").size()==homes["size"]).all()
    assert (people.groupby("home").child.sum()==homes.children).all()
    assert people.focal.sum()==s["labor_pool"]
    assert not (people.focal & people.child).any()
    assert not {"SERIALNO","SPORDER","GENDER","tone"} & set(people.columns)
    assert r.base.ledger.benefits.sum()==0
    assert r.law.ledger.loc[r.law.ledger.month<r.cfg.start,"benefits"].sum()==0
    amount=int((people.child.sum()*90+people.senior.sum()*250+len(people)*20)*100*7)
    assert amount==r.law.ledger.benefits.sum()==s["society"]["all"]["benefits"]
    assert (r.law.ledger.treasury==r.law.ledger.income_tax+r.law.ledger.sales_tax+
            r.law.ledger.corporate_tax-r.law.ledger.credits-r.law.ledger.benefits).all()
    assert sum(s["society"]["bill"]["accounts"].values())==0
    for field in LEVELS:
        rows=s["society"]["groups"][field]
        assert sum(x["n"] for x in rows)==len(people)
        assert sum(x["workers"] for x in rows)==s["labor_pool"]
        assert sum(x["benefits"] for x in rows)==amount
        assert np.isclose(sum(x["sum"] for x in rows),s["groups"][0]["margin"]["total"])
        assert all(x["won"]+x["lost"]+x["equal"]==x["n"] for x in rows)


def test_weighted_surveys_and_independence(result):
    run, s, _ = result
    meta=json.loads((ACTIVE.people/"acs.json").read_text())
    assert digest(ACTIVE.people/"person-model.json")==meta["person_model_sha256"]
    assert digest(ACTIVE.people/"evidence.json")==meta["evidence_sha256"]
    facts=json.loads((ACTIVE.people/"evidence.json").read_text(encoding="utf-8"))
    assert facts["replicates"]==80 and facts["records"]==59289
    for rows in facts["groups"].values():
        assert sum(r["population"] for r in rows)==facts["population"]
        assert sum(r["adults"] for r in rows)==facts["adults"]
    one,two=facts["groups"]["sex"]
    assert one["job"]["gap"] == -two["job"]["gap"]
    assert one["job"]["moe90"]==two["job"]["moe90"]>0
    gender=s["society"]["gender"]
    assert gender["adults"]==9053 and sum(x["n"] for x in gender["groups"])==9053
    assert all(np.isclose(sum(x["age_weights"]),1) for x in gender["groups"])
    duplicate=simulate(run.cfg,BASE)
    pd.testing.assert_frame_equal(duplicate.residents,run.residents)
    assert summarize(duplicate)["society"]["all"]["equal"]==len(run.residents)


def test_missing_membership_bounds():
    v=[-500,-90,200,600,0,10]
    for row in sensitivity(v)["values"]:
        cases=list(combinations(v,row["n"]))
        means=[np.mean(c) for c in cases]
        wins=[sum(x>0 for x in c) for c in cases]
        assert abs(min(means)-row["lower"])<.001 and abs(max(means)-row["upper"])<.001
        assert min(wins)==row["fewest"] and max(wins)==row["most"]
    assert not sensitivity([])["values"]
    assert gini([1,1,1])==0 and gini([0,2])==.5


@pytest.mark.parametrize("text,changes",[
    ("Пенсионерам $250, налог на прибыль 5,5%",dict(senior=250,business=550)),
    ("Выплачивать каждому жителю 100 долларов в месяц и установить налог на прибыль 6%",dict(dividend=100,business=600)),
    ("Минимальная зарплата 20 долларов, пособие на ребёнка 200 долларов",dict(wage=2000,child=200)),
    ("Rent growth 2%, deposit 1 month",dict(rent_growth=200,deposit=100)),
    ("Corporate income tax 5.25%, sales tax 3%, minimum wage $18.25",dict(business=525,sales=300,wage=1825)),
    ("Запретить штрафы за просрочку",dict(late=0)),
    ("Child allowance $1,000",dict(child=1000)),
])
def test_local_drafts(text,changes):
    parsed=parse_bill(text)
    assert parsed["changes"]==changes and not parsed["rejected"]


def test_invalid_or_partial_bill(monkeypatch):
    for text in ["minimum wage -8", "minimum wage 200", "повысить налог на прибыль на 2%",
                 "minimum wage by 3", "minimum wage $20 and build a hospital",
                 "child benefit $40 per year","Выплата детям 5%","Income tax 6% except students"]:
        assert parse_bill(text)["rejected"],text
    monkeypatch.setattr("policylab.state.drafts.OLLAMA","")
    with pytest.raises(ValueError):
        local_model("read this")


def test_protected_scope_and_rerun():
    service=Service()
    with pytest.raises(ValueError):
        service.execute(dict(region="US"))
    with pytest.raises(ValueError):
        service.get("/api/search",{"region":["US-CA"]})
    config=dict(households=150,start=12)
    a=service.execute(dict(config=config))
    b=service.execute(dict(config=config))
    assert a["result"]==b["result"] and b["serial"]==a["serial"]+1
    assert b["elapsed"]>0 and b["rate"]>0
    table=service.get("/api/residents",{"run":[str(b["serial"])]})
    assert "dimension" in table and "benefits" in table
