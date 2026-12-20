"""Check annual incentives, bounded resources, elections and language on paired populations."""
from dataclasses import asdict, replace
import json

import numpy as np
import pytest

from policylab.society.bills import EXAMPLE, analyze
from policylab.society.families import Families
from policylab.society.politics import Politics
from policylab.society.settings import INITIAL, Conditions, model_id
from policylab.society.service import DEFAULTS, experiment, SAVED
from policylab.society.property import PRIVATE, SELF, count
from policylab.state.desk import prepare
from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.markets import Random
from policylab.state.policy import BASE
from policylab.state.production import MONETARY


@pytest.fixture(scope="module")
def settled():
    return simulate(Experiment(1500,start=1,**MONETARY),baseline_only=True)


@pytest.mark.parametrize("text",[
    "Не платить $200 на ребёнка","Не повышать подоходный налог до 6%",
    "Ввести подоходный налог 6% для богатых","Платить $200 на ребёнка в Денвере",
    "Pay $200 per child in Denver","Do not pay $200 per child",
    "Платить $200 на ребёнка в штате Техас",
])
def test_unhandled_scope_blocks_both_readers(text):
    assert not analyze(text)["ready"]
    assert not prepare(dict(text=text,interpret=True))["ready"]


def test_program_dates_scope_and_policy_carry(settled):
    text="С 2028 по 2029 год платить $200 на ребенка при доходе семьи ниже $4500 в месяц"
    p=analyze(text)
    assert p["rules"]==dict(child=200,child_below=4500)
    assert analyze("Pay $200 per child if household income is below $4500 per month")["rules"]==p["rules"]
    assert analyze("Платить $200 на ребенка кроме семей с доходом от $4500 в месяц")["rules"]==p["rules"]
    assert not analyze(text+" за пределами штата")["ready"]
    assert not analyze(text.replace("2029","2027"))["ready"]
    out=experiment(settled,dict(text=text,years=4))
    law=out["paths"]["law"]["rows"]
    assert [r["active"] for r in law]==[False,False,True,True,False]
    assert law[1]["aid"]==law[4]["aid"]==0 and 0<law[2]["aid"]<law[2]["children"]*2400
    assert all(not r["politics"]["vote"] for r in law[1:])
    for d in out["paths"].values():
        assert not any(r["politics"]["vote"] for r in d["rows"] if r["year"]>=2029)


def test_branch_rollover():
    r=simulate(Experiment(300,start=5),BASE.amend({"child":50,"income":600,"business":700}),
               program="resident = 10 if month == 1 else 0")
    result=experiment(r,dict(branch=1,text=EXAMPLE,years=2))
    assert not result["scope"]["skipped"]
    assert result["scope"]["carried"]["business"]==700
    assert result["scope"]["schedules"]==["resident"]
    for row in result["paths"]["base"]["rows"][1:]:
        assert row["aid"]==row["children"]*600+row["population"]*10


