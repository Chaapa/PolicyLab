"""Case-level defenses against premature sanctions, mistaken identity and budget drift."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society import court
from policylab.society.audit import docket_balances, warnings
from policylab.society.court import Charge, Hearings
from policylab.society.docket import Report
from policylab.society.law import compile_law, condition_result
from policylab.society.series import validate
from policylab.society.service import calculate, DEFAULTS
from policylab.society.settings import Conditions
from policylab.state.markets import Random
from tools import society_justice as study
from tools.society_families import opening
from tools.society_recovery import BILL

PUBLISHED = Path(__file__).resolve().parents[1]/"docs/review-0.35/justice"


@pytest.mark.parametrize("name,value",[("courtMode",3),("courtMode",True),("courtShare",101),
                                       ("courtYears",0),("courtYears",6),("appealRate",-1),
                                       ("appealRate",100.0),("wrongSuspect",101)])
def test_bad_procedure(name,value):
    with pytest.raises(ValueError):
        Conditions.parse({name:value})


def world(**changes):
    p = SimpleNamespace(id=np.arange(11,15),home=np.arange(4),age=np.full(4,28),
                        alive=np.ones(4,bool),record=np.zeros(4,int),illegal=np.array([80,0,55,0]),
                        penalty=np.zeros(4,int),barred=np.zeros(4,int))
    h = SimpleNamespace(key=np.arange(21,25),cash=np.array([140,0,37,5]),
                        harmed=np.array([0,80,0,0]),live=np.ones(4,bool))
    agency = SimpleNamespace(trials=[],appeals=[],seats=np.array([0,3,-1]),scandals=np.zeros(3),
                             shadow=SimpleNamespace(bans={},contacts={7:0}))
    cfg = replace(study.APPEAL,appealRate=100,courtShare=100,wrongSuspect=0)
    return SimpleNamespace(p=p,h=h,conditions=replace(cfg,**changes)),agency


def step(f,a,year,amount=5000,events=(),fine=100):
    return Hearings(a,f,year,amount).finish(a,f,Random(12,0,year),events,0,fine,4,2)


def rolls(monkeypatch,first,second):
    values = {"trial evidence":first,"appeal evidence":second}
    monkeypatch.setattr(court,"draws",lambda cases,seed,key,n:np.full(len(cases),values.get(key,0)))


def test_review_stays_money_record_office_and_contract_then_uses_filing_terms(monkeypatch):
    f,a = world()
    rolls(monkeypatch,0,0)
    r = step(f,a,2027,events=[Report(2027,0,11,80,party=2,contractor=7)],fine=50)
    assert r["courtCost"]==0 and r["trialPending"]==1
    r = step(f,a,2028,fine=0)
    assert r["appealFiled"]==r["firstConvicted"]==1 and not r["finalCases"]
    assert r["courtCases"][0]["proved"] is None
    assert a.seats[0]==0 and not a.scandals.any() and not a.shadow.bans
    assert f.h.cash[0]==140 and not f.p.record.any() and not f.p.barred.any()
    r = step(f,a,2029,fine=0)
    assert r["delayYears"]==2 and r["latePublicRestored"]==80 and r["lateFines"]==40
    assert a.seats.tolist()==[-1,3,-1] and a.scandals[2]==1 and f.p.barred[0]==2033
    assert a.shadow.bans=={7:2031} and not a.shadow.contacts and r["courtBans"]==1
    assert not step(f,a,2030)["finalCases"] and f.p.record[0]==1 and f.h.cash[0]==20


@pytest.mark.parametrize("first,second,corrected,wrong",[(0,99,1,0),(99,0,0,1),(0,0,0,1),(99,99,0,0)])
def test_wrong_suspect_appeal_in_both_directions(monkeypatch,first,second,corrected,wrong):
    f,a = world(wrongSuspect=100)
    rolls(monkeypatch,first,second)
    r = step(f,a,2027,events=[Report(2027,0,11,80,1,22)])
    assert r["mistakenFiled"] and a.trials[0].person==13
    before = step(f,a,2028)
    assert before["wrongFirst"]==int(first==0) and not f.p.record.any()
    assert before["defenceAppeals"]==int(first==0)
    after = step(f,a,2029)
    assert after["corrected"]==after["wrongCleared"]==corrected
    assert after["introduced"]==int(first==99 and wrong)
    assert after["wrongFinal"]==after["appealErrorsAfter"]==wrong
    assert after["wrongFines"]==37*wrong and after["uncollected"]==43*wrong
    assert f.h.cash.tolist()==[140,0,37*(1-wrong),5] and f.h.harmed[1]==80
    assert f.p.illegal.tolist()==[80,0,55,0] and f.p.record.tolist()==[0,0,wrong,0]


def test_acquittal_challenged_and_restitution_never_redirected(monkeypatch):
    f,a = world()
    rolls(monkeypatch,99,0)
    step(f,a,2027,events=[Report(2027,0,11,80,1,22)])
    assert step(f,a,2028)["firstErrors"]==1
    f.h.key[1] = 1000
    r = step(f,a,2029)
    assert r["corrected"]==1 and not r["wrongCleared"]
    assert r["uncollected"]==r["restitutionDue"]==80 and r["lateFines"]==80
    assert not r["lateRestored"] and f.p.illegal[0]==80 and f.h.cash[1]==0


def test_appeal_priority_expiry_identity_check_and_fifo():
    f,a = world(courtYears=2)
    item = Charge(Report(2026,0,11,80),0,11,2027,100,4,2)
    a.appeals = [replace(item,tried=2027),replace(item,tried=2028),replace(item,tried=2029)]
    a.trials = [item,replace(item,person=19,filed=2028),replace(item,filed=2028),replace(item,filed=2029)]
    b = Hearings(a,f,2030,2500)
    assert b.spent==2500 and b.counts["trialUnavailable"]==b.counts["trialExpired"]==b.counts["appealExpired"]==1
    assert b.trials[0].filed==b.appeals[0].tried==2028
    assert a.trials[0].filed==a.appeals[0].tried==2029
    b = Hearings(a,f,2031,1500)
    assert b.spent==1500 and len(b.appeals)==1 and not b.trials
    assert Hearings(a,f,2032,5000).spent==0


def test_lapsed_appeal_never_executes_an_interim_conviction(monkeypatch):
    f,a = world(courtYears=1)
    rolls(monkeypatch,0,0)
    step(f,a,2027,events=[Report(2027,0,11,80)])
    assert step(f,a,2028)["firstConvicted"]==1
    assert step(f,a,2029,1499)["appealPending"]==1
    assert step(f,a,2030)["appealExpired"]==1
    assert not f.p.record.any() and f.h.cash[0]==140


def test_case_draws_follow_the_event_through_reordering_and_delay():
    c = Charge(Report(2027,0,11,80),0,11,2027,100,4,2)
    d = replace(c,report=Report(2028,0,11,80))
    draws = court.draws([c,d],88,"trial evidence",10**6)
    assert draws[0]!=draws[1]
    assert draws.tolist()==court.draws([d,replace(c,filed=2029)],88,"trial evidence",10**6)[::-1].tolist()


def test_all_paths_conserve_reports_and_money_and_gate_laws_on_final_results():
    run = opening(800,42)
    result = calculate(run,compile_law(BILL,run.layout),years=6,follow=1,branch=0,
                       channels=DEFAULTS["channels"],conditions=study.APPEAL,details=False)
    assert set(result["paths"])=={"base","law","voted","absent"}
    for path in result["paths"].values():
        rows = json.loads(json.dumps(path["rows"],allow_nan=False))
        assert not rows[1]["trialHeard"] and not rows[2]["appealHeard"]
        assert sum(r["appealHeard"] for r in rows[1:])>0
        for before,r in zip(rows,rows[1:]):
            assert docket_balances(before,r)
            assert warnings(before,r)==r["warnings"]
            assert not r["crimeError"] and not r["budgetError"] and not r["sectorError"]
            assert r["auditCost"]<=r["auditAvailable"]<=r["auditReserve"]
            for k in ("trialPending","appealPending","courtCost","uncollected","finalCases","corrected","introduced"):
                assert not docket_balances(before,dict(r,**{k:r[k]+1}))
            assert condition_result(dict(metric="convicted",op="gt",value=0),r)==(r["finalConvicted"],r["finalConvicted"]>0)
            if r["courtCases"]:
                bad = deepcopy(r)
                bad["courtCases"][0]["trial"] = bad["courtCases"][0]["filed"]
                assert not docket_balances(before,bad)
        total = sum(r["casesReported"] for r in rows[1:])
        assert total==sum(r["finalCases"]+sum(r[k] for k in study.CLOSED) for r in rows[1:])+sum(rows[-1][k] for k in study.STOCKS)


def test_published_replay_and_matched_appeals():
    result = study.verify(PUBLISHED)["results"]
    assert len(result)==len(study.CASES)*len(study.GROUPS)
    for group in study.GROUPS:
        reviewed = result[f"{group}.appeal"]
        assert 0<reviewed["introduced"]<reviewed["corrected"]
        assert reviewed["appealErrorsBefore"]-reviewed["corrected"]+reviewed["introduced"]==reviewed["appealErrorsAfter"]
        assert reviewed["wrongFinal"] and not result[f"{group}.identity"]["wrongFinal"]
        assert result[f"{group}.all"]["appealHeard"]>reviewed["appealHeard"]
    for name,pair in study.PAIRS.items():
        spec = validate(json.loads((PUBLISHED/f"{name}.json").read_text(encoding="utf-8")))
        a,b = spec["plans"]
        assert a["draft"]==b["draft"] and a["channels"]==b["channels"]
        assert [Conditions.parse(x["conditions"]) for x in (a,b)]==[study.CASES[k] for k in pair]
        assert sum(v!=b["conditions"][k] for k,v in a["conditions"].items())==1
