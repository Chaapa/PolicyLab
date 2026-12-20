"""Production histories for the app, paired shock experiments and saved reports."""
from dataclasses import replace

import numpy as np

from .engine import simulate
from .industry import CONTROLS, DOWNTURN, NORMAL, SECTORS
from .finance import POLICY, LENDERS
from .precision import OPENING

ECONOMY = dict(**OPENING, economy_model=1)
MONETARY = dict(**OPENING, economy_model=2)
EXPERIMENTS = {
    "Export slump": DOWNTURN,
    "Imported inputs +60%": dict(import_cost=160),
    "Tight credit": dict(export_demand=75, credit_supply=10, loan_rate=22),
    "Public orders": dict(export_demand=75, public_orders=165),
}
SCENARIOS = {**EXPERIMENTS, "Money issue":dict(money_issue=200),
             "Fixed rate":dict(rate_response=0),
             "Startup push":dict(export_demand=75,startup_drive=300)}
FINANCIAL = """founder equity_in founder_bp founder_roll lender charge_bp loan_bp
requested offers offer_0 offer_1 offer_2""".split()
COLUMNS = """month sector filled quote opening_stock produced input_gap retail_units home_units
intermediate_units public_units export_units scrap stock opening_supplies supplies_used inputs_bought
lost_inputs supplies revenue local_sales intermediate procurement exports inputs imported payroll
contribution fixed subsidy interest corporate_tax shared profit debt_open borrowed repaid defaulted loans
investment machines collateral distribution opening_cash capital closed""".split()


def settings(cfg):
    return {key:getattr(cfg,key) for key in CONTROLS
            if key!="economy_model" and (cfg.economy_model==2 or key not in POLICY)}


def industry_path(panel):
    f = panel.firms
    summed = f.groupby(["month","sector"],sort=True)[
        ["filled","produced","stock","input_gap","revenue","local_sales","intermediate",
         "procurement","exports","inputs","imported","investment","loans","profit",
         "retail_units","home_units","intermediate_units","public_units","export_units",
         "scrap","opening_stock","defaulted","closed"]].sum()
    summed["quote"] = f.groupby(["month","sector"]).quote.first()
    summed["firms"] = f.groupby(["month","sector"]).size()
    if len(summed)!=36:
        raise ArithmeticError("A production sector is missing")
    # Compact rows keep the entire company register usable without a server.
    rows = f.sort_values(["id","month"])
    data = rows[COLUMNS+(FINANCIAL if "founder" in f else [])].to_numpy(dtype=np.int64)
    grouped = rows.groupby("id").indices
    companies = {str(int(idx)+1):data[indices].tolist() for idx,indices in grouped.items()}
    return dict(sectors=summed.reset_index().to_dict("records"), companies=companies)


def production_summary(run):
    if not run.cfg.economy_model:
        return None
    paths = [industry_path(run.base)]
    if run.base is not run.law:
        paths.append(industry_path(run.law))
    dynamic = run.cfg.economy_model==2
    active = settings(run.cfg)
    return dict(names=SECTORS, columns=COLUMNS+(FINANCIAL if dynamic else []), settings=active,
                defaults=dict(**NORMAL,shock_start=4,shock_end=8,**(POLICY if dynamic else {})),
                controls={k:CONTROLS[k] for k in active}, banks=LENDERS if dynamic else [],
                presets=SCENARIOS if dynamic else EXPERIMENTS, paths=paths)


def compare_economy(run, controls):
    """Keep the live experiment untouched. This comparison always uses current laws."""
    if not run.cfg.economy_model or not isinstance(controls,dict) or set(controls)!=set(settings(run.cfg)):
        raise ValueError("Choose production settings in an active industry model")
    cfg = replace(run.cfg, start=1, **controls)
    other = simulate(cfg,baseline_only=True)
    if not run.residents.equals(other.residents) or not run.people.equals(other.people):
        raise ArithmeticError("An economic shock changed the opening population")
    a,b = run.base.households, other.base.households
    delta = (b.margin.to_numpy()-a.margin.to_numpy()).reshape(12,-1).sum(axis=0)
    ids = np.argsort(delta,kind="stable")
    cases=[]
    for i in dict.fromkeys((int(ids[0]),int(ids[-1]))):
        cols = ["month","job","wages","ordinary","shopping","benefits","debt","margin","cash"]
        if cfg.economy_model==2:
            cols += ["money_grant","startup_cash","owner_pay"]
        cases.append(dict(home=i+1,change=int(delta[i]),
                          paths=[h.loc[h.id==i+1,cols].to_dict("records") for h in (a,b)]))
    return dict(settings=settings(cfg), path=industry_path(other.base),
                ledger=other.base.ledger.to_dict("records"),
                gained=int((delta>0).sum()),lost=int((delta<0).sum()),
                same=int((delta==0).sum()),cases=cases)
