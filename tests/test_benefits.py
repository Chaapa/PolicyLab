"""Paired money, decisions, ownership assumptions and time-separated rent checks."""
from dataclasses import replace
import json

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment, create
from policylab.state.analysis import trace
from policylab.state.beneficiaries import MONEY, fifth
from policylab.state.desk import prepare
from policylab.state.engine import simulate
from policylab.state.history import FILE, build
from policylab.state.periods import summary_window
from policylab.state.policy import BASE
from policylab.state.server import Service


@pytest.fixture(scope="module")
def result():
    return simulate(Experiment(830, start=6, behavior_model=1, ownership_model=1, payout=50),
                    BASE.amend(dict(sharing=2000, entry=15, wage=1920, child=51)))


@pytest.mark.parametrize("mode", [0,1,2])
def test_ownership_draws_are_matched_and_complete(mode):
    cfg = Experiment(600, ownership_model=mode)
    a, b = create(cfg), create(cfg)
    assert np.array_equal(a.register.lead,b.register.lead)
    assert np.all(a.register.lead!=a.register.second)
    assert a.h.company_count.sum()==2*len(a.f.id)
    assert a.h.rental_units.sum()==a.l.units.sum()
    if mode==2:
        excluded=np.argsort(-a.h.cash,kind="stable")[60:]
        assert not a.h.company_count[excluded].any()
        assert not a.h.rental_count[excluded].any()
    # Losses must be allocated as exactly as gains, including residual cents.
    odd = a.f.id * 111 - 127
    assert a.register.firms(odd).sum()==odd.sum()
    assert np.array_equal(a.register.firms(-odd),-a.register.firms(odd))


def test_ownership_without_payments_leaves_markets_unchanged():
    cfg=Experiment(460)
    a=simulate(cfg, baseline_only=True)
    b=simulate(replace(cfg,ownership_model=2),baseline_only=True)
    assert not a.base.ledger.owner_pay.any()
    pd.testing.assert_frame_equal(a.base.ledger,b.base.ledger)
    assert not a.people.company_count.equals(b.people.company_count)


def test_distribution_reconciles_every_month(result):
    for panel in [result.base,result.law]:
        h,f,l,ledger=panel.households,panel.firms,panel.landlords,panel.ledger
        assert ledger.residual.eq(0).all() and ledger.household_error.eq(0).all()
        assert f.lead_home.eq(0).equals(f.entrant) and f.partner_home.eq(0).equals(f.entrant)
        assert not f.loc[f.entrant,"distribution"].any()
        assert (f.taxable_profit-f.corporate_tax==f.profit+f.shared).all()
        assert (h.wages+h.other_income+h.benefits-h.tax-h.emp_fee+h.owner_pay+h.profit_pay==h.disposable).all()
        assert (h.loc[~h.employed,"profit_pay"]==0).all()
        for m in range(1,13):
            homes=h[h.month==m]
            firms=f[f.month==m]
            operators=l[l.month==m]
            assert homes.company_result.sum()==firms.loc[~firms.entrant,"profit"].sum()
            assert homes.rental_result.sum()==operators.profit.sum()
            assert homes.owner_pay.sum()==firms.distribution.sum()+operators.distribution.sum()
            assert homes.profit_pay.sum()==firms.shared.sum()
            assert homes.company_capital.sum()==firms.loc[~firms.entrant,"capital"].clip(lower=0).sum()
            if m>1:
                assert homes.opening.tolist()==h.loc[h.month==m-1,"cash"].tolist()
        assert np.allclose(l.groupby("id").balance.diff().fillna(l.balance),l.profit-l.distribution)
        assert np.allclose(f.groupby("id").capital.diff().fillna(0),
                           (f.profit-f.distribution).where(f.groupby("id").cumcount()>0,0))
    assert result.law.ledger.profit_pay.sum()>0
    assert result.law.ledger.owner_pay.sum()>0
    assert not result.base.ledger.profit_pay.any()
    assert not result.law.ledger.loc[result.law.ledger.month<6,"profit_pay"].any()


