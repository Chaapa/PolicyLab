"""Independent replays, paired cohorts, interruption recovery and historical holdout."""
from copy import deepcopy
import json
import threading
import time

import pytest

from policylab.society.replications import Series
from policylab.society.series import COHORTS, design, fingerprint, replicate, validate
from policylab.society.service import experiment, SAVED
from policylab.state.engine import simulate, Experiment
from policylab.state.policy import BASE
from policylab.state.production import MONETARY
from tools import society_history as history, society_repeats as repeats

A=dict(draft=dict(text="Pay $120 per child"))
B=dict(draft=dict(law=dict(version=1,clauses=[dict(key="cap",value=10,phase=2)])))


@pytest.fixture(scope="module")
def origin():
    return simulate(Experiment(500,42,start=1,**MONETARY),baseline_only=True)


@pytest.fixture(scope="module")
def comparison(origin):
    return design(origin,dict(plans=[A,B],mode="laws",count=3,years=2))


@pytest.mark.parametrize("changes",[
    dict(count=0),dict(count=True),dict(count=101),dict(years=51),dict(seed=-1),
    dict(size=15001),dict(seed=2**53-1,count=2),dict(branch=1),dict(follow=501),
    dict(mode="laws"),dict(mode="assumptions",plans=[A,B]),
    dict(mode="laws",plans=[A,dict(B,conditions=dict(divorce=31))]),
    dict(plans=[dict(A,channels={"lobby":True})]),dict(plans=[dict(draft=dict(text="Unknown rule"))])
])
def test_bad_options(origin,changes):
    with pytest.raises(ValueError):
        design(origin,dict({"plans":[A]},**changes))


def test_full_spec_required_for_replay(comparison):
    assert validate(json.loads(json.dumps(comparison)))==comparison
    assert fingerprint(comparison)==fingerprint(dict(reversed(list(comparison.items()))))
    for k,v in (("model","old"),("config",{}),("region","XX"),("version",False)):
        with pytest.raises(ValueError):
            validate(dict(comparison,**{k:v}))


def test_same_baseline_and_exact_reconciliation_with_editor(origin,comparison):
    steps=[]
    panel=replicate(comparison,42,lambda i,n:steps.append((i,n)))
    assert steps[-1]==(len(steps),len(steps))
    assert panel["checks"]>=11*2*4*2
    assert all(not value for r in panel["panels"]["BA.absent"] for value in r["delta"].values())
    baseline=experiment(origin,dict(**A["draft"],years=2))
    other=experiment(origin,dict(**B["draft"],years=2))
    for i,r in enumerate(panel["panels"]["BA.law"]):
        for k in ("owners","budget","stressed","debt","plantsOpen","population"):
            x=other["paths"]["law"]["rows"][i].get(k)
            y=baseline["paths"]["law"]["rows"][i].get(k)
            assert r["delta"][k]==(None if x is None or y is None else x-y)
        assert all(r["matched"][k]<=panel["groups"][k] for k in COHORTS)
    assert replicate(comparison,42)==panel
    with pytest.raises(ValueError):
        replicate(comparison,47)


def test_same_draft_sensitivity_and_gaps(origin):
    spec=design(origin,dict(mode="assumptions",plans=[A,dict(A,conditions=dict(arrivals=0,exits=30))],years=1))
    row=replicate(spec,42)
    assert row["panels"]["BA.absent"][1]["delta"]["population"]<0
    assert row["panels"]["BA.absent"][0]["delta"]["rentMean"] is None
    identical=design(origin,dict(mode="laws",plans=[B,B],years=1))
    row=replicate(identical,42)
    for k in ("BA.law","BA.base","BA.voted","BA.absent"):
        assert not any(row["panels"][k][1]["delta"].values())


def test_initial_2026_branch_preserved():
    run=simulate(Experiment(350,57,start=3,**MONETARY),BASE.amend({"income":575}))
    for branch in (0,1):
        explicit=experiment(run,dict(**A["draft"],years=1,branch=branch))
        spec=design(run,dict(plans=[A],years=1,branch=branch))
        assert spec["policy"]["income"]==(575 if branch else BASE.income)
        r=replicate(spec,57)
        assert r["panels"]["A.implementation"][1]["delta"]["budget"]==explicit["comparisons"]["implementation"]["rows"][1]["delta"]["budget"]


