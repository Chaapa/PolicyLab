"""One monthly settlement. No behavior looks ahead to a later policy or draw."""
from copy import deepcopy
from dataclasses import dataclass
from functools import cached_property

import numpy as np
import pandas as pd

from .regions import ACTIVE, Layout
from .agents import Experiment, create, enter, profiles
from .demography import residents
from .housing import settle_housing
from .markets import Random, goods, payment, total_by, workforce
from .policy import BASE, Policy, check_edition
from .programs import amount, compile_rules, household_rules
from .ownership import distribute
from .talents import PersonalAgents


def books(world, rng, rule, work, jobs, capacity, bid, goods_data, sales, price, rules=None, month=1):
    h, f = world.h, world.f
    n = len(f.id)
    staff = jobs.filled
    payroll = total_by(h.job, work["wages"], n)
    contribution = total_by(h.job, work["firm_fee"], n)
    revenue = total_by(goods_data["shop"], goods_data["shopping"], n)
    industrial = {}
    if world.industry is not None:
        industrial = world.industry.clear(f,sales,rng)
        external = industrial["foreign"]
        variable = industrial["input_local"] + industrial["imported"]
        trading = industrial["wholesale"] - industrial["interest"]
    else:
        productivity = (f.base_wage[h.job] * 103 + h.skill * 6) // 100
        if world.agents is not None:
            productivity += payment(productivity, work["task_output_bp"])
        external = total_by(h.job, work["hours"] * productivity, n)
        external = payment(external, 9400 + rng.get(f.id, "export shock", 1201))
        variable = sales.filled * 15_000
        trading = external
    overhead = (~f.closed) * f.staff * 22_000
    subsidy = (f.staff < 10) * staff * rule.hiring * 100
    if rules and "company" in rules:
        bonus = amount(rules, "company", dict(staff=f.staff, jobs=staff, payroll=payroll/100,
                       sales=revenue/100, capital=f.capital/100, entrant=f.entrant, month=month))
        subsidy += (~f.closed) * bonus
    gross = trading + revenue + subsidy - variable - overhead - payroll - contribution
    f.profit_ytd += gross
    tax_due = payment(np.maximum(f.profit_ytd, 0), rule.business)
    tax = tax_due - f.tax_ytd
    f.tax_ytd = tax_due
    # Split the after-tax pool equally in cents. Unallocated cents stay at the firm.
    before_sharing = gross - tax
    pool = np.maximum(0, before_sharing) * rule.sharing // 10_000
    per_job = pool // np.maximum(1, staff)
    sharing = per_job * staff
    work["profit_pay"] = np.where(h.job >= 0, per_job[h.job], 0)
    if not np.array_equal(total_by(h.job, work["profit_pay"], n), sharing):
        raise ArithmeticError("Profit payments do not match employees")
    profit = before_sharing - sharing
    f.capital += profit
    f.feedback = np.clip(gross // f.staff, -140000, 32_000)
    closing = (world.industry.finance(f,industrial,profit,rng) if world.industry is not None
               else (f.capital <= 0) & ~f.closed)
    was_open = ~f.closed
    f.closed |= closing
    return dict(id=f.id, original_staff=f.staff, small=f.staff < 10, entrant=f.entrant,
                region=f.region, open=was_open, closed_now=closing, closed=f.closed.copy(),
                vacancies=capacity, applicants=jobs.applicants, filled=staff, hourly=bid,
                payroll=payroll, contribution=contribution, subsidy=subsidy,
                price=price, transactions=sales.filled, customer_bids=sales.applicants,
                revenue=revenue, exports=external, inputs=variable, fixed=overhead,
                taxable_profit=gross, corporate_tax=tax, shared=sharing, profit=profit, capital=f.capital.copy(),
                **industrial)


def settle(world, cfg, rule, month, rules=None, *, year=2026):
    h, f = world.h, world.f
    rng = Random(cfg.seed, month, year)
    start_cash, old_debt, old_escrow = h.cash.copy(), h.bills + h.rent_due + h.fees, h.deposit.copy()
    extra = world.industry.open_month(world,cfg,rng) if cfg.economy_model==2 else {}
    plan = world.memory.plan(h, cfg.behavior_model)
    if world.agents is not None:
        world.agents.begin(world, cfg, rng)
    work, jobs, capacity, bid = workforce(world, cfg, rule, rng, f.staff, plan)
    if world.agents is not None:
        world.agents.perform(world, cfg, rng, work)
    gross = work["wages"] + h.other
    child_payment = h.kids * rule.child * 100
    dividend = h.size * rule.dividend * 100
    senior_payment = h.seniors * rule.senior * 100
    if rules:
        rates = household_rules(rules,h,work,gross,month)
        child_payment += rates["child"] * h.kids
        senior_payment += rates["senior"] * h.seniors
        dividend += rates["resident"] * h.size
        extra.update({"extra_"+k: rates[k] for k in ("child","resident","senior")})
        extra["extra_worker"] = rates["worker"] * work["employed"]
    benefits = child_payment + dividend + senior_payment + extra.get("extra_worker",0)
    # Monthly taxable base proxy. Changes are prospective and keep prior payments intact.
    taxable = np.maximum(0, gross - 130_000 * (h.size - h.kids))
    income_tax = payment(taxable, rule.income)
    if rules:
        extra["extra_levy"] = np.minimum(rates["levy"], np.maximum(0,gross-income_tax-work["emp_fee"]))
        income_tax += extra["extra_levy"]
    h.income_ytd += taxable
    h.tax_ytd += income_tax
    net = gross + benefits - income_tax - work["emp_fee"] + extra.get("money_grant",0)
    cash = h.cash + net
    housing, owners, cash = settle_housing(world, rng, rule, cash, gross, cfg.lease_model)
    shock = (rng.get(h.id, "surprise", 100) < 11) * (12000 + rng.get(h.id, "bill", 63000))
    ordinary = h.essentials
    if world.industry is not None:
        world.industry.produce(f,h,work)
        ordinary, paid = world.industry.consumption(h,cash,net,housing,shock)
        extra.update(bundle_paid=world.industry.paid_bundles, optional_spend=world.industry.extra_spend)
    new_bills = ordinary + shock + housing["outside_home"]
    due = new_bills + h.bills
    if world.industry is None:
        paid = np.minimum(cash, due)
    h.bills = due - paid
    cash -= paid
    shopping, sales, price = goods(world, rng, cash, rule, jobs.filled, bid, cfg.shop_model, plan)
    h.cash = cash - shopping["shopping"] - shopping["sales_tax"]
    firms = books(world, rng, rule, work, jobs, capacity, bid, shopping, sales, price, rules, month)
    allocation = distribute(world, firms, owners, cfg.payout)
    settlement = allocation["owner_pay"] + work["profit_pay"]
    net += settlement
    h.cash += settlement
    debt = h.bills + h.rent_due + h.fees
    missed = (debt > 0) | (shopping["unmet"] > 0)
    agent_counts = {}
    if world.agents is not None:
        agent_counts = world.agents.finish(world, cfg, rng, work, firms)
        work["personal_continuity"] = plan.continuity + world.agents.loyalty
    world.memory.record(h, work, missed)
    bill_cost = new_bills + housing["rent"] + housing["fee"]
    basket = shopping["shopping"] + shopping["sales_tax"] + shopping["unmet"]
    margin = net - bill_cost - basket
    # Reconstruct the economic margin from changes in stocks independently.
    residual = ((h.cash + h.deposit - debt) - (start_cash + old_escrow - old_debt)
                + extra.get("startup_cash",0) - shopping["unmet"] - margin)
    if np.any(residual) or np.any(h.cash < 0) or np.any(h.bills < 0):
        raise ArithmeticError("Household budget failed")
    if (firms["payroll"].sum() != work["wages"].sum()
            or firms["revenue"].sum() != shopping["shopping"].sum()
            or firms["transactions"].sum() != (shopping["shop"] >= 0).sum()
            or firms["filled"].sum() != work["employed"].sum()):
        raise ArithmeticError("Counterparty mismatch")
    state = int(income_tax.sum() + shopping["sales_tax"].sum() + firms["corporate_tax"].sum()
                - benefits.sum() - firms["subsidy"].sum())
    leave_fund = int(work["emp_fee"].sum() + firms["contribution"].sum())
    external = int(paid.sum() + firms["fixed"].sum() + firms["inputs"].sum()
                   + owners["upkeep"].sum() - firms["exports"].sum() - h.other.sum())
    household_change = int((h.cash - start_cash).sum())
    firms_change = int(firms["profit"].sum() - firms["distribution"].sum())
    macro = {}
    if world.industry is not None:
        state -= int(firms["procurement"].sum()) + world.industry.public_interest
        if world.industry.system:
            if int(extra["startup_cash"].sum())!=int(firms["equity_in"].sum()):
                raise ArithmeticError("Founder contributions do not match equity")
        macro = world.industry.accounts(firms, state)
        firms_change = int((firms["capital"]-firms["opening_cash"]).sum())
        external += (macro["investment"] + macro["public_interest"] - macro["collateral"] - macro.get("outside_equity",0)
                     - macro["intermediate"] - macro["local_sales"])
    owner_change = int(owners["profit"].sum() - owners["distribution"].sum())
    escrow_change = int(owners["escrow_delta"].sum())
    sector = (household_change + firms_change + owner_change + escrow_change + state
              + leave_fund + external + macro.get("bank",0) + macro.get("issuer",0))
    if sector:
        raise ArithmeticError(f"Unmatched sector cash flows of {sector} cents")
    events = pd.DataFrame(dict(id=h.id, month=month, **work, **housing, **shopping, **extra,
        opening=start_cash, other_income=h.other+extra.get("money_grant",0), child_payment=child_payment, tax=income_tax,
        disposable=net, dividend=dividend, senior_payment=senior_payment, benefits=benefits,
        shock=shock, ordinary=ordinary, bills_paid=paid, other_due=h.bills,
        cash=h.cash, debt=debt, missed=missed, **allocation, **vars(plan),
        margin=margin, equity=h.cash+h.deposit-debt))
    ledger = dict(month=month, **agent_counts, **macro, households=household_change, companies=firms_change,
                  company_profit=int(firms["profit"].sum()), rental_profit=int(owners["profit"].sum()),
                  owner_pay=int(allocation["owner_pay"].sum()),
                  profit_pay=int(work["profit_pay"].sum()),
                  landlords=owner_change, deposits=escrow_change, treasury=state, leave_fund=leave_fund,
                  external=external, residual=sector, household_error=int(np.abs(residual).max()),
                  income_tax=int(income_tax.sum()), sales_tax=int(shopping["sales_tax"].sum()),
                  corporate_tax=int(firms["corporate_tax"].sum()), child_outlay=int(child_payment.sum()),
                  resident_outlay=int(dividend.sum()), senior_outlay=int(senior_payment.sum()),
                  worker_outlay=int(np.sum(extra.get("extra_worker",0))), benefits=int(benefits.sum()), consumption=int(shopping["shopping"].sum()),
                  disposable=int(net.sum()), rent_collected=int(owners["collected"].sum()),
                  exports=int(firms["exports"].sum()), inputs=int(firms["inputs"].sum()),
                  worked=int(work["hours"].sum()), purchases=int((shopping["shop"] >= 0).sum()),
                  credits=int(firms["subsidy"].sum()), payroll=int(work["wages"].sum()),
                  jobs=int(work["employed"].sum()), openings=int(capacity.sum()),
                  searching=int((h.worker & ~work["employed"]).sum()),
                  outbid=int(((jobs.eligible > 0) & ~work["employed"]).sum()),
                  homeless_temp=int(housing["temp"].sum()), closed=int(f.closed.sum()),
                  contracts=int(owners["signed"].sum()), basket_missed=int((shopping["shop"] < 0).sum()),
                  short=int(events.missed.sum()), rent_late=int((events.rent_due > 0).sum()),
                  debt=int(debt.sum()), net=int(margin.sum()), cash_min=int(h.cash.min()))
    return events, pd.DataFrame(firms).assign(month=month), pd.DataFrame(owners).assign(month=month), ledger


@dataclass
class Panel:
    households: pd.DataFrame
    firms: pd.DataFrame
    landlords: pd.DataFrame
    ledger: pd.DataFrame
    personal: pd.DataFrame | None = None


@dataclass
class Run:
    cfg: Experiment
    policy: Policy
    people: pd.DataFrame
    base: Panel
    law: Panel
    residents: pd.DataFrame
    program: str = ""
    ending_worlds: tuple = ()
    layout: Layout = ACTIVE.layout

    @cached_property
    def indicators(self):
        # All windows of this completed journal use the same district mix and price anchor.
        from .indicators import indices
        return indices(self)


def assemble(rows, decisions=()):
    a, b, c, d = zip(*rows)
    households = pd.concat(a,ignore_index=True)
    for key in households:
        if key.startswith("extra_"):
            households[key] = households[key].fillna(0).astype(np.int64)
    return Panel(households, pd.concat(b,ignore_index=True), pd.concat(c,ignore_index=True), pd.DataFrame(d),
                 pd.concat(decisions, ignore_index=True) if decisions else None)


def simulate(cfg=Experiment(), policy=BASE, verify=True, progress=None, *, baseline_only=False, program="", layout=ACTIVE.layout):
    rules = compile_rules(program)
    if baseline_only and (policy != BASE or rules):
        raise ValueError("A baseline cannot contain a proposed change")
    if verify:
        check_edition()
    common = create(cfg,layout)
    people = profiles(common.h,layout)
    population = residents(common.h, cfg.seed)
    if cfg.agent_model:
        common.agents = PersonalAgents(common.h, population, cfg)
    common.h.seniors = np.bincount(population.home[population.senior], minlength=cfg.households+1)[1:]
    history = []
    decisions = []
    def month_end(world, events, records, rule, month, program=None):
        events.append(settle(world, cfg, rule, month, program))
        if world.agents is not None:
            records.append(world.agents.records)
            world.agents.records = None
    def tick(phase, month, event):
        if progress:
            ledger = event[-1]
            progress(phase, month, {k:ledger[k] for k in ("jobs","contracts","purchases","closed","payroll")})
    for month in range(1, cfg.start):
        month_end(common, history, decisions, BASE, month)
        tick("Shared history", month, history[-1])
    branches, ending_worlds = [], []
    for rule in ((BASE,) if baseline_only else (BASE, policy)):
        agents = deepcopy(common)
        enter(agents, rule.entry, cfg.seed)
        if rule.business != BASE.business:
            # Separate tax periods prevent a mid-year amendment repricing prior profit.
            agents.f.profit_ytd[:] = 0
            agents.f.tax_ytd[:] = 0
        events = history.copy()
        records = decisions.copy()
        for month in range(cfg.start, 13):
            month_end(agents, events, records, rule, month, rules if branches else None)
            tick("Baseline" if not branches else "Proposed bill", month, events[-1])
        branches.append(assemble(events, records))
        ending_worlds.append(agents)
    return Run(cfg, policy, people, branches[0], branches[-1], population, program.strip(), tuple(ending_worlds),layout)
