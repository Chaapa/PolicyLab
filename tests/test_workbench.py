import json
from pathlib import Path

import numpy as np
import pytest

from policylab.state import desk, news
from policylab.state.agents import Experiment
from policylab.state.analysis import trace
from policylab.state.engine import simulate
from policylab.state.periods import summary_window
from policylab.state.policy import BASE
from policylab.state.programs import compile_rules
from policylab.state.server import Service, schema


def test_free_text_and_document():
    d=desk.prepare(dict(text="Выплачивать 180 на ребёнка при доходе семьи ниже 4500\n"
                             "Minimum wage $19.50\ncompany = 75 * jobs if staff < 10 else 0",
                        start=7,interpret=True))
    assert d["ready"] and d["changes"]=={"wage":1950}
    assert d["program"].splitlines()[0]=="child = 180 if income < 4500 else 0"
    assert "July 1, 2026" in d["document"] and "No legal effect" in d["document"]
    assert "Art. XVIII" in d["document"] and "SECTION 3." in d["document"]
    assert not d["tax"]
    failed=desk.prepare(dict(text="minimum wage $20 and fund hospitals",interpret=True))
    assert not failed["ready"] and failed["rejected"] and "fund hospitals" in failed["document"]
    assert not desk.prepare(dict(text="child $180 only if employed",interpret=True))["ready"]
    assert not desk.prepare(dict(text="income tax 4%\nincome tax 8%",interpret=True))["ready"]
    assert desk.prepare(dict(program="levy = max(0, income - 4000) * 0.02"))["tax"]
    assert desk.prepare(dict(changes={"income":520}))["tax"]


@pytest.mark.parametrize("source",[
    "child = open('anything')","child = income.real","child = wage","worker = 1 / 0",
    "child = 10\nchild = 5","worker = wages / income","company = __import__('os')",
    "levy = -5","senior = 2 ** 90","resident = 1000001","child = 1 # comment",
    "foo = 2","worker = 3; return 43","child = [1]","company = income",
    "child = "+("1+"*80)+"0"
])
def test_bad_language(source):
    with pytest.raises(ValueError):
        compile_rules(source)


def test_paired_ledger_and_targets():
    cfg=Experiment(households=320,start=7)
    program=("child = 180 if income < 4500 else 0\n"
             "resident = 0.05\nsenior = 75\nworker = 90 if month == 7 else 0\n"
             "levy = max(0, income - 3500) * 0.01\ncompany = 200 if staff < 12 else 0")
    paired=simulate(cfg, BASE.amend(dict(child=80)),program=program)
    assert paired.law.ledger.residual.abs().sum()==0
    assert paired.law.ledger.credits.sum()>0
    assert paired.law.ledger.worker_outlay.sum()==paired.law.ledger.iloc[6].jobs*9000
    assert paired.law.households.extra_levy.sum()>0
    assert trace(paired,2)["paths"][1][0]["extra_worker"]==0
    json.dumps(trace(paired,2),allow_nan=False)
    for lo,hi in [(1,6),(7,7),(3,10),(7,12),(1,12)]:
        w=summary_window(paired,lo,hi)
        s=w["all"]["stats"]
        assert s["benefits"]["b"]==paired.law.ledger.iloc[lo-1:hi].benefits.sum()
        for k,r in w["movement"].items():
            assert sum(r["parts"].values())==r["total"]
            assert r["n"]==s["margin"][dict(wonLarge="largeWin",lostLarge="largeLoss").get(k,k)]
        if hi<7:
            assert s["margin"]["won"]==s["margin"]["lost"]==0
    with pytest.raises(ValueError):
        simulate(cfg,program="resident = income + 1500000")
    with pytest.raises(ValueError):
        simulate(cfg,baseline_only=True,program="worker = 5")


def test_hiring_branches_and_service():
    values=[]
    for mode in range(3):
        cfg=Experiment(households=220,hiring_model=mode)
        r=simulate(cfg)
        assert np.array_equal(r.base.households.job,r.law.households.job)
        values.append(r.base.households.job.to_numpy())
    assert all(not np.array_equal(values[i],values[j]) for i in range(3) for j in range(i))
    service=Service()
    result=service.execute(dict(config={"households":150},program="resident = 25"))
    assert result["result"]["program"]=="resident = 25"
    assert "uncertainty" not in result
    assert result["window"]["all"]["stats"]["benefits"]["meanB"]==22500
    with pytest.raises(ValueError):
        service.execute(dict(config={"hiring_model":10}))
    with pytest.raises(ValueError):
        service.execute(dict(program="invalid"))
    assert service.serial==1


def test_llm_output_is_validated(monkeypatch):
    def local(endpoint,args=None,timeout=None):
        if endpoint=="/api/tags":
            return dict(models=[{"name":"demo"},{"name":"demo-cloud"},{"name":"r","remote_host":"cloud"}])
        assert endpoint=="/api/chat" and args["model"]=="demo"
        if args.get("format")=="json":
            return {"message":{"content":json.dumps({"changes":{"wage":99342}})}}
        return {"message":{"content":"For counsel"}}
    monkeypatch.setattr(desk,"ollama",local)
    assert desk.model_names()==["demo"]
    with pytest.raises(ValueError):
        desk.prepare(dict(text="proposal",model="demo",interpret=True))
    assert desk.consult("demo","court","draft")=="For counsel"
    with pytest.raises(ValueError):
        desk.consult("other","analysis","question")


def test_news_and_offline_cache(monkeypatch):
    feed=b"""<rss><channel><item><title>A &amp; B</title><link>https://coloradosun.com/story/</link>
    <pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item>
    <item><title>Invalid link</title><link>https://example.org/</link>
    <pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""
    records=news.parse_feed("The Colorado Sun",feed)
    assert len(records)==1 and records[0]["title"]=="A & B"
    with pytest.raises(ValueError):
        news.parse_feed("The Colorado Sun",b"<!DOCTYPE test>"+feed)
    monkeypatch.setattr(news,"_cache",{})
    monkeypatch.setattr(news,"_last",None)
    monkeypatch.setattr(news,"fetch",lambda src: records)
    assert len(news.headlines()["items"])==1
    monkeypatch.setattr(news,"fetch",lambda src: None)
    monkeypatch.setattr(news,"_last",None)
    stale=news.headlines()
    assert stale["items"]==records and all(f["stale"] for f in stale["feeds"])


def test_history_reconciles():
    rows=schema()["history"]["bills"]
    assert len(rows)==len(set(r["id"] for r in rows))==657
    assert sum(r["status"]=="law" for r in rows)==476
    assert sum(r["status"]=="veto" for r in rows)==11
    assert all(r["topics"] for r in rows)