def test_family_receipts_and_same_household(origin,comparison):
    sample=replicate(comparison,42)["panels"]["BA.law"][1]
    focus=sample["examples"]["tenants"]
    detail=replicate(comparison,42,detail="BA.law",focus=focus)
    assert detail["focus"]==focus and "tenants" in detail["groups"]
    assert detail["years"][0]["delta"]==0 and detail["years"][1]["delta"]
    for row in detail["years"]:
        if row["left"] and row["right"]:
            assert row["delta"]==row["left"]["wealth"]-row["right"]["wealth"]
        if row["year"]>2026:
            for side in ("left","right"):
                d=row[side]
                if d:
                    assert 0<=d["borrowed"]<=d["purchase"]
                    assert d["rent"]>=0 and d["principal"]>=0
    for focus in (0,501):
        with pytest.raises(ValueError):
            replicate(comparison,42,detail="BA.law",focus=focus)


def await_stop(service,key):
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        state=service.status(key)
        if state["status"] not in ("running","pausing"):
            return state
        time.sleep(.01)
    raise AssertionError("series worker did not stop")


def test_atomic_checkpoint_and_restart(tmp_path,comparison):
    waiting,go=threading.Event(),threading.Event()
    calls=[]
    def stub(spec,seed,progress):
        calls.append(seed)
        if seed==43 and calls.count(43)==1:
            waiting.set()
            assert go.wait(timeout=10)
        progress(1,2)
        return dict(seed=seed)
    jobs=Series(tmp_path,stub)
    key=jobs.start(comparison)["id"]
    assert waiting.wait(timeout=10)
    assert jobs.start(comparison)["id"]==key
    with pytest.raises(ValueError):
        jobs.start(dict(comparison,count=4))
    assert jobs.request(dict(action="pause",id=key))["status"]=="pausing"
    go.set()
    state=await_stop(jobs,key)
    assert state["done"]==1 and state["status"]=="paused"
    resumed=Series(tmp_path,stub)
    assert resumed.catalog()["entries"][0]["id"]==key
    assert resumed.status(key)["done"]==1
    assert resumed.request(dict(action="result",id=key))["rows"]==[dict(seed=42)]
    resumed.request(dict(action="resume",id=key))
    assert await_stop(resumed,key)["status"]=="complete"
    assert resumed.request(dict(action="import",spec=comparison))["done"]==3
    assert calls==[42,43,43,44]
    assert not list(tmp_path.rglob("*.tmp"))
    with pytest.raises(ValueError):
        resumed.request(dict(action="status",id="../"))
    path=tmp_path/key/"43.json"
    changed=json.loads(path.read_text())
    changed["result"]["bad"]=1
    path.write_text(json.dumps(changed))
    with pytest.raises(ValueError):
        resumed.request(dict(action="result",id=key))


def test_failed_job_restarts_at_last_good_seed(tmp_path,comparison):
    def fail(spec,seed,progress):
        if seed==43:
            raise ArithmeticError("unmatched")
        return {"seed":seed}
    jobs=Series(tmp_path,fail)
    key=jobs.start(comparison)["id"]
    report=await_stop(jobs,key)
    assert report["error"]=="unmatched" and report["done"]==1
    assert not (tmp_path/key/"43.json").exists()


def test_history_uses_separate_years_and_no_gap_trend():
    history.verify()
    repeats.verify()
    report=json.loads((SAVED/"validation.json").read_text(encoding="utf-8"))
    rows=report["rows"]
    assert len(rows)==54
    assert {r["year"] for r in rows if r["split"]=="control"}=={2017,2018,2019}
    assert {r["year"] for r in rows if r["trend"] is None}=={2014,2022}
    assert not any(r["year"] in (2020,2021) for r in rows)
    panel=deepcopy(report["panel"])
    for r in panel:
        if r["year"]>2016:
            for v in r["values"].values():
                v.update(numerator=0,share=0.)
    _,changed=history.transitions(panel,report["changes"])
    for k in history.FIELDS:
        assert changed[k]["factor"]==report["summary"][k]["factor"]
        assert changed[k]["fit"]==report["summary"][k]["fit"]
        assert report["summary"][k]["control"]["count"]==3
    assert all(report["summary"][k]["control"]["model"]>report["summary"][k]["control"]["flat"]
               for k in ("rentBurden","employment"))
