"""Regression checks for split households, trustees, migration and opening portfolios."""
from dataclasses import asdict

import numpy as np
import pytest

from policylab.society.audit import check_year
from policylab.society.families import Families
from policylab.society.kinship import care_and_support, cross_border, divide, distribute, extend, guardians
from policylab.society.service import DEFAULTS, SAVED, experiment
from policylab.society.settings import Conditions, INITIAL, LIMITS
from policylab.state.markets import Random
from tools.society_families import opening, verify


@pytest.fixture(scope="module")
def economy():
    return opening(1000,42)


@pytest.fixture()
def family(economy):
    return Families(economy)


@pytest.mark.parametrize("name",["companies","concentration","divorce","maintenance","arrivals","exits"])
def test_ranges(name):
    low,high=LIMITS[name]
    for v in (low,high):
        assert getattr(Conditions.parse({name:v}),name)==v
    for v in (low-1,high+1,True,0.5):
        with pytest.raises(ValueError,match=name):
            Conditions.parse({name:v})
    assert Conditions.parse({})==INITIAL


def test_opening_does_not_create_company_at_old_breakpoint():
    small,large=[Families(opening(n,42)).units.portfolios() for n in (3125,3126)]
    assert len(small)==len(large)==8
    assert small.sum()==large.sum()==913
    assert abs(small.max()-large.max())<=2


def test_distribution_weights_preserve_corporate_and_private_stock(economy):
    panels=[Families(economy,conditions=Conditions(concentration=w)).units for w in (0,50,100)]
    assert len({int(b.portfolios().sum()) for b in panels})==1
    assert all(np.array_equal(b.investor,panels[0].investor) for b in panels)
    assert panels[0].start.max()<panels[1].start.max()<panels[2].start.max()
    assert all(len(b.start)==8 for b in panels)


def test_separate_assets_for_wards_and_public_fallback(family):
    p,h=family.p,family.h
    src=np.flatnonzero((h.kids>0)&(h.adults==1))[0]
    child=np.flatnonzero((p.home==src)&(p.age<18))
    adult=np.flatnonzero((p.home==src)&(p.age>=18))
    other=np.flatnonzero((p.home!=src)&(p.age>=18))[0]
    p.alive[adult]=False
    p.parent[child]=-1
    family.roster()
    unit,loan,cash,budget=h.unit[src],h.loan[src],h.cash[src],family.budget
    state=guardians(family)
    assert state["publicCare"]==len(child) and state["kinCare"]==0
    assert (p.guardian[child]==-2).all() and state["trustHomes"]==1
    assert state["trustAssets"]==family.wealth()[src] and state["trustDebt"]==loan
    p.parent[child]=other
    kin=guardians(family)
    assert kin["kinCare"]==len(child) and not kin["publicCare"]
    assert (p.guardian[child]==other).all()
    other_cash=h.cash[p.home[other]]
    transfers=care_and_support(family)
    assert transfers["careCost"]==6900*len(child)==budget-family.budget
    assert h.cash[src]==cash+transfers["careCost"] and h.cash[p.home[other]]==other_cash
    assert (h.unit[src],h.loan[src])==(unit,loan)
    p.age[child]=18
    family.roster()
    assert guardians(family)["trustHomes"]==care_and_support(family)["careCost"]==0