def test_household_windows_are_disjoint_and_can_be_reconciled(result):
    before=summary_window(result,1,5)["beneficiaries"]
    assert before["total"]["won"]==before["total"]["lost"]==0
    for lo,hi in [(1,12),(6,9),(12,12)]:
        w=summary_window(result,lo,hi)
        b=w["beneficiaries"]
        json.dumps(w,allow_nan=False)
        for groups in b["groups"].values():
            assert sum(g["homes"] for g in groups)==len(result.people)
            assert sum(g["residents"] for g in groups)==len(result.residents)
            assert sum(g["won"] for g in groups)==b["total"]["won"]
            for i in [0,1]:
                total=b["total"]["paths"][i]
                for k in (*MONEY,"short","positive","retained"):
                    assert sum(g["paths"][i][k] for g in groups)==total[k]
                assert total["company_result"]+total["rental_result"]==total["retained"]+total["owner_pay"]
                assert w["components"]["margin"][i]==total["margin"]
                for g in groups:
                    p=g["paths"][i]
                    assert p["margin"]==p["wages"]+p["profit_pay"]+p["owner_pay"]+p["other_income"]+p["benefits"]-p["taxes"]-p["housing"]-p["needs"]


def test_decisions_only_use_completed_months(result):
    h=result.law.households
    assert not h.loc[h.month==1,["months_at_job","months_short","months_seeking"]].to_numpy().any()
    assert h.months_short.gt(0).any()
    assert h.price_priority.eq((h.months_short*25).clip(upper=75)).all()
    prev=h.groupby("id").missed.shift(1,fill_value=False)
    assert h.months_short.gt(0).eq(prev).all()
    assert h.months_at_job.gt(0).eq(h.groupby("id").employed.shift(1,fill_value=False)).all()
    first=h[h.month==6]
    for k in ("months_seeking","months_short","reservation","months_at_job","continuity"):
        assert first[k].equals(result.base.households.loc[result.base.households.month==6,k])
    assert h.months_seeking.max()>0
    assert h.reservation.ne(h.groupby("id").reservation.transform("first")).any()


def test_group_purchasing_power_and_security_reconcile(result):
    lo, hi = 7, 11
    data = summary_window(result, lo, hi)["beneficiaries"]
    for i, panel in enumerate((result.base, result.law)):
        total = data["total"]["paths"][i]
        reference = np.mean([r["real"] for r in result.indicators[i][lo-1:hi]])
        assert total["purchasing_monthly"] == pytest.approx(reference)
        assert total["transfers_monthly"] == pytest.approx(
            panel.ledger.benefits.iloc[lo-1:hi].mean() / len(result.residents))
        for groups in data["groups"].values():
            for key in ("income_share_pct", "funds_share_pct"):
                assert sum(g["paths"][i][key] for g in groups) == pytest.approx(100)
            for key in ("purchasing_monthly", "transfers_monthly"):
                s = sum(g["residents"] * g["paths"][i][key] for g in groups)
                assert s / len(result.residents) == pytest.approx(total[key])
            for g in groups:
                v = g["paths"][i]
                income = sum(v[k] for k in ("wages","other_income","benefits","owner_pay","profit_pay"))
                assert v["tax_burden_pct"] * income == pytest.approx(100 * v["taxes"])
                assert 0 <= v["moved_up_pct"]+v["moved_down_pct"] <= 100.00001
                assert v["secure_pct"] == pytest.approx(100 * (1 - v["short"]/g["homes"]))


def test_mobility_uses_fixed_january_origin_and_keeps_ties(result):
    assert fifth(pd.Series([0,0,0,0,1,2,3,4,5,6])).tolist() == [2,2,2,2,3,3,4,4,5,5]
    march = summary_window(result, 1, 3)["beneficiaries"]
    assert march["total"]["paths"][0] == march["total"]["paths"][1]
    one = summary_window(result, 10, 10)["beneficiaries"]
    many = summary_window(result, 4, 10)["beneficiaries"]
    for i in [0,1]:
        for name in ("moved_up_pct", "moved_down_pct", "funds_share_pct"):
            assert [g["paths"][i][name] for g in one["groups"]["roles"]] == [
                g["paths"][i][name] for g in many["groups"]["roles"]]


