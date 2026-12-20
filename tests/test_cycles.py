"""Independent cross-checks for credit creation, founders, policy response and bank resolution."""
from dataclasses import replace
import csv
import json

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment
from policylab.state.engine import simulate
from policylab.state.horizon import Horizon
from policylab.state.markets import Random, options
from policylab.state.periods import summary_window
from policylab.state.policy import BASE
from policylab.state.production import MONETARY, settings
from policylab.state.server import Service
from tools.economy_study import DEST, paired_results


def test_local_choices_do_not_cluster_around_new_suppliers():
    # Last 20 firms are greenfield plants, adjacent in storage only. A window
    # of six consecutive ids would give about 15% of buyers no mature supplier.
    ids=np.arange(1,10001)
    zones=ids*0
    suppliers=np.r_[np.zeros(100,dtype=int),np.ones(10,dtype=int)]
    mask=np.ones(len(suppliers),dtype=bool)
    mask[0]=False
    picks=options(zones,suppliers,ids,Random(42,1),"shops",6,mask)
    assert np.all((picks>0)&(picks<100))
    assert np.all(np.diff(np.sort(picks,axis=1),axis=1)>0)
    assert np.mean((picks>=80).all(axis=1))<.001
    assert .18<np.mean(picks>=80)<.22
    assert np.array_equal(picks,options(zones,suppliers,ids,Random(42,1),"shops",6,mask))
    mask[3:]=False
    scarce=options(zones,suppliers,ids,Random(42,1),"shops",6,mask)
    assert (np.sort(scarce[:,:2],axis=1)==[1,2]).all() and (scarce[:,2:]==-1).all()
    assert (options(zones,suppliers,ids,Random(42,1),"shops",6,~np.ones_like(mask))==-1).all()


@pytest.fixture(scope="module")
def worlds():
    cfg=Experiment(1300,**MONETARY,ownership_model=1,payout=50,export_demand=70,
                   money_issue=120,startup_drive=250)
    return simulate(cfg,BASE.amend(dict(entry=20,child=250,sharing=1000)))


