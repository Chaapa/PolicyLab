"""Outside jobs, paid hours and shared care under the 0.31.1 handoff."""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.calendar import Calendar
from policylab.society.choices import CAREER, SAVE
from policylab.society.enterprises import Enterprises
from policylab.society.families import Families
from policylab.society.income import annual_terms, outside_offer
from policylab.society.kinship import extend
from policylab.society.series import validate
from policylab.society.settings import Conditions, FOUNDATION
from tools.society_contracts import compare, plans, verify
from tools.contract_horizon import verify as verify_horizon
from tools.care_access import MODES, observe, plan as capacity_plan, verify as verify_access
from tools.society_families import opening

PUBLISHED = Path(__file__).resolve().parents[1]/"docs/review-0.36/income"


@pytest.mark.parametrize("bad",[-1,4,True,2.0,"3"])
def test_mode_validation(bad):
    with pytest.raises(ValueError):
        Conditions.parse(dict(incomeCycle=bad))


def test_annual_terms_use_rate_and_cap_without_top_up():
    pay = np.array([18000,36000,90000,0])
    hours = np.array([60,120,150,1])
    offer,planned = annual_terms(pay,hours,np.array([15000,20000,13000,520000]))
    assert planned.tolist()==[90,150,150,52]
    assert offer.tolist()==[27000,45000,90000,0]
    assert (pay*planned==offer*hours).all()
    for bad in (9999,520001):
        with pytest.raises(ValueError):
            annual_terms(pay,hours,np.full(4,bad))


def test_annual_reference_is_not_a_second_payment_or_a_new_job():
    p = SimpleNamespace(linkPay=np.array([18000]),linkHours=np.array([90]),
                        annualOffer=np.array([27000]),potential=np.array([38000]),linkPotential=np.array([38000]))
    pay,hours = outside_offer(p,np.array([38000]),1500,50)
    assert (pay[0],hours[0])==(32500,120)
    pay,hours = outside_offer(p,np.array([0]),1500,100)
    assert pay[0]==0
    extend(p,1,potential=40000)
    pay,hours = outside_offer(p,np.array([38000,40000]),1500,100)
    assert pay.tolist()==[38000,40000] and hours.tolist()==[150,150]


def allocate_jobs(pool,employed,linked=30000,plan=CAREER,experience=0):
    # The first worker would win on local preference alone. All workers share one market.
    firms = SimpleNamespace(id=np.array([1]),base_wage=np.array([2000]),closed=np.array([False]),
                            staff=np.array([3]),utilization=np.array([10000]),region=np.array([0]),sector=np.array([0]))
    plant = SimpleNamespace(f=firms,domestic_share=pool,cycle=0,districts=1)
    p = SimpleNamespace(id=np.arange(3),work=np.array(employed),employer=np.array([-1,0,-1]),
                        home=np.arange(3),trade=np.zeros(3,int),potential=np.full(3,40000),
                        craft=np.full(3,50),outsideJob=np.array([True,False,False]),
                        linkPay=np.array([linked,0,0]),plan=np.full(3,plan),experience=np.full(3,experience))
    rng = SimpleNamespace(get=lambda ids,name,limit: np.where(ids==0,0,limit-1) if name=="local work" else ids)
    Enterprises.assign(plant,p,SimpleNamespace(region=np.zeros(3,int)),rng,1500)
    return p,plant


def test_outside_renewal_respects_selection_and_local_capacity():
    p,plant = allocate_jobs(2/3,[True]*3)
    assert plant.pool_size==2 and p.employer.tolist()==[-1,0,0]
    assert plant.external.tolist()==[40000,0,0]
    p,plant = allocate_jobs(1,[True]*3)
    assert plant.pool_size==3 and p.employer.tolist()==[0,0,0] and not plant.external.any()
    p,plant = allocate_jobs(1/2,[False,True,True])
    assert not p.work[0] and not plant.external[0]


def test_unlinked_or_dissatisfied_worker_can_accept_a_local_post():
    for options in (dict(linked=0),dict(plan=CAREER,experience=-1)):
        p,plant = allocate_jobs(2/3,[True]*3,**options)
        assert p.employer.tolist()==[0,0,-1] and plant.external[0]==0
    p,_ = allocate_jobs(2/3,[True]*3,plan=SAVE,experience=-1)
    assert p.employer.tolist()==[-1,0,0]


