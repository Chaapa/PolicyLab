"""Named political actors, policy timing and alternative institutional settings."""
from copy import deepcopy
from dataclasses import replace
import json

import numpy as np
import pytest

from policylab.society.agenda import AMENDMENTS
from policylab.society.bills import EXAMPLE, analyze
from policylab.society.families import Families
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS, SAVED, experiment
from policylab.society.settings import INITIAL, Conditions
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.production import MONETARY

CHANNELS = DEFAULTS["channels"]


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(800,start=1,**MONETARY),baseline_only=True)


def check_roll(v,layout):
    roster = v["roster"]
    assert len({m["person"] for m in roster})==len(roster)==v["officeholders"]
    assert len({m["seat"] for m in roster})==len(roster)
    assert sum(v["supporters"])==v["electorate"]
    assert all(m["seat"]<=layout.house for m in roster if m["committee"])
    assert sum(m["committee"] for m in roster)<=layout.committee
    for bill,column in [(v,"yes"),(v["initiative"],"initiative")]:
        if column=="yes" and v["support"] is None:
            assert not v["formal"] and not v["checks"] and not any("yes" in m for m in roster)
            continue
        if not bill:
            continue
        masks = (lambda m:m["committee"],lambda m:m["seat"]<=layout.house,
                 lambda m:layout.house<m["seat"]<=layout.house+layout.senate)
        for i,k in enumerate(("committee","lower","upper")):
            yes = [m for m in roster if masks[i](m) and m[column]]
            assert len(yes)==bill[k]
            assert [sum(m["party"]==j for m in yes) for j in range(3)]==bill["partyYes"][i]
        assert bill["signed"]==any(m["district"]<0 and m[column] for m in roster)
    a = v["initiative"]
    if a:
        author = next(m for m in roster if m["person"]==a["sponsor"])
        assert author["initiative"] and author["district"]==a["district"]>=0
        assert author["party"]==a["party"] and author["seat"]==a["seat"]
        assert a["nominations"][a["key"]]==max(a["nominations"].values())
        assert sum(a["nominations"].values())<=sum(m["district"]>=0 for m in roster)


def test_districts_terms_and_replacements(settled):
    f = Families(settled)
    parliament = Politics()
    bill = analyze(EXAMPLE)
    layout = f.layout
    half = layout.house+sum(layout.seats("first"))
    for year in range(2026,2033):
        if year!=2026:
            # Advance the actual population, including involuntary removals.
            f.year(year,{})
        before = f.oversight.seats.copy()
        v = parliament.session(f,bill,year,CHANNELS)
        check_roll(v,layout)
        for m in v["roster"]:
            seat = m["seat"]-1
            j = f.oversight.seats[seat]
            assert f.p.id[j]==m["person"] and f.p.tenure[j]==m["tenure"]
            assert f.p.alive[j] and f.p.age[j]>=18 and f.p.barred[j]<=year
            assert f.p.affiliation[j]-1==m["party"]
            if before[seat]!=j and m["district"]>=0:
                assert f.h.region[f.p.home[j]]==m["district"]
        keep = np.arange(len(before))
        if v["election"]:
            keep = keep[half:-1] if v["executive"] else np.r_[keep[layout.house:half],keep[-1:]]
        stay = keep[before[keep]>=0]
        np.testing.assert_array_equal(f.oversight.seats[stay],before[stay])


def test_no_proxy_votes_for_empty_district(settled):
    f = Families(settled)
    f.h.region[:] = 0
    v = Politics().session(f,analyze(EXAMPLE),2026,CHANNELS)
    check_roll(v,f.layout)
    district = f.layout.districts[0]
    assert len(v["roster"])==1+district.house+district.first+district.second
    assert {m["district"] for m in v["roster"]}=={-1,0}
    assert not v["passed"]


