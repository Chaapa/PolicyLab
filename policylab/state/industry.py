"""Stock, order, and financing accounts for the experimental three-industry economy.

One physical lot has an opening quote of $100. Cash is always integer cents.
All new coefficients are scenario assumptions, separate from the legal instruments.
"""
import numpy as np

from .markets import total_by, payment
from .finance import Finance, LIMITS, POLICY
from .ventures import launch_firms

SECTORS = ("Materials", "Manufacturing", "Business services")
CONTROLS = {
    "economy_model": (0, 2), "export_demand": (25, 160), "import_cost": (50, 250),
    **LIMITS,
    "public_orders": (0, 250), "credit_supply": (0, 200), "loan_rate": (0, 36),
    "reinvest": (0, 60), "shock_start": (1, 12), "shock_end": (1, 12),
}
NORMAL = dict(export_demand=100, import_cost=100, public_orders=55, credit_supply=100,
              loan_rate=8, reinvest=20)
DOWNTURN = dict(export_demand=75, shock_start=4, shock_end=8)


def allocate(quantity, weights, order):
    """Integer pro rata allocation. Largest remainders win, with seeded tie breaks."""
    quantity = int(quantity)
    total = int(weights.sum())
    if not 0 <= quantity <= total:
        raise ArithmeticError("Order exceeds stock or demand")
    if not quantity:
        return np.zeros_like(weights)
    if quantity == total:
        return weights.copy()
    amounts, remainders = np.divmod(weights*quantity, total)
    missing = quantity-int(amounts.sum())
    if missing:
        winners = np.lexsort((order, -remainders))[:missing]
        amounts[winners] += 1
    return amounts


