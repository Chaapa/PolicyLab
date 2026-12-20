"""Paired, fixed-cohort stress paths. Each request advances at most one year."""
from copy import deepcopy

import numpy as np

from .engine import settle
from .policy import BASE
from .programs import compile_rules

FLOWS = ("startups","closures","issuance","borrowed","repaid","founder_cash","founder_pay")
STOCKS = ("price_index","policy_bp","bank_money","base_issued","money_created","surviving_startups")
MONTHLY = ("month","jobs","produced","price_index","policy_bp","bank_money","cycle_bp",
           "cycle_ready","startups","closures","loans","issuance","money_created")


def year_totals(margin, last, balances, treasury, closed, short, jobs, payments, errors):
    return dict(mean=float(margin.mean()), median=float(np.median(margin)),
                debt=int(last.debt.sum()), above=int((margin>0).sum()),
                funds=int(last.equity.sum()), capital=int(balances),
                treasury=int(treasury), closed=int(closed), short=int(short.sum()),
                jobs=int(jobs), profit_pay=int(payments), error=int(errors))


def opening(panel, n):
    frame=panel.households
    ledger=panel.ledger
    margin=frame.margin.to_numpy().reshape(12,n).sum(axis=0)
    short=frame.missed.to_numpy().reshape(12,n).any(axis=0)
    totals=year_totals(margin,frame[frame.month==12],
                       panel.firms.loc[panel.firms.month==12,"capital"].clip(lower=0).sum(),
                       ledger.treasury.sum(),ledger.closed.iat[-1],short,ledger.jobs.iat[-1],
                       ledger.profit_pay.sum(),max(ledger.residual.abs().max(),ledger.household_error.max()))
    for key in ("lessons", "promotions", "reviews", "produced", "investment", "defaulted",
                "value_added","trade_balance","interest","procurement"):
        if key in ledger:
            totals[key] = int(ledger[key].sum())
    for key in ("stock","loans","public_debt","bank_equity","machines"):
        if key in ledger:
            totals[key] = int(ledger[key].iat[-1])
    if "price_index" in ledger:
        totals.update({k:int(ledger[k].sum()) for k in FLOWS})
        totals.update({k:int(ledger[k].iat[-1]) for k in STOCKS})
        totals["cycle"] = ledger[list(MONTHLY)].to_dict("records")
        totals["outside_equity"] = 0
        totals["weak_banks"] = sum(int(ledger[f"b{j}_bank_equity"].iat[-1]<=0) for j in range(3))
    return margin,totals


def advance(world, cfg, rule, program, year, recapitalize=False):
    # Preserve outstanding bills, escrow, current employers, failed firms and behavioral state.
    for field in (world.f.profit_ytd,world.f.tax_ytd,world.h.income_ytd,world.h.tax_ytd,
                  world.h.leave_credit,world.h.leave_taken):
        field.fill(0)
    margin=np.zeros(cfg.households,dtype=np.int64)
    short=np.zeros(cfg.households,dtype=bool)
    treasury=payments=error=0
    activity = dict(lessons=0, promotions=0, reviews=0) if cfg.agent_model else {}
    history = []
    if cfg.economy_model==2:
        activity.update(dict.fromkeys(FLOWS,0))
        world.industry.system.annual_review(recapitalize)
        outside = 0
    if world.industry is not None:
        activity.update(produced=0,investment=0,defaulted=0,value_added=0,trade_balance=0,
                        interest=0,procurement=0)
    for m in range(1,13):
        h,f,_,led=settle(world,cfg,rule,m,program,year=year)
        margin+=h.margin.to_numpy()
        short|=h.missed.to_numpy()
        treasury+=led["treasury"]
        payments+=led["profit_pay"]
        for key in activity:
            activity[key] += led[key]
        if cfg.economy_model==2:
            history.append({k:led[k] for k in MONTHLY})
            outside += led.get("outside_equity",0)
        error=max(error,abs(led["residual"]),led["household_error"])
    totals = year_totals(margin,h,f.capital.clip(lower=0).sum(),treasury,
                         led["closed"],short,led["jobs"],payments,error)
    if world.industry is not None:
        for key in ("stock","loans","public_debt","bank_equity","machines"):
            totals[key]=led[key]
    if history:
        totals.update({k:led[k] for k in STOCKS},cycle=history)
        totals.update(outside_equity=outside,weak_banks=int((world.industry.system.capital<=0).sum()))
    return margin, dict(**totals, **activity)


class Horizon:
    """Retain two terminal states and a short annual series. Never mutate the journal."""

    def __init__(self, run, recapitalize=False):
        if not run.ending_worlds:
            raise ValueError("Rebuild the simulation before extending the horizon.")
        self.cfg, self.rule, self.program = run.cfg, run.policy, compile_rules(run.program)
        self.worlds=run.ending_worlds
        self.recapitalize=recapitalize
        self.rows=[]
        self.cumulative=np.zeros(run.cfg.households,dtype=np.int64)
        self.first=[opening(run.base,run.cfg.households)]
        if len(self.worlds)==2:
            self.first.append(opening(run.law,run.cfg.households))
        self._record(self.first)

    def _record(self, paths):
        a,b=paths[0],paths[-1]
        delta=b[0]-a[0]
        self.cumulative+=delta
        self.rows.append(dict(year=2026+len(self.rows),paths=[a[1],b[1]],
                              gained=int((delta>0).sum()),lost=int((delta<0).sum()),
                              cumulative_gain=int((self.cumulative>0).sum()),
                              cumulative_loss=int((self.cumulative<0).sum()),
                              cumulative_mean=float(self.cumulative.mean())))

    def step(self, horizon):
        if type(horizon) is not int or not 1<=horizon<=50 or horizon>len(self.rows)+1:
            raise ValueError("Request the next simulation year, up to 50 years in total.")
        if horizon>len(self.rows):
            # Commit only after both paths settle in full, even if a formula fails mid-year.
            next_worlds=deepcopy(self.worlds)
            observations=[advance(w,self.cfg,self.rule if i else BASE,self.program if i else None,
                                  2025+horizon,self.recapitalize) for i,w in enumerate(next_worlds)]
            self._record(observations)
            self.worlds=next_worlds
        return self.rows[horizon-1]

    def through(self, horizon):
        if type(horizon) is not int or not 1<=horizon<=50:
            raise ValueError("Use a horizon between 1 and 50 years.")
        return [self.step(i) for i in range(1,horizon+1)]
