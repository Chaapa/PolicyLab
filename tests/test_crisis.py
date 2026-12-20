"""Credit losses, resolution, reserve planning and reproducible paired scenarios."""
from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.audit import credit
from policylab.society.crisis import conditions, resolve, settle
from policylab.society.families import Families
from policylab.society.funding import apportion
from policylab.society.planning import begin, save
from policylab.society.series import validate
from policylab.society.settings import Conditions
from policylab.society.shadow import funded_contracts
from tools.society_crisis import CASES, verify
from tools.society_families import opening


@pytest.mark.parametrize("key,value",[("shockYear",2026),("shockYear",2077),("shockYears",0),
                                      ("shockDepth",101),("rollover",-1),("resolution",3),
                                      ("safetyFund",1.5),("planning",True)])
def test_invalid_crisis_inputs(key,value):
    with pytest.raises(ValueError):
        Conditions.parse({key:value})


def test_temporary_shock_uses_initial_controls():
    cfg = Conditions(shockDepth=65,imports=200,exports=120,creditSupply=60)
    before = conditions(cfg,2029)
    assert before==conditions(cfg,2032)
    assert before["exportDemand"]==120 and before["importCost"]==200
    assert conditions(cfg,2030)==conditions(cfg,2031)==dict(shock=65,exportDemand=42,
                                                           importCost=250,creditAvailable=21)


def books():
    return [dict() for _ in range(3)]


@pytest.mark.parametrize("need,loss,draw,repaid",[(0,0,0,100),(30,0,0,70),(80,40,0,20),(140,60,40,0)])
def test_only_maturing_unpaid_principal_can_default(need,loss,draw,repaid):
    cfg = Conditions(funding=1,rollover=40)
    bank = SimpleNamespace(notes=np.array([20,15,5]),capital=np.full(3,12000),reserves=np.full(3,12000),
                           closed=np.zeros(3,bool),backstop=0)
    family = SimpleNamespace(conditions=cfg,history=[dict(year=2029,budget=-100)],budget=-need,
                             plants=SimpleNamespace(market=SimpleNamespace(system=bank)))
    event = dict(issueLimit=40,lenders=books())
    result = settle(family,event,apportion)
    assert result["stateDefault"]==loss==result["localWriteoff"]+result["externalWriteoff"]
    assert sum(b["noteLoss"] for b in event["lenders"])==100*result["localWriteoff"]
    assert result["publicDraw"]==draw and result["publicRepaid"]==repaid
    assert family.budget==loss-need
    if need==140:
        assert [b["noteLoss"] for b in event["lenders"]]==[1200,900,300]


def test_finite_fund_only_resolves_affordable_books():
    b = SimpleNamespace(capital=np.array([-5,-1,0]),initial_equity=np.full(3,10),
                        closed=np.zeros(3,bool),reserves=np.full(3,100),backstop=21)
    records = books()
    r = resolve(b,records,2)
    assert r["bankFailures"]==3 and r["recapitalized"]==2
    assert not r["safetyLeft"] and b.closed.tolist()==[True,False,False]
    assert b.capital.tolist()==[-5,10,10] and b.reserves.tolist()==[100,111,110]
    assert [row["injection"] for row in records]==[0,11,10]
    b.capital[1] = -1
    r = resolve(b,records,2)
    assert r["bankFailures"]==1 and r["banksClosed"]==2 and r["bankAid"]==0


def test_shared_wallet_only_pays_for_funded_contracts():
    deals = [(9,1,True),(10,0,False),(12,2,False)]
    cash = np.array([53,0])
    payments = np.array([40,40,40])
    assert funded_contracts(deals,np.array([0,0,1]),cash,payments)==deals[:2]
    assert payments.tolist()==[13,40,0] and cash.tolist()==[53,0]


@pytest.fixture(scope="module")
def world():
    return opening(1600,44)


def advance(f,start,end):
    for year in range(start,end+1):
        f.year(year,{"dividend":250})
        assert credit(*f.history[-2:])