@pytest.mark.parametrize("side",["base","law"])
def test_double_entry(worlds,side):
    p=getattr(worlds,side)
    a=p.ledger
    f=p.firms
    h=p.households
    assert (a[["companies","households","landlords","deposits","external","treasury",
               "leave_fund","bank","issuer"]].sum(axis=1)==0).all()
    assert (a.bank_money==(a.borrowed-a.repaid).cumsum()).all()
    assert (a.bank_money==a.loans+a.defaulted.cumsum()).all()
    assert (a.bank==a.interest+a.repaid-a.borrowed).all()
    assert (a.money_created==a.bank_money+a.base_issued).all()
    assert (a.base_issued==a.issuance.cumsum()).all()
    assert (a.issuer==-a.issuance).all()
    assert (a.issuance==a.month.between(4,8)*len(worlds.residents)*12000).all()
    assert (a.treasury==a.income_tax+a.sales_tax+a.corporate_tax-a.benefits-a.credits
            -a.procurement-a.public_interest).all()
    assert np.array_equal(a.issuance,h.groupby("month").money_grant.sum())
    assert (f.loans==f.debt_open+f.borrowed-f.repaid-f.defaulted).all()
    assert (f.interest==(f.debt_open*f.charge_bp+60000)//120000).all()
    for j in range(3):
        v=lambda col:a[f"b{j}_{col}"]
        assert (v("bank_equity")==v("bank_cash")+v("loans")-v("bank_money")).all()
        assert (v("bank_money")== (v("borrowed")-v("repaid")).cumsum()).all()
        assert np.array_equal(v("loans"),f.loans.where(f.lender==j+1,0).groupby(f.month).sum())
        assert (v("bank_equity").diff().dropna()==(v("interest")-v("defaulted")).iloc[1:]).all()
    assert (a.bank_money>=0).all() and (a.bank_cash>=0).all()
    assert a.borrowed.sum()>0 and a.interest.sum()>0
    funded=f.loc[(f.borrowed>0)&(f.offers==3)]
    assert len(funded)>0
    assert (funded[["offer_0","offer_1","offer_2"]].min(axis=1)==funded.loan_bp).all()


def test_household_investment_and_income(worlds):
    a,b=worlds.base,worlds.law
    for table in ("households","ledger","firms","personal"):
        x,y=getattr(a,table),getattr(b,table)
        pd.testing.assert_frame_equal(x.loc[x.month<4],y.loc[y.month<4])
    assert b.firms.loc[b.firms.entrant & (b.firms.founder==0),"lead_home"].eq(0).all()
    for panel in [a,b]:
        h,f=panel.households,panel.firms
        initial=f.loc[f.equity_in>0]
        started=h.loc[h.startup_id>0]
        assert len(started)==len(initial)>0
        assert np.array_equal(initial.founder,started.sort_values("startup_id").id)
        assert np.array_equal(initial.id+1,started.sort_values("startup_id").startup_id)
        assert (started.startup_odds>started.startup_roll).all()
        assert np.array_equal(initial.equity_in,started.sort_values("startup_id").startup_cash)
        assert (initial[["opening_cash","opening_stock","opening_supplies","filled","produced"]]==0).all().all()
        assert (initial.inputs_bought>0).all()
        assert (f.capital==f.opening_cash+f.profit+f.equity_in+f.borrowed-f.repaid-
                f.investment-f.distribution+f.collateral).all()
        assert (f.loc[f.founder>0,"founder"]==f.loc[f.founder>0,"lead_home"]).all()
        assert (f.loc[(f.founder>0)&(f.loans>0),"distribution"]==0).all()
        assert np.array_equal(h.groupby("month").startup_cash.sum(),panel.ledger.founder_cash)
        assert (h.cash==h.opening-h.startup_cash+h.disposable+h.escrow_out-h.escrow_in-h.rent_paid
                -h.prior_fees_paid-h.bills_paid-h.shopping-h.sales_tax).all()
    w=summary_window(worlds,1,12)
    assert all(len(e["accounts"])==9 and sum(e["accounts"].values())==0 for e in w["economy"])


def test_lagged_cycle_signal(worlds):
    a=worlds.base.ledger
    assert a.cycle_ready.tolist()==[0]*5+[1]*7
    assert a.price_index.iat[0]==10000 and a.policy_bp.iat[0]==800
    for i in range(5,12):
        before=a.produced.iloc[i-5:i-2].sum()
        now=a.produced.iloc[i-2:i+1].sum()
        assert a.cycle_bp.iat[i]==round((now-before)*10000/before)
    assert (a.policy_bp.diff().dropna().abs()<=125).all()
    assert (a.price_index==np.rint(a.bundle_price/3)).all()
    assert (a.inflation_bp.iloc[1:]==(a.bundle_price.pct_change()*10000).round().iloc[1:]).all()
    fixed=simulate(replace(worlds.cfg,rate_response=0),baseline_only=True)
    b=fixed.base.ledger
    pd.testing.assert_frame_equal(a.iloc[:3],b.iloc[:3])
    assert (b.policy_bp.iloc[3:8]==800).all()
    assert a.optional.sum()!=b.optional.sum()


def test_entrepreneurs_restore_production_after_complete_shutdown():
    cfg=Experiment(500,economy_model=2,export_demand=25,import_cost=250,public_orders=0,
                   credit_supply=0,reinvest=0,shock_start=1,shock_end=12,loan_rate=36,startup_drive=0)
    run=simulate(cfg,baseline_only=True)
    first,second,third=Horizon(run).through(3)
    assert first["paths"][0]["jobs"]==first["paths"][0]["startups"]==0
    assert second["paths"][0]["startups"]>0
    assert second["paths"][0]["jobs"]>0 and third["paths"][0]["produced"]>0
    assert not any(row["paths"][0]["error"] for row in (first,second,third))


def test_optional_private_capital_and_service_isolation():
    cfg=dict(households=500,**MONETARY,export_demand=25,import_cost=250,loan_rate=22,
             shock_start=1,shock_end=12)
    service=Service()
    live=service.execute(dict(config=cfg))
    tag=live["serial"]
    args=dict(run=tag,years=2)
    a=service.extend(args)
    b=service.extend(dict(args,recapitalize=True))
    assert a==service.extend(args)
    assert b==service.extend(dict(args,recapitalize=True))
    assert a["paths"][0]["weak_banks"]==3 and a["paths"][0]["outside_equity"]==0
    assert b["paths"][0]["outside_equity"]>0 and b["paths"][0]["borrowed"]>0
    assert a["paths"][0]["error"]==b["paths"][0]["error"]==0
    assert service.extend(dict(run=tag,years=1))==service.extend(dict(run=tag,years=1,recapitalize=True))
    normal=settings(service.current.cfg)
    assert live["stress"] is None
    with pytest.raises(ValueError):
        service.extend(dict(args,recapitalize="yes"))
    for bad in (dict(money_issue=-1),dict(rate_response=201),dict(startup_drive=301)):
        with pytest.raises(ValueError):
            service.shock(dict(run=tag,controls=normal|bad))
    assert service.shock(dict(run=tag,controls=normal))["same"]==500


def test_saved_experiments_match():
    root=DEST.with_name("cycles")
    with (root/"stress_seeds.csv").open(encoding="utf-8") as file:
        rows=[{k:v if k=="scenario" else float(v) if k.endswith("_usd") else int(v)
               for k,v in x.items()} for x in csv.DictReader(file)]
    assert len(rows)==160 and all(x["max_error"]==0 for x in rows)
    calculated=paired_results(rows,True)
    assert calculated==json.loads((root/"stress_effects.json").read_text(encoding="utf-8"))
    assert calculated["effects"]["Money issue"]["december_index_bp"]["low"]>0
    assert calculated["additional"]["Startup push"]["new_firms"]["low"]>0
