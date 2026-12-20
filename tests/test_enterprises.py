"""Check real monthly counterparts, local information and physical constraints."""
from dataclasses import replace
import json

import numpy as np
import pytest

from policylab.society.bills import EXAMPLE, analyze
from policylab.society.choices import CAREER, CIVIC, PLANS
from policylab.society.families import Families
from policylab.society.politics import Politics
from policylab.society.service import DEFAULTS, SAVED, experiment
from policylab.society.settings import INITIAL
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.markets import Random
from policylab.state.policy import BASE
from policylab.state.production import MONETARY
from tools.society_study import LONG


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(1200,start=1,**MONETARY),baseline_only=True)


def path(run,years,**options):
    f = Families(run,conditions=replace(INITIAL,**options))
    assembly = Politics()
    proposal = analyze(EXAMPLE)
    for year in range(2026,2027+years):
        if year>2026:
            f.year(year,{})
        assembly.session(f,proposal,year,DEFAULTS["channels"],False,False)
    return f


def test_december_rollover_is_independent(settled):
    f = Families(settled)
    w = settled.ending_worlds[0]
    assert f.plants.linked
    for name in ("stock","supplies","loan","capital","machines","founder","lender","sector"):
        original,annual = getattr(w.f,name),getattr(f.plants.f,name)
        assert np.array_equal(annual,original)
        assert not np.shares_memory(annual,original)
    for name in ("capital","deposits","reserves","credit"):
        original = getattr(w.industry.system,name)
        annual = getattr(f.plants.market.system,name)
        assert np.array_equal(original,annual) and not np.shares_memory(annual,original)
    stock = w.f.stock.copy()
    f.year(2027,{})
    assert np.array_equal(w.f.stock,stock)
    assert f.history[1]["months"][0]["loans"]==int(w.f.loan.sum())+sum(
        sign*f.history[1]["months"][0][k] for k,sign in (("lent",1),("repaid",-1),("loss",-1)))


def test_all_yearly_and_monthly_accounts(settled):
    f = path(settled,8)
    original = settled.ending_worlds[0]
    prior = int(original.f.loan.sum())
    opening = int(original.f.capital.sum())
    for r in f.history[1:]:
        assert len(r["months"])==12
        assert sum(r["sectors"].values())==r["sectorError"]==0
        assert r["sectors"]["production"]==sum(m["plants"] for m in r["months"])+round(r["materialPayments"]*100)
        assert r["sectors"]["banks"]==sum(m["banks"] for m in r["months"])
        assert r["sectors"]["fractions"]>=0
        assert r["sectors"]["treasury"]==100*(r["budget"]-f.history[r["year"]-2027]["budget"])
        opening += r["operatingCash"]
        for month,m in enumerate(r["months"],start=1):
            assert m["month"]==month
            assert m["error"]==sum(m[k] for k in ("plants","banks","government","outside","households"))==0
            assert m["loans"]==prior+m["lent"]-m["repaid"]-m["loss"]
            assert 0<=m["recovered"]<=m["loss"]
            prior=m["loans"]
        for bank in r["lenders"]:
            assert bank["loans"]+bank["reserves"]==bank["deposits"]+bank["capital"]
        assert sum(b["loans"] for b in r["lenders"])==prior
        assert r["domesticJobs"]<=r["employees"]
        assert r["deferred"]==sum(r["blocked"].values())
        assert sum(r["strategies"])==r["population"]-r["children"]
        assert len(r["strategies"])==len(PLANS)
        assert r["evasionBack"]<=r["evasionLoss"]<=r["tax"]
        assert r["publicLoss"]==r["embezzlement"]+r["evasionLoss"]
        assert 0<=r["publicDebt"]==max(0,-r["budget"])
    assert int(f.plants.f.capital.sum())==opening
    assert sum(r["evasion"] for r in f.history[1:])>0
    assert sum(r["newFirms"] for r in f.history[1:])>0
    assert sum(r["trainees"] for r in f.history[1:])>0
    assert all(r["tuition"]==1200*r["trainees"] for r in f.history[1:])


def test_no_lookahead_and_matched_learning(settled):
    on = path(settled,4)
    personal = path(settled,4,peers=0)
    off = path(settled,4,learning=0,peers=0)
    assert on.history[1]==off.history[1]==personal.history[1]
    assert not off.decisions.memory.any()
    assert not any(r["learnedChoices"] for r in off.history[1:])
    assert not any(r["peerChoices"] for r in personal.history[1:])
    assert sum(r["learnedChoices"] for r in personal.history[1:])>0
    assert sum(r["peerChoices"] for r in on.history[1:])>0
    assert on.history[2]["strategies"]!=off.history[2]["strategies"]
    for row in on.history[1:]:
        d=row["profile"]["decision"]
        assert d["plan"]==max((j for j,x in enumerate(d["scores"]) if x is not None),key=d["scores"].__getitem__)
        for i,v in enumerate(d["scores"]):
            if v is not None:
                assert v==pytest.approx(d["base"][i]+d["social"][i]+d["memory"][i],abs=.021)
    p,h=on.p,on.h
    idx=on.decisions.idx
    other=on.decisions.contact
    mask=other>=0
    assert (idx[mask]!=other[mask]).all()
    assert (h.region[p.home[idx[mask]]]==h.region[p.home[other[mask]]]).all()


