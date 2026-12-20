"""Reconcile firm books, customer payments, policy branches and paired experiments."""
from dataclasses import asdict, replace
import csv
import json

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.horizon import Horizon
from policylab.state.industry import NORMAL, allocate
from policylab.state.periods import summary_window
from policylab.state.policy import BASE
from policylab.state.production import ECONOMY, EXPERIMENTS, production_summary, settings
from policylab.state.server import Service, extras
from tools.economy_study import DEST, paired_results


@pytest.fixture(scope="module")
def panels():
    return simulate(Experiment(500, **ECONOMY, ownership_model=1, payout=50),
                    BASE.amend(dict(entry=30, dividend=500, sharing=2000, business=600)))


def test_partial_orders():
    w = np.array([4,3,0,4])
    priority = np.array([4,2,1,3])
    for n in range(12):
        out = allocate(n,w,priority)
        assert out.sum()==n and np.all(out<=w) and np.all(out>=0)
        assert np.all(np.abs(out-n*w/11)<1)
    with pytest.raises(ArithmeticError):
        allocate(12,w,priority)


@pytest.mark.parametrize("side", ["base", "law"])
def test_physical_and_cash_accounts(panels,side):
    panel = getattr(panels,side)
    f,h,led = panel.firms,panel.households,panel.ledger
    assert set(f.sector)=={0,1,2}
    assert (f.produced<=5*f.opening_supplies).all()
    assert (f.opening_supplies+f.inputs_bought==f.supplies_used+f.supplies+f.lost_inputs).all()
    shipments=f.retail_units+f.home_units+f.intermediate_units+f.public_units+f.export_units
    assert (f.opening_stock+f.produced==shipments+f.stock+f.scrap).all()
    assert (f.retail_units==3*f.transactions).all()
    assert (f.quote.between(7000,16000)).all()
    assert (f.quote*(shipments-f.retail_units)==f.wholesale).all()
    for k in range(3):
        pd.testing.assert_series_equal(f[f.sector==k].groupby("month").intermediate.sum(),
            f[f.sector==(k+1)%3].groupby("month").input_local.sum(),check_names=False)
    assert (f.debt_open+f.borrowed-f.repaid-f.defaulted==f.loans).all()
    assert (f.opening_cash+f.profit+f.borrowed-f.repaid-f.investment-f.distribution+f.collateral==f.capital).all()
    assert (f.profit==f.revenue+f.wholesale+f.subsidy-f.payroll-f.contribution-f.inputs-f.fixed
            -f.interest-f.corporate_tax-f.shared).all()
    assert (f[["capital","loans","stock","supplies","machines"]]>=0).all().all()
    assert (f.loc[f.closed,["loans","stock","supplies","machines"]]==0).all().all()
    for start,end in (("opening_stock","stock"),("opening_supplies","supplies"),
                      ("opening_cash","capital"),("debt_open","loans")):
        prev=f.groupby("id")[end].shift()
        assert (f[start][prev.notna()]==prev.dropna()).all()
    assert np.array_equal(h.groupby("month").bundle_paid.sum(),led.local_sales+led.imported_final)
    assert (led.bundles==led.local_sales+led.imported_final).all()
    assert (led.trade_balance==led.exports-led.imported-led.imported_final-led.investment).all()
    assert (led.bank_cash>=0).all() and (led.bank_cash+led.loans==led.bank_equity).all()
    assert (led.bank==led.interest+led.repaid-led.borrowed).all()
    assert (led.bank_equity.diff().dropna()==(led.interest-led.defaulted).iloc[1:]).all()
    assert (led.treasury.cumsum()==led.public_cash-led.public_debt).all()
    assert (led.public_interest==(led.public_debt.shift(fill_value=0)*4+600)//1200).all()
    assert (led.treasury==led.income_tax+led.sales_tax+led.corporate_tax-led.benefits-led.credits
            -led.procurement-led.public_interest).all()
    assert (led[["companies","households","landlords","deposits","external","treasury",
                 "leave_fund","bank"]].sum(axis=1)==0).all()
    assert led.owner_pay.sum()>0 and led.investment.sum()>0


def test_policy_branch_and_windows(panels):
    a,b=panels.base,panels.law
    for name in ("ledger","households","personal","firms"):
        x,y=getattr(a,name),getattr(b,name)
        pd.testing.assert_frame_equal(x[x.month<4],y[y.month<4])
    entrants=b.firms[b.firms.entrant]
    assert entrants.month.min()==4 and (entrants[entrants.month==4].debt_open==0).all()
    assert b.ledger.profit_pay.sum()>0 and b.ledger.public_interest.sum()>0
    data=summary_window(panels,4,8)
    for panel,view in zip((a,b),data["economy"]):
        assert view["production"]==panel.ledger.value_added.iloc[3:8].sum()
        assert "bank" in view["accounts"] and sum(view["accounts"].values())==0
    saved=production_summary(panels)
    assert len(saved["paths"][0]["sectors"])==36
    assert len(saved["paths"][1]["companies"])==b.firms.id.nunique()
    json.dumps(saved,allow_nan=False)


def test_preview_isolated_and_repeatable():
    app=Service()
    live=app.execute(dict(config=dict(households=500,**ECONOMY),changes=dict(child=200)))
    source=app.current
    snapshot=source.law.ledger.copy()
    normal=settings(source.cfg)
    arg=dict(run=live["serial"],controls=normal)
    ref=app.shock(arg)
    assert ref["same"]==500 and ref["ledger"]==source.base.ledger.to_dict("records")
    payload=dict(arg,controls={**normal,**EXPERIMENTS["Export slump"]})
    test=app.shock(payload)
    assert test==app.shock(payload)
    assert test["ledger"][:3]==ref["ledger"][:3] and test["ledger"][7]["jobs"]<ref["ledger"][7]["jobs"]
    assert test["gained"]+test["lost"]+test["same"]==500 and test["same"]<500
    assert app.current is source and live["stress"] is None
    pd.testing.assert_frame_equal(source.law.ledger,snapshot)
    for change in (dict(run=-1),dict(controls={}),dict(controls={**normal,"shock_start":10}),
                   dict(controls={**normal,"loan_rate":37}),dict(controls={**normal,"households":999})):
        with pytest.raises(ValueError):
            app.shock({**arg,**change})


@pytest.mark.parametrize("credit", [0,100])
def test_deep_contraction_and_recovery(credit):
    cfg=Experiment(500,economy_model=1,export_demand=25,import_cost=250,public_orders=0,
                   credit_supply=credit,reinvest=0,shock_start=1,shock_end=12,loan_rate=36)
    run=simulate(cfg,baseline_only=True)
    led=run.base.ledger
    assert led.investment.sum()==led.procurement.sum()==0
    assert (led.borrowed.sum()>0)==bool(credit)
    assert led.closed.iat[-1]>0 and led.collateral.sum()>0
    if credit:
        assert led.defaulted.sum()>0
    horizon=Horizon(run)
    rows=horizon.through(5)
    assert horizon.worlds[0].industry.controls==NORMAL
    assert all(r["paths"][0]["error"]==0 and r["paths"][0]==r["paths"][1] for r in rows)
    assert rows[0]["paths"][0]["loans"]==led.loans.iat[-1]
    if credit:
        assert 0<led.closed.iat[-1]<run.base.firms.id.nunique()
        assert rows[1]["paths"][0]["procurement"]>0
        assert rows[1]["paths"][0]["jobs"]>rows[0]["paths"][0]["jobs"]
    else:
        # With no surviving suppliers, restoring the budget cannot buy local output.
        assert led.closed.iat[-1]==run.base.firms.id.nunique()
        assert all(row["paths"][0][k]==0 for row in rows[1:]
                   for k in ("produced","procurement","jobs","loans","stock"))
    assert rows[-1]["paths"][0]["closed"]>=led.closed.iat[-1]


def test_study_scope_and_recompute():
    with (DEST/"stress_seeds.csv").open(encoding="utf-8") as file:
        rows=[{k:v if k=="scenario" else float(v) if k.endswith("_usd") else int(v)
               for k,v in x.items()} for x in csv.DictReader(file)]
    result=paired_results(rows)
    assert result==json.loads((DEST/"stress_effects.json").read_text(encoding="utf-8"))
    data=dict(config=asdict(Experiment(**ECONOMY)),policy=asdict(BASE))
    assert extras(data)["stress"]==result
    data["config"]["export_demand"]=90
    assert extras(data)["stress"] is None
    assert result["effects"]["Export slump"]["august_jobs"]["high"]<0
    assert result["additional"]["Public orders"]["august_jobs"]["low"]>0
    assert result["additional"]["Public orders"]["state_balance_usd"]["high"]<0
