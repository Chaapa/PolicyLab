"""Checks that also run from a source checkout with only the pinned statutes."""
from dataclasses import asdict, replace
from types import SimpleNamespace
import json

import numpy as np
import pytest

from policylab.society.audit import appropriations, docket_balances, warnings
from policylab.society.docket import Report, resolve, schedule
from policylab.society.funding import allocation
from policylab.society.law import compile_law
from policylab.society.property import purchase_threshold
from policylab.society.service import calculate, DEFAULTS
from policylab.society.settings import Conditions, FOUNDATION
from tools.society_families import opening
from tools.society_recovery import BILL


@pytest.mark.parametrize("parameter,invalid", [
    ("caseYears", 6), ("purchaseMode", -1), ("spendingPriority", 3), ("caseYears", True),
])
def test_config(parameter, invalid):
    assert Conditions.parse(asdict(FOUNDATION)) == FOUNDATION
    with pytest.raises(ValueError):
        Conditions.parse({parameter:invalid})


def test_flat_and_cost_modes_remove_the_second_bonus():
    plan = np.array([False, True, True, True])
    rent = np.array([1000, 1000, 1000, 1000])
    cost = np.array([1000, 1000, 500, 3000])
    assert purchase_threshold(0,plan,rent,cost).tolist() == [240,2040,2040,2040]
    assert purchase_threshold(1,plan,rent,cost) == 240
    assert purchase_threshold(2,plan,rent,cost).tolist() == [240,240,320,120]


@pytest.mark.parametrize("mode,expected", [(0,(6000,0)),(1,(4500,1500)),(2,(3000,3000))])
def test_funded_grants_and_investigations_share_one_ceiling(mode, expected):
    assert allocation(mode,9000,6000,5000,3000) == expected
    assert allocation(mode,9000,0,5000,3000) == (0,0)
    assert allocation(mode,9000,6000,0,3000) == (6000,0)
    assert allocation(mode,0,0,0,0) == (0,0)
    assert allocation(mode,9000,None,1500,3000) == (9000,1500 if mode else 0)


def test_fifo_expiration_migration_and_branch_isolation():
    p = SimpleNamespace(alive=np.array([True,False,True]),id=np.array([11,12,13]))
    batch = [Report(2027,0,11,45),Report(2028,1,12,20),Report(2028,2,13,35),
             Report(2029,0,11,70),Report(2029,0,51,60)]
    done, carry, expired, missing = schedule(batch,p,2030,2,1)
    assert done == batch[2:3] and carry == batch[3:4]
    assert expired == 1 and missing == 2 and len(batch) == 5
    assert schedule(carry,p,2031,2,1)[0] == carry
    assert schedule(carry,p,2032,2,1)[2] == 1


@pytest.mark.parametrize("victim_alive", [True,False])
def test_old_theft_cannot_overdraw_or_pay_an_unrelated_family(victim_alive):
    h = SimpleNamespace(live=np.array([True,victim_alive]),key=np.array([1,2]),
                        cash=np.array([35,0]),harmed=np.array([0,80]))
    p = SimpleNamespace(record=np.zeros(1,int), home=np.array([0]),
                        illegal=np.array([80]), penalty=np.zeros(1,int))
    rng = SimpleNamespace(year=2029,get=lambda *args: [0])
    case = Report(2028,0,11,80,1,2)
    result = resolve([case], SimpleNamespace(h=h,p=p), None,rng,100,2,2)
    assert p.record[0] == 1 and h.cash[0] == 0
    assert h.cash[1] == result["lateRestored"] == (35 if victim_alive else 0)
    assert h.harmed[1] == p.illegal[0] == 80 - h.cash[1]
    assert result["lateFines"] == p.penalty[0] == 35 - h.cash[1]


def test_delayed_corruption_removes_only_the_original_official():
    p = SimpleNamespace(record=np.zeros(2,int),home=np.arange(2),illegal=np.array([90,0]),
                        penalty=np.zeros(2,int),barred=np.zeros(2,int))
    h = SimpleNamespace(cash=np.array([130,10]))
    rng = SimpleNamespace(year=2030,get=lambda *args: [0])
    agency = SimpleNamespace(seats=np.array([1,0]),scandals=np.zeros(3),
                            shadow=SimpleNamespace(bans={},contacts={7:0}))
    result = resolve([Report(2028,0,12,90,party=2,contractor=7)],
                     SimpleNamespace(h=h,p=p),agency,rng,100,4,2)
    assert result["latePublicRestored"] == 90 and result["lateFines"] == 40
    assert result["lateRemoved"] == 1 and agency.seats.tolist() == [1,-1]
    assert agency.scandals[2] == 1 and p.barred.tolist() == [2034,0]
    assert agency.shadow.bans == {7:2032} and not agency.shadow.contacts


def test_combined_world_keeps_four_paths_and_reconciles_every_year():
    run = opening(500,42)
    cfg = replace(FOUNDATION,audit=3)
    result = calculate(run,compile_law(BILL,run.layout),years=6,follow=1,branch=0,
                       channels=DEFAULTS["channels"],conditions=cfg,details=False)
    assert set(result["paths"]) == {"base","absent","voted","law"}
    assert json.dumps(result,allow_nan=False)
    for path in result["paths"].values():
        rows = path["rows"]
        assert rows[1]["pendingCases"] and sum(r["lateInvestigated"] for r in rows[1:])
        for before,row in zip(rows,rows[1:]):
            assert row["warnings"] == warnings(before,row)
            assert row["warningCount"] == len(row["warnings"])
            assert row["crimeError"] == row["budgetError"] == row["sectorError"] == 0
            assert not appropriations(dict(row,aid=row["aid"]+1))
            assert not docket_balances(before,dict(row,pendingCases=row["pendingCases"]+1))
            assert row["auditCost"] <= row["auditReserve"] <= row["tax"]
            assert row["creditDenied"] + row["purchases"] == row["purchaseApplicants"]
            assert row["cheaperToBuy"] <= row["purchaseEligible"]
            assert all(x["year"] < row["year"] for x in row["lateCases"])
    assert all(not row["active"] for row in result["paths"]["absent"]["rows"])
    assert result["paths"]["law"]["rows"][1]["active"]