def test_bans_and_disabled_opportunities(settled):
    f=Families(settled)
    p,h=f.p,f.h
    p.barred[:]=2040
    h.cash.fill(0)
    rng=Random(f.seed,0,2027)
    f.decisions.begin(f,rng)
    f.plants.start(f,rng)
    assert not f.plants.invested.any()
    assert not h.investor.any() and not f.decisions.trained.any()
    assert np.isneginf(f.decisions.scores[:,CIVIC]).all()
    assert np.isfinite(f.decisions.scores[:,CAREER]).all()


def test_land_labor_and_stock_each_bind(settled):
    f=Families(settled)
    b,h=f.units,f.h
    rng=Random(f.seed,0,2027)
    b.development=10**11
    vacancies=int((b.zone==0).sum()-(h.region==0).sum())
    ids=np.arange(vacancies+1)
    where=np.zeros(len(ids),int)
    b.needs[:]=10
    for limit in ("land","labour","inputs",None):
        b.land[:]=0 if limit=="land" else 10
        b.crews[:]=0 if limit=="labour" else 10
        b.lots=9 if limit=="inputs" else 10
        accepted=b.departures(h,where,ids,rng,[1200]*3)
        assert accepted.sum()==vacancies+(limit is None)
        if limit:
            assert b.blocked[limit]==1


def test_openings_have_a_paying_founder(settled):
    f=Families(settled)
    before=f.h.cash.copy()
    f.p.plan[f.p.alive & (f.p.age>=18)]=PLANS.index("Своё дело")
    f.plants.start(f,Random(f.seed,0,2027))
    paid=before-f.h.cash
    assert paid.sum()>0 and np.array_equal(paid,f.plants.invested)
    assert f.plants.f.equity_in.sum()==100*paid.sum()
    for home in np.flatnonzero(paid):
        j=f.plants.started[home]-1
        assert f.plants.lead[j]==home and f.plants.f.capital[j]==paid[home]*100


def test_industrial_rules_and_timing(settled):
    text=("Пакет: с 2028 по 2029 год установить налог на прибыль компаний 7%. "
          "Платить работникам 20% чистой прибыли. Установить субсидию малому бизнесу $250 за работника в месяц.")
    result=experiment(settled,dict(text=text,years=4))
    assert result["proposal"]["rules"]==dict(business=700,sharing=2000,hiring=250)
    base,law=(result["paths"][k]["rows"] for k in ("base","law"))
    assert base[1]["months"]==law[1]["months"]
    assert not any(r["profitSharing"] or r["support"] for r in base[1:])
    for r in law[1:]:
        assert (r["profitSharing"]>0)==(r["year"] in (2028,2029))
        assert (r["support"]>0)==r["active"]
        assert round(100*r["profitSharing"])==sum(m["shared"] for m in r["months"])
    assert all(not analyze(text+extra)["ready"] for extra in (" Кроме крупных фирм."," Налог на прибыль 9%."))


@pytest.mark.parametrize("mode",[0,1,2])
def test_supported_opening_models_and_company_schedules(mode):
    run=simulate(Experiment(220,economy_model=mode),BASE.amend(dict(business=700)),
                 program="company = 120 if month == 1 else 0")
    result=experiment(run,dict(text=EXAMPLE,branch=1,years=2))
    assert result["scope"]["schedules"]==["company"]
    assert result["scope"]["carried"]["business"]==700
    assert result["scope"]["continued"]==bool(mode)
    assert result["paths"]["base"]["rows"][1]["support"]>0
    json.dumps(result,allow_nan=False)


def test_follow_is_observation_only(settled):
    first=experiment(settled,dict(text=EXAMPLE,years=3,follow=1))
    other=experiment(settled,dict(text=EXAMPLE,years=3,follow=1200))
    def population(rows,follow):
        # Both selected families keep their original accounts in this example.
        start,end=rows[:2]
        focus=end["incomeBridge"]["focus"]
        assert focus["id"]==start["profile"]["household"]==end["profile"]["household"]==follow
        assert focus["prior"]==start["profile"]["income"]
        assert focus["gross"]==end["profile"]["income"]
        for row in rows:
            values={j:v for j,v in row.items() if j not in ("profile","cases")}
            if "incomeBridge" in values:
                # The selected family's report varies. Every group total must match.
                values["incomeBridge"]={j:v for j,v in values["incomeBridge"].items() if j!="focus"}
            yield values

    for k,path in first["paths"].items():
        assert list(population(path["rows"],1))==list(population(other["paths"][k]["rows"],1200))


def test_debt_service_after_a_deficit_and_loss_of_credit(settled):
    result=experiment(settled,dict(text="Платить $2500 каждому жителю",years=3,
                      conditions=dict(creditSupply=0)))
    rows=result["paths"]["law"]["rows"][1:]
    assert rows[0]["publicDebt"]>0 and rows[1]["governmentInterest"]>0
    assert all(r["productionCredit"]==0 for r in rows)


def test_matched_reference_experiments():
    study=json.loads((SAVED/"comparison.json").read_text(encoding="utf-8"))
    data=study["longRuns"]
    assert set(data)==set(LONG)
    assert not data["noLearning"]["averages"]["learnedChoices"]
    assert not data["noCredit"]["averages"]["productionCredit"]
    assert not data["noLand"]["averages"]["built"]
    assert data["standard"]["averages"]["built"]>0
    assert all(not x["averages"]["error"] for x in data.values())