def test_group_prices_missing_in_one_month_remain_unknown(result):
    frame = result.law.households.copy()
    frame.loc[frame.month == 11, "shop"] = -1
    modified = replace(result, law=replace(result.law, households=frame))
    sample = summary_window(modified, 10, 12)["beneficiaries"]
    for g in sample["groups"]["roles"]:
        assert g["paths"][0]["purchasing_monthly"] > 0
        assert g["paths"][1]["purchasing_monthly"] is None
    json.dumps(sample, allow_nan=False)


def test_journal_positions_match_register(result):
    p=result.people.loc[result.people.company_count>0].iloc[0]
    entry=trace(result,int(p.id))
    assert len(entry["positions"])==p.company_count+p.rental_count
    assert sum(x.get("units",0) for x in entry["positions"])==p.rental_units
    assert "owner_pay" in entry["paths"][1][7]
    json.dumps(entry,allow_nan=False)


@pytest.mark.parametrize("text",["Worker profit sharing 20%","Distribute 20% of positive after-tax profit to employees",
                                "Выплачивать сотрудникам 20% прибыли"])
def test_worker_sharing_draft(text):
    proposal=prepare(dict(text=text,interpret=True))
    assert proposal["ready"] and proposal["changes"]=={"sharing":2000}
    assert "20%" in proposal["document"]


@pytest.mark.parametrize("text",["Worker profit sharing $30","Worker profit sharing 120%",
                                 "Worker profit sharing 12% of gross revenue", "Worker profit sharing 10% if wages < 2000"])
def test_reject_ambiguous_profit_rules(text):
    assert not prepare(dict(text=text,interpret=True))["ready"]


def test_full_sharing_in_last_month_preserves_opening_and_counts():
    run=simulate(Experiment(400,start=12,payout=100),BASE.amend({"sharing":10000}))
    firms=run.law.firms.query("month==12 and filled>0")
    assert firms.shared.sum()>0
    assert (firms.profit<firms.filled).all()
    assert run.law.ledger.iloc[-1].residual==0
    assert run.law.ledger.iloc[-1].owner_pay<=run.base.ledger.iloc[-1].owner_pay
    assert run.base.households.opening.equals(run.law.households.opening)


def test_validation_and_server():
    for key,v in [("payout",-1),("payout",101),("payout",0.5),("behavior_model",2),("ownership_model",3)]:
        with pytest.raises(ValueError):
            Experiment(**{key:v})
    s=Service()
    r=s.execute(dict(config=dict(households=320,payout=25,behavior_model=1),changes=dict(sharing=2000)))
    b=r["window"]["beneficiaries"]
    assert b["total"]["paths"][1]["profit_pay"]>0
    assert b["total"]["paths"][0]["profit_pay"]==0
    assert s.schema["rentHistory"]["rows"][0]["end"]==2023


def test_history_is_reproducible():
    frozen=json.loads(FILE.read_text(encoding="utf-8"))
    rebuilt=build()
    assert [s["year"] for s in rebuilt["sources"]]==[2022,2023,2024]
    assert [s["sha256"] for s in rebuilt["sources"]]==[s["sha256"] for s in frozen["sources"]]
    for i,r in enumerate(rebuilt["rows"]):
        assert r["prediction"]==pytest.approx(frozen["rows"][i]["prediction"],abs=.01)
        assert r["minimum"]<=r["prediction"]<=r["maximum"]
        assert r["error"]==pytest.approx(r["prediction"]-rebuilt["sources"][i+1]["mean"])
    assert rebuilt["mae"]==pytest.approx(np.mean([abs(r["error"]) for r in rebuilt["rows"]]))