def test_handoff_has_units_rates_and_matching_baseline(settled):
    f=Families(settled)
    w=settled.ending_worlds[0]
    leased=w.h.landlord[w.h.landlord>=0]
    empty=w.l.units-np.bincount(leased,minlength=len(w.l.id))
    assert empty.sum()>0
    expected=np.repeat(w.l.ask//100,empty)
    assert np.array_equal(f.units.rent[len(f.h.live):], expected)
    opening=f.history[0]
    assert opening["budget"]==settled.base.ledger.treasury.sum()//100
    assert 0<opening["primaryJobs"]<opening["employees"]
    assert opening["stressed"]==int(f.h.stress.sum())
    f.year(2027,{})
    assert abs(f.history[1]["employees"]/opening["employees"]-1)<.1


def test_freeze_is_lease_specific(settled):
    f=Families(settled)
    b,h=f.units,f.h
    tenants=np.flatnonzero(b.title(h)>=0)
    assert len(tenants)
    target=tenants[0]
    idx=h.unit[target]
    b.ask[idx]=2500
    b.rent[idx]=900
    b.settle(h,Random(12,0,2027),dict(rent_growth=0))
    assert b.ask[idx]>2500 and b.rent[idx]==900
    h.live[target]=False
    free=np.setdiff1d(b.ids,h.unit[h.live])
    vacant=free[b.zone[free]==h.region[target]][0]
    b.ask[vacant]=2670
    b.rent[vacant]=900
    b.place(h,np.array([target]),[1300]*3)
    assert h.unit[target]==vacant and b.rent[vacant]==2670


def test_unfunded_transfers_cannot_clear(settled):
    o=experiment(settled,dict(text=EXAMPLE.replace("100","0"),
        years=5,conditions=dict(cooperative=0,takeup=0,mortgages=0)))
    row=o["paths"]["law"]["rows"][1]
    assert row["unsold"]==row["forced"]==o["affected"]>0
    assert row["coop"]==row["cooperativeCost"]==row["buyouts"]==0
    assert row["excess"]==row["corporate"] and row["complianceFines"]>0
    assert all(r["pool"]==0 and r["acquired"]==0 for r in o["paths"]["law"]["rows"][1:])


def test_terms_and_balance_under_partial_execution(settled):
    text="Пакет: запретить компаниям владеть более 10 квартирами за 3 года. Установить выявление нарушений 90%."
    out=experiment(settled,dict(text=text,years=7,conditions=dict(cooperative=1200)))
    assert not analyze(text+" Открыть класс.")["ready"]
    assert out["proposal"]["rules"]==dict(phase=3,cap=10,oversight=90)
    data=out["paths"]["law"]["rows"]
    assert 0<data[1]["forced"]<out["affected"]
    assert data[1]["deadline"]==2029 and not data[1]["complianceFines"]
    assert data[3]["complianceFines"]>0
    for pre,row in zip(data,data[1:]):
        assert row["forced"]==row["buyouts"]+row["unsold"]+row["coop"]
        assert row["pool"]==pre["pool"]-row["cooperativeCost"]>=0
        assert row["debt"]+row["credit"]+row["bankLoss"]==pre["debt"]+pre["credit"]
        assert row["credit"]>=0
        assert row["excess"]==sum(max(0,x["units"]-10) for x in row["firms"])


def test_market_limits_by_capital_supply_and_cost_not_magic_count(settled):
    f=Families(settled)
    h,b=f.h,f.units
    # More money than needed to buy 10,000 homes still cannot create a title,
    # force a seller to list, or make a loss-making purchase attractive.
    rng=Random(42,0,2027)
    b.balance[:]=10_000*1_000_000
    listings=(b.owner==PRIVATE)&(rng.get(b.ids,"offer to chains",100)<12)
    assert listings.any()
    before=b.owner.copy()
    b.rent[listings]=1
    assert not b.expand(h,rng,{})["acquired"]
    b.rent[listings]=5000
    h.cash[:]=0
    old=b.balance.sum()
    cost=b.price[listings].sum()
    changes=b.expand(h,rng,{})
    assert changes["acquired"]==listings.sum()<10000
    assert b.balance.sum()==old-cost
    assert np.array_equal(b.owner[~listings],before[~listings])
    assert changes["acquisitionCost"]==cost
    assert not b.expand(h,rng,{})["acquired"]


def test_wealthy_household_still_needs_yield_listings_and_cash(settled):
    # Hold the supply and bid order fixed. A law limiting companies to zero
    # units does not apply to a private investor buying from outside sellers.
    def buy(rent, affordable):
        f=Families(settled)
        b,h=f.units,f.h
        rng=Random(42,0,2027)
        buyer=np.flatnonzero(h.adults>0)[0]
        b.balance.fill(0)
        b.owner.fill(PRIVATE)
        b.investor.fill(-1)
        b.price.fill(100000)
        b.rent.fill(rent)
        h.investor=np.zeros(len(h.live),dtype=bool)
        h.investor[buyer]=True
        reserve=h.adults[buyer]*13200+h.kids[buyer]*6900+h.arrears[buyer]
        start=h.cash[buyer]=reserve+affordable*100000
        listed=rng.get(b.ids,"offer to chains",100)<12
        listed[h.unit[buyer]]=False
        trade=b.expand(h,rng,{"cap":0})
        wins=b.investor==buyer
        assert not wins[~listed].any() and not trade["acquired"]
        assert wins.sum()==trade["investorPurchases"]
        assert start-h.cash[buyer]==trade["privateCost"]==wins.sum()*100000
        assert h.cash[buyer]>=reserve
        return wins.sum(),listed.sum()

    none,_=buy(100,10000)
    low,_=buy(500,10000)
    high,supply=buy(1000,10000)
    tight,_=buy(1000,2)
    assert none==0 and tight==2 and tight<low<high<supply


def test_two_missed_principal_payments_transfer_title(settled):
    f=Families(settled)
    b,h=f.units,f.h
    home=np.flatnonzero(h.loan>0)[0]
    unit=h.unit[home]
    for year in (2027,2028):
        h.cash[home]=h.fund[home]=0
        result=b.settle(h,Random(42,0,year),{})
        assert (b.title(h)[home]==SELF)==(year==2027)
    assert result["defaults"]>0 and result["written"]>0
    assert h.unit[home]==unit and h.loan[home]==h.term[home]==0


def test_balances_investigations_and_real_officeholders(settled):
    cfg=replace(INITIAL,official=500,oversight=100,audit=100,ban=6)
    f=Families(settled,conditions=cfg)
    p=Politics()
    bill=analyze(EXAMPLE)
    investigation=f.oversight
    p.session(f,bill,2026,DEFAULTS["channels"])
    assert len(set(investigation.seats))==101
    for year in range(2027,2036):
        prior=investigation.seats.copy()
        f.year(year,{})
        row=f.history[-1]
        assert row["crimes"]==row["civilianCases"]+row["corruption"]
        assert row["convicted"]<=row["investigated"]<=row["casesReported"]<=row["crimes"]
        assert row["illegalNet"]+row["restored"]==row["civilianLoss"]+row["publicLoss"]+row["bribeCash"]+row["kickbackCash"]
        assert row["auditCost"]==1500*row["investigated"]<=row["auditAvailable"]
        assert row["justiceNet"]==row["fines"]+row["publicRestored"]-row["auditCost"]-row["publicLoss"]
        assert row["crimeCash"]+row["justiceNet"]+row["auditCost"]==row["bribeCash"]
        assert row["removed"]==np.count_nonzero(f.p.barred==year+cfg.ban)
        assert not row["crimeError"] and (f.h.cash>=0).all()
        assert set(np.flatnonzero(f.p.barred==year+cfg.ban))<=set(prior)
        output=p.session(f,bill,year,DEFAULTS["channels"])
        assert (f.p.barred[investigation.seats]<=year).all()
        assert all(f.p.alive[investigation.seats])
        assert output["officeholders"]==101
    for key in ("publicLoss","civilianLoss","bribeCash","restored","removed","fines","confiscated"):
        assert sum(r[key] for r in f.history[1:])>0


def test_no_funded_audits_and_no_crime_are_distinct(settled):
    results=[]
    for settings in (dict(audit=0,oversight=100),dict(citizen=0,official=0)):
        rows=experiment(settled,dict(text=EXAMPLE,years=3,conditions=settings))["paths"]["base"]["rows"][1:]
        assert all(not r["investigated"] and not r["removed"] and not r["auditCost"] for r in rows)
        results.append(sum(r["illegalNet"] for r in rows))
    assert results[0]>0==results[1]


def test_no_effect_and_replay(settled):
    spec=dict(text=EXAMPLE.replace("100","1000000"),years=10)
    r=experiment(settled,spec)
    assert r==experiment(settled,spec)
    # A nonbinding cap changes the reported rule but leaves every outcome unchanged.
    rule_fields = {"active", "politics", "deadline", "capValue"}
    for year,(a,b) in enumerate(zip(r["paths"]["base"]["rows"],r["paths"]["law"]["rows"],strict=True)):
        if year:
            assert a["capValue"] is None
            assert b["capValue"] == 1_000_000
        assert {k:v for k,v in a.items() if k not in rule_fields}=={
            k:v for k,v in b.items() if k not in rule_fields}
    json.dumps(r,allow_nan=False)


@pytest.mark.parametrize("bad",[dict(fine=True),dict(oversight=101),dict(fund=-5),dict(phase=0),dict(citizen=1.5),None])
def test_parameters_are_typed_and_bounded(bad):
    with pytest.raises(ValueError):
        Conditions.parse(bad)


def test_build_only_with_retained_rent(settled):
    f=Families(settled)
    b,h=f.units,f.h
    vacancies=count(b.zone,3)-count(h.region[h.live],3)
    zone=int(vacancies.argmin())
    n=int(vacancies[zone])+2
    rent=[1200]*3
    ids,areas=np.arange(1,n+1),np.full(n,zone)
    rng=Random(42,0,2027)
    cost=174*rent[zone]
    b.pool=10**12
    b.development=cost-1
    assert b.departures(h,areas,ids,rng,rent).sum()==n-2
    b.development=cost
    assert b.departures(h,areas,ids,rng,rent).sum()==n-1
    assert b.development==cost
    b.development=0
    for year in range(2027,2050):
        before=b.development
        f.year(year,{})
        row=f.history[-1]
        assert row["constructionCost"]<=before
        assert row["development"]==before+row["retainedRent"]-row["coopVacancy"]-row["constructionCost"]
        assert row["development"]>=0 and not row["buildingError"]
        assert row["units"]-f.history[-2]["units"]==row["built"]
    assert sum(r["retainedRent"] for r in f.history[1:])>0
    assert sum(r["firmVacancy"]+r["privateVacancy"] for r in f.history[1:])>0


def test_a_budget_promise_without_revenue_cannot_deter(settled):
    rows=[]
    for audit in (0,500):
        f=Families(settled,conditions=replace(INITIAL,audit=audit))
        f.budget=0
        result=f.oversight.settle(f,Random(42,0,2027),{},0)
        assert not result["auditAvailable"] and not result["investigated"]
        rows.append(result)
    assert rows[0]==rows[1]


def test_current_reference_checks():
    study=json.loads((SAVED/"comparison.json").read_text(encoding="utf-8"))
    assert study["model"]==model_id() and study["conditions"]==asdict(INITIAL)
    assert len(study["sensitivity"])==8 and len(study["history"]["rows"])==2
    assert study["sensitivity"]["noCrime"]["averages"]["crimes"]==0
    assert study["sensitivity"]["noBuyer"]["averages"]["unsold"]>0