def test_same_start_closed_banks_stop_new_operations_and_old_claims_clear(world):
    f = Families(world,conditions=Conditions(**CASES["freeze"]))
    other = Families(world,conditions=Conditions(**CASES["control"]))
    advance(f,2027,2029)
    advance(other,2027,2029)
    assert f.history==other.history
    rescued = Families(world,conditions=Conditions(**CASES["rescue"]))
    advance(f,2030,2033)
    advance(rescued,2027,2033)
    first = f.history[4]
    assert 0<first["localWriteoff"]<first["stateDefault"]<=first["noteOpening"]
    assert first["banksClosed"]==first["bankFailures"]>0
    assert first["stateDefault"]==rescued.history[4]["stateDefault"]
    assert rescued.history[4]["bankAid"]>0 and rescued.history[4]["banksClosed"]<first["banksClosed"]
    for k,b in enumerate(first["lenders"]):
        if b["closed"]:
            assert not b["notes"]
            for row in f.history[5:]:
                next_bank = row["lenders"][k]
                assert next_bank["closed"] and not next_bank["advances"] and not next_bank["notes"]
    assert f.history[6]["issueLimit"]==1600*15000 and not f.history[6]["shock"]
    assert not any(sum(r["sectors"].values()) for r in f.history[1:])
    for name in ("localWriteoff","externalWriteoff","banksClosed","issueLimit"):
        broken = deepcopy(first)
        broken[name] += 1
        assert not credit(f.history[3],broken)
    broken = deepcopy(first)
    broken["safetyOpening"] += 100
    broken["safetyLeft"] += 100
    assert not credit(f.history[3],broken)
    broken = deepcopy(first)
    broken["lenders"][0]["noteLoss"] += 1
    assert not credit(f.history[3],broken)


def test_household_plan_keeps_deadline_and_does_not_create_spending_money():
    h = SimpleNamespace(live=np.array([True]),adults=np.array([1]),kids=np.array([0]),
                        stress=np.array([False]),cash=np.array([20000]),fund=np.array([0]),
                        savers=np.array([1]))
    f = SimpleNamespace(h=h,p=SimpleNamespace(home=np.array([0])))
    def step(year):
        return begin(f,year,np.array([0]),np.array([3]))
    early = step(2027)
    assert h.dueYear[0]==2029 and h.target[0]==4400
    assert save(h,np.array([0]),np.array([500]))[0]==800
    h.stress[0] = True
    late = step(2028)
    assert h.dueYear[0]==2029 and h.target[0]==9900 and h.revised[0] and late[0]>early[0]
    assert save(h,np.array([0]),np.array([0]))[0]==0
    h.stress[0] = False
    h.cash[0] = 10000
    step(2029)
    assert h.target[0]==9900 and not save(h,np.array([0]),np.array([0]))[0]
    step(2030)
    assert h.started[0]==2030 and h.target[0]==4400


def test_family_ledger_and_decision_breakdown(world):
    f = Families(world,conditions=Conditions(**CASES["plans"]))
    advance(f,2027,2033)
    rows = f.history[1:]
    assert sum(r["plansMissed"] for r in rows)>0 and sum(r["plansRevised"] for r in rows)>0
    assert rows[0]["planChoices"]>0 and rows[0]["planExtra"]>0
    for r in rows:
        assert r["investment"]==r["fundOpening"]+r["returns"]-r["fundDrawn"]+r["fundSaved"]
        profile = r["profile"]
        if profile and profile.get("reserve"):
            a = profile["reserve"]
            assert a["started"]<=r["year"]<=a["dueYear"]
            assert a["fundStart"]+a["fundReturn"]-a["fundDraw"]+a["saved"]==profile["fund"]
            d = profile["decision"]
            if d:
                for j,total in enumerate(d["scores"]):
                    if total is not None:
                        assert sum(d[k][j] for k in ("base","strategy","memory","social"))==pytest.approx(total,abs=.03)
    broken = deepcopy(rows[1])
    broken["fundSaved"] += 1
    assert not credit(rows[0],broken)


def test_published_crisis_study():
    report = verify()
    x = report["summary"]
    assert x["control"]["stateDefault"]==x["slump"]["stateDefault"]==0
    assert x["freeze"]["stateDefault"]>0 and x["freeze"]["localWriteoff"]>0
    assert x["rescue"]["banksClosed"]<x["freeze"]["banksClosed"]
    assert x["plans"]["plansMet"] and x["plans"]["plansMissed"]
    for key,spec in report["pairs"].items():
        assert validate(spec)==spec
        for plan,name in zip(spec["plans"],("freeze",key),strict=True):
            assert Conditions.parse(plan["conditions"])==Conditions(**CASES[name])