class Industry:
    def __init__(self, h, f, mode=1):
        self.target = np.zeros(3, dtype=np.int64)
        self.quote = np.full(3, 10_000, dtype=np.int64)
        self.reserves = int(f.staff.sum())*130_000
        self.treasury = 0
        self.population = int(h.size.sum())
        self.system = Finance(h,f) if mode==2 else None
        self.initialize(f)

    def initialize(self, f, start=0):
        """Set up opening plants. New entrants never inherit a predecessor's debts."""
        if start==0:
            for name in ("sector","stock","supplies","loan","machines","utilization"):
                setattr(f,name,np.zeros_like(f.id))
        # Balance initially available capacity, independent of the later bill.
        # Extra firms add supply, without creating an equal amount of new demand.
        load = self.target.copy()
        for idx in np.argsort(-(f.staff[start:]*f.base_wage[start:]),kind="stable")+start:
            sector = int(np.argmin(load))
            f.sector[idx] = sector
            load[sector] += f.staff[idx]*f.base_wage[idx]*145
        if start==0:
            self.target = (load*88//100)//10_000
        sl = slice(start,None)
        reference = f.staff[sl]*f.base_wage[sl]*150//10_000
        f.stock[sl] = (reference+9)//10
        f.supplies[sl] = (reference*35+99)//100
        f.loan[sl] = 0
        f.machines[sl] = 0
        f.utilization[sl] = 10_000

    def open_month(self,world,cfg,rng):
        active = rng.year==2026 and cfg.shock_start<=rng.month<=cfg.shock_end
        normal = NORMAL | POLICY
        self.controls = {k:getattr(cfg,k) for k in normal} if active else normal
        self.rate_sensitive = bool(cfg.behavior_model)
        actions = launch_firms(world,cfg,rng,self.controls)
        self.system.prepare(world.h,world.f,self.controls,int(self.quote.sum()))
        return dict(**actions,money_grant=self.system.grant)

    def begin(self, f, cfg, rng):
        if not self.system:
            active = rng.year==2026 and cfg.shock_start<=rng.month<=cfg.shock_end
            self.controls = ({k:getattr(cfg,k) for k in NORMAL} if active else NORMAL)
        self.opening_cash = f.capital.copy()
        if self.system:
            self.opening_cash -= f.equity_in
        self.opening_debt = int(f.loan.sum())
        self.bank_start = self.reserves
        self.stock_start = f.stock.copy()
        self.inputs_start = f.supplies.copy()
        self.public_interest = (max(0,-self.treasury)*4+600)//1200
        # An order drought reduces vacancies before it can affect sales this month.
        orders = self.controls["export_demand"]
        pressure = f.utilization + 25*(orders-100)
        if self.system:
            pressure += np.clip(self.system.momentum//4,-500,500)
            return np.where(f.equity_in>0,0,np.clip(pressure,5200,11000))
        return np.clip(pressure,5200,11000)

    def produce(self, f, h, work):
        productivity = (f.base_wage[h.job]*103+h.skill*6)//100
        if "task_output_bp" in work:
            productivity += payment(productivity,work["task_output_bp"])
        labor = total_by(h.job, work["hours"]*productivity,len(f.id))
        equipment = np.minimum(1500, f.machines*1000//(f.staff*f.base_wage*150))
        potential = (payment(labor,13_500+equipment)+5000)//10_000
        self.output = np.minimum(potential,f.supplies*5)
        self.bottleneck = potential-self.output
        self.used = (self.output+4)//5
        f.supplies -= self.used
        f.stock += self.output

    def consumption(self, h, cash, net, housing, shock):
        """Price the required part of bills and purchase optional fully funded bundles."""
        quote = int(self.quote.sum())
        basic = (h.essentials*70//100)//30_000
        outside = h.essentials - basic*30_000
        other = outside + housing["outside_home"] + shock
        due = basic*quote + other + h.bills
        paid = np.minimum(cash,due)
        required = np.minimum(basic,paid//quote)
        # Discretionary demand is financed by current income, after a cash buffer.
        room = np.maximum(0,np.minimum(net-due,cash-due-60_000))
        if self.system and self.rate_sensitive:
            # Relative to 8%, each rate point moves the discretionary budget by
            # 0.5–1.5% depending on caution. Deferrals stay in liquid savings.
            appetite = np.clip(10000-(self.system.policy-800)*(50+h.caution)//100,8000,12000)
            room = room*appetite//10000
        extra = np.minimum(4,room//(quote*5))
        self.bundle_count = int((required+extra).sum())
        paid += extra*quote
        self.paid_bundles = (required+extra)*quote
        self.extra_spend = extra*quote
        ordinary = outside + (basic+extra)*quote
        return ordinary, paid

    def clear(self, f, sales, rng):
        """Clear three markets. Each buys an intermediate lot from the preceding industry."""
        sector = f.sector
        source = (sector-1)%3
        controls = self.controls
        stock = f.stock
        retail = 3*sales.filled
        stock -= retail
        if np.any(stock<0):
            raise ArithmeticError("Retail outflow exceeds available goods")
        # Carry supplies into the next month. Allow plants to rebuild after a stoppage.
        goal = (f.staff*f.base_wage*145*28+999_999)//1_000_000
        refill = np.maximum(0,(self.used*3+goal+2)//4+goal//8-f.supplies)
        if self.system:
            # A greenfield plant has no prior utilization. Provision its first operating month.
            refill = np.where(f.equity_in>0,(goal*11+9)//10,refill)
        refill = np.where(f.closed,0,refill)
        domestic = refill*85//100
        outside = refill-domestic
        orders = [np.zeros_like(f.id) for _ in range(4)]
        needs, inter, public, exports = orders
        local = np.zeros_like(f.id)
        exposure = np.zeros_like(f.id)
        self.imported_bundles = 0
        tie = rng.get(f.id, "wholesale priority", 2**32)
        requests = self.target * controls["export_demand"]//100
        # Price elasticity and common sector shocks move outside demand.
        requests = (requests*(10_000+rng.get(np.arange(3),"industry orders",801)-400)
                    //self.quote)
        next_quote = self.quote.copy()
        for k in range(3):
            sellers = np.flatnonzero(sector==k)
            buyers = np.flatnonzero(source==k)
            units = stock[sellers].copy()
            available = int(units.sum())
            business = int(domestic[buyers].sum())
            budget = self.population*controls["public_orders"]*100//3
            government = int(budget//self.quote[k])
            volumes = [self.bundle_count,business,government,int(requests[k])]
            for channel,demand in enumerate(volumes):
                filled = min(demand,int(units.sum()))
                if channel==2 and getattr(self,"procurement",None) is not None:
                    shipped = self.procurement(sellers,filled,units,tie[sellers],int(self.quote[k]))
                    if (np.any(shipped<0) or np.any(shipped>units) or int(shipped.sum())>filled):
                        raise ArithmeticError("Invalid public order allocation")
                else:
                    shipped = allocate(filled,units,tie[sellers])
                orders[channel][sellers] = shipped
                units -= shipped
                if channel==0:
                    self.imported_bundles += int((demand-filled)*self.quote[k])
                if channel==1:
                    local[buyers] = allocate(filled,domestic[buyers],tie[buyers])
                    outside[buyers] += domestic[buyers]-local[buyers]
            stock[sellers] = units
            # Finish with about one tenth of a month of safety stock.
            requested = sum(volumes)
            balance = (requested*110-available*100)*100//max(1,requested)
            if self.system:
                self.system.demand[k] = np.clip(balance,-9000,9000)
            import_pressure = (controls["import_cost"]-100)*2
            move = int(np.clip(balance//5+import_pressure,-450,450))
            next_quote[k] = np.clip(self.quote[k]+(self.quote[k]*move+5000)//10_000,7000,16000)
            exposure[sellers] = np.clip(10_000+balance//3,6500,10700)
        unit_price = self.quote[sector]
        wholesale = (needs+inter+public+exports)*unit_price
        input_price = self.quote[source]
        local_cost = local*input_price
        import_cost = outside*controls["import_cost"]*100
        f.supplies += refill
        f.utilization = (f.utilization + 2*exposure)//3
        if (int((inter*unit_price).sum()) != int(local_cost.sum()) or
                int((needs*unit_price).sum())+self.imported_bundles != int(self.paid_bundles.sum())):
            raise ArithmeticError("Wholesale payments failed to reconcile")
        self.basket = int(self.quote.sum())
        self.quote = next_quote
        self.requested = int(requests.sum())
        opening_loan = f.loan.copy()
        interest = (opening_loan*controls["loan_rate"]+600)//1200
        if self.system:
            interest = self.system.interest(f)
        return dict(sector=sector.copy(), quote=unit_price, opening_stock=self.stock_start,
                    produced=self.output, input_gap=self.bottleneck, retail_units=retail,
                    home_units=needs, intermediate_units=inter, public_units=public,
                    export_units=exports, opening_supplies=self.inputs_start, supplies_used=self.used,
                    inputs_bought=refill, input_local=local_cost, imported=import_cost,
                    local_sales=needs*unit_price, intermediate=inter*unit_price,
                    procurement=public*unit_price, foreign=exports*unit_price, wholesale=wholesale,
                    debt_open=opening_loan, interest=interest)

    def finance(self, f, industrial, earnings, rng):
        """Settle debt service, lending, liquidation and capital spending in order."""
        controls = self.controls
        prior = industrial["debt_open"]
        reserve = f.staff*32_000
        surplus = np.maximum(0,f.capital-reserve)
        repaid = np.minimum(prior,np.minimum(surplus,(prior+5)//6+surplus//4))
        f.capital -= repaid
        f.loan -= repaid
        cap = f.staff*230_000*controls["credit_supply"]//100
        request = np.minimum(np.maximum(0,cap-f.loan),np.maximum(0,reserve-f.capital))
        request[f.closed] = 0
        if self.system:
            industrial.update(founder=f.founder.copy(),equity_in=f.equity_in.copy(),
                              founder_bp=f.odds.copy(),founder_roll=f.roll.copy())
            borrowed = self.system.lend(f,industrial,repaid,request,rng,allocate)
        else:
            self.reserves += int(repaid.sum()+industrial["interest"].sum())
            borrowed = allocate(min(self.reserves,int(request.sum())),request,
                                rng.get(f.id,"loan priority",2**32))
            self.reserves -= int(borrowed.sum())
        f.loan += borrowed
        f.capital += borrowed
        # Insolvent firms liquidate external collateral to meet outstanding payments.
        closing = (f.capital<=0) & ~f.closed
        recovery = np.maximum(-f.capital,0)
        f.capital += recovery
        bad = np.where(closing,f.loan,0)
        f.loan -= bad
        if self.system:
            self.system.close(f,bad)
        # Retained cash buys equipment from outside. Capacity responds next month.
        investment = np.minimum(np.maximum(0,earnings)*controls["reinvest"]//100,
                                np.maximum(f.capital-reserve,0))
        investment = np.where((f.loan==0)&~closing,investment,0)
        f.capital -= investment
        depreciation = (f.machines+49)//50
        f.machines += investment-depreciation
        scrap = np.where(closing,f.stock,0)
        lost = np.where(closing,f.supplies,0)
        f.machines[closing] = 0
        f.stock -= scrap
        f.supplies -= lost
        removed = sum(industrial[k] for k in
                      ("retail_units","home_units","intermediate_units","public_units","export_units"))
        if (np.any(self.stock_start+self.output != f.stock+removed+scrap)
                or np.any(self.inputs_start+industrial["inputs_bought"] != self.used+f.supplies+lost)
                or np.any(f.loan != prior+borrowed-repaid-bad) or self.reserves<0):
            raise ArithmeticError("Output, materials or principal did not balance")
        for k in range(3):
            sold = int(industrial["intermediate_units"][f.sector==k].sum())
            buyers = f.sector==(k+1)%3
            bought = int(industrial["input_local"][buyers].sum())
            if sold * int(industrial["quote"][f.sector==k][0]) != bought:
                raise ArithmeticError("Industry supplier settlement mismatch")
        industrial.update(stock=f.stock.copy(),scrap=scrap,supplies=f.supplies.copy(),lost_inputs=lost,
                          borrowed=borrowed,repaid=repaid,defaulted=bad,loans=f.loan.copy(),
                          investment=investment,machines=f.machines.copy(),collateral=recovery,
                          opening_cash=self.opening_cash)
        return closing

    def accounts(self, f, state):
        """Treasury is a net position. A negative balance is debt held outside."""
        self.treasury += state
        bank = self.reserves-self.bank_start
        dynamic = self.system.snapshot(f,int(f["produced"].sum())) if self.system else {}
        bank = dynamic.get("bank",bank)
        if (np.any(f["capital"] != self.opening_cash + f.get("equity_in",0) + f["profit"] + f["borrowed"] - f["repaid"]
                   - f["investment"] - f["distribution"] + f["collateral"])
                or int(f["loans"].sum())-self.opening_debt != int((f["borrowed"]-f["repaid"]-f["defaulted"]).sum())
                or bank != int((f["repaid"] + f["interest"] - f["borrowed"]).sum())):
            raise ArithmeticError("Company or bank cash did not reconcile")
        items = ("produced","stock","supplies","input_gap","scrap","retail_units","home_units",
                 "intermediate_units","public_units","export_units","investment","local_sales",
                 "intermediate","procurement","imported","borrowed","repaid","loans","interest",
                 "defaulted","machines","collateral")
        out = {k:int(f[k].sum()) for k in items}
        out.update(bank=bank,bank_cash=self.reserves,bank_equity=self.reserves+out["loans"],
                   foreign_orders=self.requested,bundle_price=self.basket,
                   value_added=int(f["revenue"].sum()+f["wholesale"].sum()-f["inputs"].sum()),
                   trade_balance=int(f["exports"].sum())-out["imported"]-self.imported_bundles-out["investment"],
                   public_debt=max(0,-self.treasury),public_cash=max(0,self.treasury),
                   public_interest=self.public_interest,imported_final=self.imported_bundles,
                   bundles=int(self.paid_bundles.sum()),optional=int(self.extra_spend.sum()))
        out.update(dynamic)
        if self.system and self.system.new_equity:
            out["outside_equity"] = self.system.new_equity
            out["bank"] += self.system.new_equity
            self.system.new_equity = 0
        return out