def test_individual_bribe_discipline_and_counterfactual_purity(settled):
    f = Families(settled)
    politics = Politics()
    proposal = analyze(EXAMPLE.replace("100","12"))
    v = politics.session(f,proposal,2026,CHANNELS)
    f.year(2027,{})
    f.p.bribed[:] = False
    person = next(j for j in f.oversight.seats if j>=0)
    alt,free = deepcopy(f),deepcopy(f)
    alt.p.bribed[person] = True
    free.conditions = replace(INITIAL,discipline=0)
    normal = deepcopy(politics).session(deepcopy(f),proposal,2027,CHANNELS,details=False)
    exposed = deepcopy(politics).session(alt,proposal,2027,CHANNELS)
    loose = deepcopy(politics).session(free,proposal,2027,CHANNELS)
    assert all(m["line"]==0 for m in loose["roster"])
    assert any(m["line"] for m in normal["roster"])
    shifted = [m for m in exposed["roster"] if m["payment"]]
    assert len(shifted)==1 and shifted[0]["person"]==f.p.id[person] and shifted[0]["payment"]<0
    assert exposed["scandals"]==normal["scandals"]
    detail = politics.session(f,proposal,2027,CHANNELS)
    assert dict(detail,actors=[])==normal
    assert detail["platform"]!=v["platform"]


def test_policy_isolation_and_sunset(settled):
    spec = dict(text=EXAMPLE,years=15,conditions=dict(agenda=1))
    out = experiment(settled,spec)
    json.dumps(out,allow_nan=False)
    enacted = 0
    for path in out["paths"].values():
        measures = []
        for r in path["rows"]:
            v = r["politics"]
            check_roll(v,settled.layout)
            active = [b for b in measures if b["start"]<=r["year"]<=b["end"]]
            assert len(v["current"])==len(active)
            assert v["current"]=={b["key"]:b["value"] for b in active}
            if r["year"]>2026:
                assert not r["budgetError"] and not r["crimeError"] and not r["sectorError"]
                assert r["crosscheck"]==v["current"].get("crosscheck",INITIAL.crosscheck)
                assert r["aid"]==12*(r["children"]*v["current"].get("child",0)+
                                     r["seniors"]*v["current"].get("senior",0))
            b = v["initiative"]
            if b and b["passed"]:
                assert b["start"]==r["year"]+1 and b["end"]==r["year"]+2 and b["enacted"]
                measures.append(b)
        enacted += len(measures)
    assert enacted>0
    reserved = experiment(settled,dict(spec,text="Pay $120 per child",years=3))
    for k,path in reserved["paths"].items():
        for r in path["rows"][1:]:
            a = r["politics"]["initiative"]
            if k=="absent":
                assert not r["active"] and not r["politics"]["execution"]
            else:
                assert not a or "child" not in a["nominations"]
            if k=="law":
                assert r["aid"]==12*(120*r["children"]+r["seniors"]*r["politics"]["current"].get("senior",0))


def test_preview_never_changes_policy_or_separates_paired_paths(settled):
    out = experiment(settled,dict(text=EXAMPLE,years=7))
    for u,v in zip(out["paths"]["base"]["rows"],out["paths"]["voted"]["rows"]):
        assert not u["politics"]["current"]
        assert not u["politics"]["initiative"]["enacted"]
        if not v["active"]:
            assert u["politics"]["roster"]==v["politics"]["roster"]
            assert all(v[k]==value for k,value in u.items() if k!="politics")


def test_debt_amendment_requires_referendum(settled):
    f = Families(settled,conditions=replace(INITIAL,agenda=1))
    f.budget = -int(f.h.gross.sum())
    proposal = dict(rules={k:v for k,v in AMENDMENTS.items() if k!="income"},ballot=False)
    result = Politics().session(f,proposal,2026,CHANNELS)
    bill = result["initiative"]
    assert bill["key"]=="income" and bill["ballot"]
    assert "Подпись губернатора" not in [s["name"] for s in bill["checks"]]
    assert not bill["enacted"] or bill["checks"][-1]["name"]=="Референдум"


@pytest.mark.parametrize("bad",[dict(agenda=True),dict(agenda=2),dict(discipline=101),dict(discipline=-1)])
def test_invalid_political_settings(bad):
    with pytest.raises(ValueError):
        Conditions.parse(bad)


def test_published_initiative_experiments():
    study = json.loads((SAVED/"comparison.json").read_text(encoding="utf-8"))
    data = study["longRuns"]
    assert data["standard"]["averages"]["enacted"]==0
    active = data["legislature"]["averages"]
    assert 0<active["enacted"]<=active["sessionsWithLaw"]<=study["years"]
    assert sum(active["enacted_"+k] for k in AMENDMENTS)==pytest.approx(active["enacted"])
