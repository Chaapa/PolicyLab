"""An office may change hands, and an announced position need never reach a vote."""
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from policylab.society.bills import EXAMPLE, analyze
from policylab.society.debate import FACTORS, balanced, ballot, compare, report, summary
from policylab.society.families import Families
from policylab.society.law import compile_law
from policylab.society.politics import Politics
from policylab.society.series import replicate, validate
from policylab.society.service import calculate, DEFAULTS
from policylab.society.settings import INITIAL
from tools import society_debate as study
from tools.society_families import opening

PUBLISHED = Path(__file__).resolve().parents[1]/"docs/review-0.37/debate"
CHANNELS = DEFAULTS["channels"]


def member(chance,draw,seat=1,cast=True):
    return dict(seat=seat,party=0,district=0,committee=False,cast=cast,yes=draw<chance,
                chance=chance,draw=draw,terms=(0.,0.,chance-.5,0.,0.))


def vote(year,people):
    return dict(year=year,people=people,rules={"cap":100},stop="Комитет",passed=False)


@pytest.mark.parametrize("old,new,why",[
    ((.4,.45),(.6,.55),"score"), ((.4,.55),(.45,.35),"draw"),
    ((.4,.45),(.6,.35),"either"), ((.3,.7),(.6,.5),"joint"),
    ((.6,.5),(.6,.6),"draw"), ((.5,.5),(.5000001,.5),"score")])
def test_probability_and_draw_swaps_at_full_precision(old,new,why):
    r = compare(vote(2026,{10:member(*old)}),vote(2028,{10:member(*new)}))
    m, = r["changes"]
    assert m["reason"]==why and r[why]==r["changed"]==1
    assert sum(m[k] for k in FACTORS)+m["clipping"]==pytest.approx(100*(new[0]-old[0]))
    assert balanced(r)
    for k in ("changed","yes","matched","toYes","entered","draw","newMembers"):
        assert not balanced(dict(r,**{k:r[k]+2}))


def test_turnover_and_unreached_positions_do_not_become_switches():
    a = vote(2026,{1:member(.2,.3),2:member(.4,.1,2),3:member(.5,.2,3,False),4:member(.2,.3,4)})
    b = vote(2028,{1:member(.6,.3,2),5:member(.1,.3,1),3:member(.1,.2,3),4:member(.6,.3,4,False)})
    r = compare(a,b)
    assert r["matched"]==r["changed"]==r["toYes"]==1
    assert r["entered"]==r["exited"]==2
    assert r["newMembers"]==r["formerMembers"]==1
    assert r["changedPositions"]==3 and r["previousYes"]==r["yes"]==1
    assert [m["person"] for m in r["changes"]]==[1,3,4]
    assert r["changes"][0]["new_seat"]==2


def test_committee_floor_and_signature_are_separate():
    chamber = SimpleNamespace(ids=[7,8,9,10],executive=[False]*3+[True],committee=[True,False,False,False],
                              house=[True,True,False,False],slot=range(4),party=[0]*4,area=[0,0,1,-1])
    decision = dict(district=[.5]*4,personal=[.5]*4,line=[0]*4,payment=[0]*4,
                    probability=[.5]*4,draw=[.4]*4,yes=[True]*4)
    for n in (1,2,3,4):
        checks = [dict(name=k) for k in ("Комитет","Палата","Сенат","Подпись губернатора")[:n]]
        calc = ballot(dict(year=2026,passed=False,checks=checks),chamber,decision,0.,{})
        assert len(calc["people"])==3 and 10 not in calc["people"]
        assert sum(m["cast"] for m in calc["people"].values())==min(n,3)
    with pytest.raises(ArithmeticError):
        ballot(dict(year=2026,checks=checks),chamber,dict(decision,yes=[False]*4),0.,{})


def test_same_year_comparison_requires_same_draw_and_same_rules():
    first = vote(2026,{1:member(.2,.4)})
    later = vote(2028,{1:member(.8,.4)})
    alt = vote(2028,{1:member(.3,.4)})
    d, = report([first,later],{2028:alt})
    assert d["tested"]==d["different"]==d["history"]["score"]==1
    assert report([first,later],{2028:vote(2028,{})})[0]["tested"]==0
    assert report([dict(first,rules={"cap":50}),later],{2028:alt})[0]["sameTerms"] is False
    for bad in (vote(2028,{1:member(.3,.41)}),dict(alt,rules={"cap":50}),dict(alt,year=2027)):
        with pytest.raises(ArithmeticError):
            report([first,later],{2028:bad})
    with pytest.raises(ArithmeticError):
        report([dict(first,passed=True),later],{2028:alt})


@pytest.fixture(scope="module")
def world():
    return opening(800,42)


