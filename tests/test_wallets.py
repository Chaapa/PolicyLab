"""Check both sides of personal deposits, finite cover and family goal choices."""
from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.audit import credit
from policylab.society.families import Families
from policylab.society.goals import begin
from policylab.society.series import validate
from policylab.society.settings import Conditions
from policylab.society.wallets import prorate
from tools.society_families import opening
from tools.society_wallets import CASES, PAIRS, verify


@pytest.mark.parametrize("key,value",[("accountLimit",-1),("accountLimit",1000001),("panic",101),
                                      ("panic",True),("insuredLimit",2.5),("insurancePool",-1),
                                      ("planning",3)])
def test_bad_account_conditions(key,value):
    with pytest.raises(ValueError):
        Conditions.parse({key:value})


def test_queue_respects_amounts_and_breaks_ties_without_creating_cash():
    amounts = np.array([4,4,0,2])
    ties = np.array([3,1,0,2])
    assert prorate(4,amounts,ties).tolist()==[1,2,0,1]
    assert prorate(12,amounts,ties).tolist()==amounts.tolist()
    assert not prorate(-4,amounts,ties).any()
    assert not prorate(1,amounts[:0],ties[:0]).size


def test_unaffordable_course_leaves_money_for_next_goal():
    from policylab.society.property import SELF
    h = SimpleNamespace(live=np.ones(2,bool),unit=np.arange(2),stress=np.zeros(2,bool),
                        kids=np.zeros(2,int),target=np.full(2,4400),fund=np.zeros(2,int),
                        remaining=np.full(2,2),basis=np.full(2,13200),arrears=np.array([1,0]),
                        cash=np.full(2,14400),gross=np.zeros(2,int),security=np.zeros(2,int))
    p = SimpleNamespace(home=np.arange(2),age=np.full(2,40),craft=np.zeros(2,int),work=np.zeros(2,bool))
    units = SimpleNamespace(title=lambda _:np.full(2,SELF),price=np.full(2,300000))
    begin(SimpleNamespace(h=h,p=p,units=units),np.arange(2))
    assert h.topGoal.tolist()==[2,2]
    assert h.schoolBudget.tolist()==[0,1200]
    assert h.bufferBudget.tolist()==[1199,0]
    assert not h.homeNeed.any()
    assert np.array_equal(h.committed+h.schoolBudget,h.envelope)


@pytest.fixture(scope="module")
def world():
    return opening(1600,44)


def advance(f,year):
    f.year(year,{"dividend":500})
    assert credit(*f.history[-2:])
    r = f.history[-1]
    assert not (sum(r["sectors"].values()) or r["sectorError"] or r["budgetError"])
    return r