def diary(mode,need):
    p = SimpleNamespace(id=np.array([1,2]),home=np.array([0,0]),work=np.array([True,False]),
                        alive=np.ones(2,bool),age=np.array([30,31]),
                        employer=np.array([0,-1]),schedule=np.array([150,150]),
                        outsideJob=np.zeros(2,bool),linkPay=np.zeros(2,int),linkHours=np.ones(2,int))
    # Each school-age child needs 40 hours. Keep one diary per adult.
    cfg = Conditions(timeHours=180,careHours=40,incomeLink=100,incomeCycle=mode)
    h = SimpleNamespace(live=np.ones(1,bool),kids=np.array([need//cfg.careHours]))
    f = SimpleNamespace(p=p,h=h,conditions=cfg,plants=SimpleNamespace(construction_wage=np.zeros(2,int)))
    d = Calendar(f,np.arange(2))
    assert d.need[0]==need
    d.assign(f)
    return d


def test_care_uses_spare_time_first_and_exposes_unmet_hours():
    former = diary(2,120)
    current = diary(3,120)
    assert former.free.tolist()==[120,120]
    assert current.free[0]>=150 and current.care.sum()==120 and current.short[0]==0
    constrained = diary(3,240)
    assert constrained.care.sum()==240 and constrained.free.sum()==120
    missing = diary(3,400)
    assert missing.care.sum()==360 and missing.short[0]==40 and not missing.free.any()


def test_no_renewal_of_imputed_opening_employers_and_weight_zero_unchanged():
    run = opening(500,76)
    for weight in (0,100):
        a,b = [Families(run,conditions=replace(FOUNDATION,incomeLink=weight,incomeCycle=k)) for k in (0,1)]
        assert not hasattr(a.p,"outsideJob")
        if weight:
            assert not b.p.outsideJob.any()
        for year in (2027,2028):
            a.year(year,{})
            b.year(year,{})
            if weight and year==2028:
                break
            assert np.array_equal(a.p.wage,b.p.wage)
            assert np.array_equal(a.h.gross,b.h.gross)
            if weight:
                assert np.array_equal(b.p.outsideJob,b.plants.external>0)


def test_comparison_holds_the_same_ids_and_counts_zeroes_separately():
    panel = dict(working=np.ones(4,bool),home=np.arange(4),stable=np.ones(4,bool),
                 gross=[np.ones(4,int)*10,np.array([0,10,10,10]),np.array([10,0,30,10])],
                 tenants=np.ones(4,bool),burden=np.array([True,False,True,False]),
                 switch=np.array([False,False,True,False]),total=4,zero=1,high=1,error=0,workHours=0,
                 care=0,unmet=0,stressed=0,homes=4,jobs=4,externalPay=0,income=30)
    moved = dict(panel,stable=np.array([True,True,True,False]))
    rows = compare(42,"reference",[panel,moved])
    for r in rows:
        assert r["same"]==3 and r["firstZero"]==r["first"]==1
        assert r["comparable"]==r["second"]==2
        assert r["switchJump"]==r["secondZero"]==1
        assert r["matched"]==3 and r["matchedHigh"]==1


def test_zero_weight_preserves_published_opening_and_closing_indicators():
    def unchanged(folder):
        data = json.loads((folder/"changes.json").read_text(encoding="utf-8"))
        return [r for r in data["changes"] if r["weight"]==0]
    archive = unchanged(PUBLISHED.parent.with_name("review-0.31"))
    assert len(archive)==80
    assert unchanged(PUBLISHED)==archive


def test_published_contract_check_and_replay_specs():
    report = verify(PUBLISHED)
    assert len(verify_horizon(PUBLISHED)["results"])==16
    assert len(report["results"])==24
    for case,spec in plans().items():
        stored = json.loads((PUBLISHED/f"contracts-{case}.json").read_text(encoding="utf-8"))
        assert validate(stored)==spec
        left,right = spec["plans"]
        assert left["conditions"]["incomeLink"]==100 and left["conditions"]["incomeCycle"]==0
        assert dict(left,conditions=dict(left["conditions"],incomeCycle=3))==right
        old,new = [report["results"][f"fresh.{case}.{step}"] for step in (0,3)]
        assert new["comparable"]==old["comparable"]>0
        assert new["second"]<old["second"]
        assert 0<new["switch"]<old["switch"]


def test_paid_hours_and_family_hours_cover_the_same_need():
    run = opening(500,242)
    rows = {k:observe(run,242,k,MODES[k]) for k in ("unpaid","current","capacity")}
    assert rows["unpaid"]["careReceipts"]==rows["unpaid"]["careBuyers"]==0
    assert len({r["need"] for r in rows.values()})==1
    for r in rows.values():
        assert r["need"]==r["careUsed"]+r["nurseryUsed"]+r["nannyUsed"]+r["timeShort"]
        assert r["careReceipts"]==6*r["nurseryUsed"]+14*r["nannyUsed"]
        assert not r["sectorError"]


def test_published_care_diagnostic_isolates_capacity():
    assert len(verify_access(PUBLISHED)["results"])==14
    a,b = capacity_plan()["plans"]
    assert dict(a,conditions=dict(a["conditions"],nurseryHours=30000,nannyHours=30000))==b