def test_preview_is_pure_and_agrees_with_an_actual_first_introduction(world):
    f = Families(world,conditions=study.BASE)
    p = Politics()
    for year in (2026,2027):
        if year>2026:
            f.year(year,p.laws(year))
        p.session(f,None,year,CHANNELS,details=False)
    f.year(2028,p.laws(2028))
    other,council = deepcopy((f,p))
    bill = analyze(EXAMPLE)
    predicted = p.session(f,bill,2028,CHANNELS,preview=True)
    assert p.session(f,bill,2028,CHANNELS,preview=True)==predicted
    for field in ("tenure","mandate","opinion","affiliation"):
        assert np.array_equal(getattr(f.p,field),getattr(other.p,field))
    assert np.array_equal(f.oversight.seats,other.oversight.seats)
    assert "proposal" not in p.positions and p.last["year"]==2027
    calls = []
    council.session(other,bill,2028,CHANNELS,formal=True,observe_vote=calls.append)
    assert calls==[predicted]
    with pytest.raises(ValueError):
        p.session(f,None,2028,CHANNELS,preview=True)


def run(world,bill,years=6,conditions=INITIAL):
    return calculate(world,bill,years=years,follow=1,branch=0,
                     conditions=conditions,channels=CHANNELS,details=False)


def test_rejections_follow_real_legs_and_never_fill_the_absent_ballot(world):
    bill = analyze(EXAMPLE)
    out = run(world,bill)
    later = run(world,analyze("Установить сверку доходов и закупок 90%."))
    assert out["paths"]["absent"]["rows"]==later["paths"]["absent"]["rows"]
    assert all(not r["politics"]["formal"] and not r["politics"]["checks"]
               for r in out["paths"]["absent"]["rows"])
    dates = {r["year"]:r["politics"] for r in out["paths"]["voted"]["rows"] if r["politics"]["formal"]}
    rounds = json.loads(json.dumps(out["debate"],allow_nan=False))
    assert [d["year"] for d in rounds]==list(dates)[1:] and rounds
    for d in rounds:
        v,w = dates[d["previous"]],dates[d["year"]]
        assert not v["passed"] and d["passed"]==w["passed"]
        def cast(v):
            stages = {q["name"] for q in v["checks"]}
            return {m["person"]:m["yes"] for m in v["roster"] if m["district"]>=0 and
                    (m["committee"] or ("Палата" if m["seat"]<=world.layout.house else "Сенат") in stages)}
        a,b = cast(v),cast(w)
        r = d["repeat"]
        assert r["yes"]==sum(b.values()) and r["previousYes"]==sum(a.values())
        assert r["matched"]==len(a.keys() & b.keys())
        assert r["changed"]==sum(a[k]!=b[k] for k in a.keys() & b.keys())
        assert all(m["old_draw"]==m["new_draw"] for m in d["history"]["changes"])
    assert "changes" not in summary(rounds)[0]["repeat"]


def test_no_repeat_when_observation_ends_or_the_bill_expires(world):
    assert not run(world,analyze(EXAMPLE),1)["debate"]
    expires = dict(version=1,clauses=[dict(key="cap",value=100,start=2027,end=2027)])
    assert not run(world,compile_law(expires,world.layout),4)["debate"]
    out = run(world,analyze(EXAMPLE),6,study.BASE)
    assert out["approved"]==2028 and len(out["debate"])==1
    assert out["debate"][0]["passed"]

def test_published_vote_ledger_and_series_plans():
    data = study.verify(PUBLISHED)
    assert len(data["results"])==len(study.CASES)*len(study.GROUPS)
    for result in data["results"].values():
        assert result["returned"]+result["firstPassed"]==result["initial"]==20
        assert result["history_draw"]==result["history_joint"]==result["history_either"]==0
        assert result["different"]<=result["tested"]<=result["repeat_changed"]
    for name,pair in study.PAIRS.items():
        spec = validate(json.loads((PUBLISHED/f"{name}.json").read_text(encoding="utf-8")))
        a,b = spec["plans"]
        assert a["draft"]==b["draft"]==dict(text=EXAMPLE)
        assert [k for k,v in a["conditions"].items() if v!=b["conditions"][k]]==[name]
        assert [p["conditions"]["discipline"] for p in (a,b)]==[study.CASES[c].discipline for c in pair]
    spec.update(count=1,years=2)
    spec["config"].update(households=800,seed=42)
    row = replicate(validate(spec),42)
    assert row["debate"]["B"][0]["year"]==2028
    assert "changes" not in row["debate"]["B"][0]["history"]
    changes = study.read(PUBLISHED/"changes.csv")
    with pytest.raises(ValueError):
        study.check_changes(changes+[changes[0]])
    with pytest.raises(ValueError):
        study.check_changes([dict(changes[0],districtEffect=1000)])