@pytest.fixture(scope="module")
def crisis(world):
    f = Families(world,conditions=Conditions(**CASES["goals"]))
    for year in range(2027,2034):
        r = advance(f,year)
        w,h = f.wallets,f.h
        assert np.all((0<=w.placed)&(w.placed<=2000))
        assert np.array_equal(w.placed,w.early+w.principal+w.covered+w.net)
        assert np.array_equal(w.claim,np.minimum(500,w.loss))
        assert np.all(w.covered<=w.claim) and np.all(w.interest<=w.outstanding//100)
        assert np.all(w.early<=w.requested) and not w.early[w.wave==0].any()
        assert np.all(h.extra+h.schoolOut+h.homeOut<=h.envelope)
        assert np.all(h.schoolOut<=h.schoolBudget) and np.all(h.homeOut<=h.homeBudget)
        if r["profile"]:
            assert r["profile"]["accounts"]==w.profile(0)
    return f.history


def test_delayed_withdrawals_and_uncovered_losses_are_different(crisis):
    assert not any(r["rushClaims"] or r["depositLoss"] for r in crisis[1:4])
    assert sum(r["depositYield"] for r in crisis[1:4])>0
    run,loss = crisis[4:6]
    assert run["waiting"] and 0<run["rushPaid"]<run["rushClaims"]
    assert run["rushQueued"]>run["depositLoss"]==run["coverPaid"]>0
    assert run["accountCase"]["wave"] and not run["saversHit"]
    assert any(b["firstPaid"] and b["laterClaims"] and b["withdrawn"]<b["firstClaims"]+b["laterClaims"]
               for b in run["lenders"])
    assert loss["rushQueued"]==0 and loss["saversHit"]>0
    assert loss["accountCase"]["net"]>0
    assert 0<loss["coverPaid"]==run["coverLeft"]<loss["claimedCover"]
    assert run["coverPaid"]+loss["coverPaid"]==1600*60
    assert loss["banksClosed"]==3
    for r in crisis[6:]:
        assert not (r["placed"] or r["depositors"] or r["rushPeople"] or r["coverLeft"])
        assert r["accountCase"] is None
    for prior,current in zip(crisis[1:-1],crisis[2:],strict=True):
        for a,b in zip(prior["lenders"],current["lenders"],strict=True):
            if a["closed"]:
                assert not b["clients"] and not b["saverStart"]


def test_goals_and_actual_spending_are_distinct(crisis):
    r = crisis[4]
    case = r["goalCase"]
    assert r["goalSwitches"]>0 and case["short"]>0
    assert sum(case["budget"])<=case["available"]<sum(case["need"])
    assert all(0<=spent<=budget<=need for spent,budget,need in
               zip(case["spent"],case["budget"],case["need"],strict=True))
    assert r["goalSpent"]<r["reserved"]<=r["lifeBudget"]
    assert r["schoolSpent"]==r["tuition"]>0 and 0<r["homeSpent"]<=r["down"]
    assert r["bufferSpent"]==r["planExtra"]>0


def test_corrupt_bank_fund_and_family_entries_are_rejected(crisis):
    for group,keys in [(None,("coverLeft","rushQueued","depositYield","saversHit","schoolSpent","goalSpent")),
                       ("lenders",("firstPaid","writeDown","purchasedNotes","depositRecovery","openMoney")),
                       ("sectors",("insuranceFund","accountAdjustment"))]:
        for key in keys:
            broken = deepcopy(crisis[4])
            target = broken["lenders"][0] if group=="lenders" else broken[group] if group else broken
            target[key] += 1
            assert not credit(crisis[3],broken),key
    broken = deepcopy(crisis[4])
    broken["coverStart"] += 1
    broken["coverLeft"] += 1
    assert not credit(crisis[3],broken)


def test_no_secondary_market_without_public_financing(world):
    f = Families(world,conditions=Conditions(accountLimit=1200,panic=100,shockYear=2027,shockDepth=65))
    for year in (2027,2028):
        r = advance(f,year)
        assert r["placed"] and r["rushClaims"] and r["rushClaims"]==r["rushPaid"]
        assert not sum(b["purchasedNotes"]+b["saverYield"] for b in r["lenders"])
        assert not (r["lifeBudget"] or r["depositLoss"] or r["coverPaid"])


def test_zero_limit_leaves_aggregate_run_unchanged(world):
    other = Families(world,conditions=Conditions(panic=100,insurancePool=500,insuredLimit=10))
    default = Families(world)
    assert other.wallets is None
    assert advance(other,2027)==advance(default,2027)


def test_published_wallet_study_and_pairs():
    result = verify()
    s = result["summary"]
    assert s["calm"]["rushClaims"]==s["run"]["coverPaid"]==0
    assert s["run"]["rushQueued"]>0
    assert s["insured"]["exhausted"]==len(result["seeds"])
    assert s["insured"]["coverPaid"]==result["size"]*CASES["insured"]["insurancePool"]
    assert 0<s["insured"]["uninsuredLoss"]<s["run"]["uninsuredLoss"]
    assert s["goals"]["goalShort"] and s["goals"]["goalSwitches"]
    assert s["rescue"]["recapitalized"]>0
    for key,pair in PAIRS.items():
        spec = result["pairs"][key]
        assert validate(spec)==spec
        for plan,name in zip(spec["plans"],pair,strict=True):
            assert Conditions.parse(plan["conditions"])==Conditions(**CASES[name])