def test_division_support_arrears_and_closure(family):
    h,p=family.h,family.p
    a=np.flatnonzero((p.spouse>=0)&(h.kids[p.home]>=1)&(h.adults[p.home]==2))[0]
    b=p.spouse[a]
    src=p.home[a]
    kids=np.flatnonzero((p.age<18)&(p.home==src))
    h.cash[src],h.fund[src],h.arrears[src]=5000,3501,77
    before=family.assets()
    unit,loan=h.unit[src],h.loan[src]
    dest=len(h.live)
    extend(h,1,live=True)
    split=divide(family,np.array([a]),np.array([dest]))
    assert split["divorces"]==1 and p.spouse[a]==p.spouse[b]==-1
    assert family.assets()==before and h.arrears[dest]==38 and h.arrears[src]==39
    assert h.cash[dest]+h.fund[dest]==split["splitAssets"]
    assert (h.unit[src],h.loan[src])==(unit,loan) and h.loan[dest]==0
    assert (p.payer[kids]==a).all() and (p.home[kids]==src).all()
    p.home[a]=dest
    family.roster()
    h.cash[dest]=101
    cash,opening_total=h.cash[src],family.assets()
    settled=care_and_support(family)
    assert settled["supportPaid"]==101 and h.cash[src]==cash+101
    assert h.cash[dest]==0 and family.assets()==opening_total
    assert settled["supportArrears"]==3600*len(kids)-101
    assert p.unpaid[kids].max()-p.unpaid[kids].min()<=1
    p.age[kids]=18
    family.roster()
    closed=care_and_support(family)
    assert closed["supportClosed"]==settled["supportArrears"]
    assert not closed["supportPaid"] and not closed["supportArrears"]
    assert (p.payer[kids]==-1).all()


def test_single_title_and_whole_dollar_remainder(family):
    h,p=family.h,family.p
    a,b=[np.flatnonzero(p.home==i)[0] for i in (1,2)]
    before=h.cash.copy()
    outcome=distribute(family,np.array([0]),np.array([101]),np.array([11]),
                       np.array([43]),np.array([1]),np.array([100]),2030,{0:[a,b]})
    assert outcome["sharedEstates"]==1 and outcome["heirs"]==2
    assert [r["amount"] for r in family.receipts]==[51,50]
    assert [r["unit"] for r in family.receipts]==[101,None]
    assert [r["tax"] for r in family.receipts]==[6,5]
    assert list((h.cash-before)[1:3])==[8,50] and (h.cash-before).sum()+43==101


def test_migration_needs_vacancies_and_closes_titles(economy):
    f=Families(economy,conditions=Conditions(arrivals=50,exits=0))
    h,p=f.h,f.p
    before=f.assets()
    for year in range(2027,2030):
        m=cross_border(f,Random(f.seed,0,year))
        before+=m["entryCash"]
        assert f.assets()==before and m["exitHomes"]==0
        assert np.unique(h.unit[h.live]).size==h.live.sum()
    assert h.live.sum()==len(f.units.owner) and m["entryWait"]>0
    assert np.unique(p.id).size==len(p.id)
    outgoing=Families(economy,conditions=Conditions(arrivals=0,exits=50))
    b=outgoing.units
    old_loan=outgoing.h.loan.sum()
    before=outgoing.assets()
    m=cross_border(outgoing,Random(outgoing.seed,0,2027))
    assert m["leftState"]==outgoing.p.emigrated.sum()>0 and m["enterHomes"]==0
    assert not (outgoing.p.alive&outgoing.p.emigrated).any()
    assert old_loan-outgoing.h.loan.sum()==m["exitLoan"]
    assert before-outgoing.assets()==m["exitCash"]-m["exitEquity"]+m["exitBills"]
    for ids in (b.controller,b.investor):
        assert outgoing.h.live[ids[ids>=0]].all()


def test_identical_settings_and_independent_audit(economy):
    cfg=Conditions(companies=4,arrivals=0,exits=0,divorce=0,maintenance=0)
    out=experiment(economy,dict(DEFAULTS,years=2,conditions=asdict(cfg)))
    for path in out["paths"].values():
        prev,r=path["rows"][:2]
        assert len(r["firms"])==4
        assert not any(r[k] for k in ("arrived","leftState","divorces","supportDue"))
        for key in ("publicCare","supportArrears","arrived","exitBills","enterHomes"):
            with pytest.raises(ArithmeticError,match="custody|demography"):
                check_year(prev,{**r,key:r[key]+1},economy.layout)


def test_published_50_year_runs():
    verify(SAVED)
