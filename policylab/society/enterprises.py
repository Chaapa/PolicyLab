"""Continue December firms and loan books with a changing household roster.

Industry, Finance and books are the same monthly clearing functions as in 2026.
The annual boundary settles whole dollars. Sub-dollar balances stay visible.
"""
from copy import deepcopy
from types import SimpleNamespace
import numpy as np

from ..state.engine import books
from ..state.finance import Finance, POLICY, by_bank
from ..state.industry import Industry, NORMAL, allocate
from ..state.markets import Random, total_by
from ..state.policy import BASE
from .choices import FOUND, CAREER
from .property import totals
from . import work, funding, crisis
from .income import outside_offer


class SecuredFinance(Finance):
    """Annual extension of the three opening banks, using recoverable collateral."""
    @classmethod
    def continue_books(cls, prior):
        instance = cls.__new__(cls)
        instance.__dict__.update(vars(prior))
        instance.notes = np.zeros_like(prior.reserves)
        instance.closed = np.zeros_like(prior.reserves,dtype=bool)
        return instance

    def lend(self,f,industrial,repaid,request,rng,allocate):
        # Creditors observe current output, inventories and equipment. Discount
        # forced sales, then deduct unpaid operating bills before granting a line.
        goods = (f.stock+f.supplies)*industrial["quote"]
        self.security = np.maximum(0,(goods*45+f.machines*60)//100+np.minimum(0,f.capital))
        # A lender reserves for another month's fixed costs before advancing.
        # An invoice for today's stock is not a guarantee of its future value.
        room = np.maximum(0,self.security-f.staff*22000)*55//100
        secured = np.minimum(request,np.maximum(0,room-f.loan))
        secured[industrial["wholesale"]<=0] = 0
        self.declined = int((request-secured).sum())
        # State notes are assets, but cannot fund deposits until maturity.
        locked = self.notes*100
        if getattr(self,"closed",None) is not None and self.closed.any():
            # A run-off book collects its old loans but makes no new offers.
            locked = np.where(self.closed,self.reserves+by_bank(self.holders,industrial["interest"]),locked)
        self.reserves -= locked
        try:
            return super().lend(f,industrial,repaid,secured,rng,allocate)
        finally:
            self.reserves += locked

    def close(self,f,bad):
        # A forced sale to outside buyers transfers cash to the lender.
        # The plant loses the assets during liquidation in Industry.finance.
        self.recovery = by_bank(f.lender,np.minimum(bad,self.security))
        super().close(f,bad)
        self.reserves += self.recovery
        self.capital += self.recovery
        if np.any(self.reserves+self.credit!=self.capital+self.deposits):
            raise ArithmeticError("Inconsistent collateral sale")


class Enterprises:
    def __init__(self, run, branch, p, cfg):
        w = run.ending_worlds[branch]
        self.cfg = run.cfg
        self.districts = run.layout.size
        self.f = f = deepcopy(w.f)
        self.market = market = deepcopy(w.industry) if w.industry else Industry(w.h,f,2)
        if not w.industry:
            f.stock[f.closed] = f.supplies[f.closed] = 0
            f.capital[f.closed] = 0
        if not market.system:
            market.system = Finance(w.h,f)
            f.lender[f.loan>0] = f.sector[f.loan>0]
            system = market.system
            system.credit = by_bank(f.lender,f.loan)
            system.deposits = system.credit.copy()
            system.reserves = allocate(market.reserves,np.full(3,market.reserves),np.arange(3))
            system.initial_equity = system.capital = system.reserves.copy()
        market.system = SecuredFinance.continue_books(market.system)
        if cfg.reopenYears:
            market.system.initial_equity = market.system.initial_equity.copy()
        fund = cfg.resolution==2 or (cfg.resolution==1 and cfg.reopenYears>0)
        market.system.backstop = len(w.h.id)*cfg.safetyFund*100 if fund else 0
        self.controls = {**NORMAL,**POLICY,"export_demand":cfg.exports,"import_cost":cfg.imports,
                         "public_orders":cfg.orders,"credit_supply":cfg.creditSupply,"loan_rate":cfg.loanRate}
        self.lead = np.full(len(f.id),-1,dtype=int)
        self.second = self.lead.copy()
        original = len(w.register.lead)
        self.lead[:original] = w.register.lead
        self.second[:original] = w.register.second
        self.lead[f.founder>0] = f.founder[f.founder>0]-1
        self.dividends = np.zeros(len(f.id),dtype=np.int64)
        self.government_change = 0
        self.initial_jobs = max(1,int(p.work.sum()))
        self.domestic_share = int((w.h.job>=0).sum())/self.initial_jobs
        self.initial_staff = np.bincount(f.region*3+f.sector,weights=f.staff,minlength=self.districts*3)
        self.launched = []
        self.stock_before = None
        self.linked = w.industry is not None
        focal = run.residents.focal.to_numpy()
        local = focal & p.work
        p.trade[local] = f.sector[w.h.job[p.home[local]]]
        p.employer = np.where(local,w.h.job[p.home],-1)
        p.wage = p.work*p.potential
        self.cycle = cfg.hiringCycle
        if self.cycle:
            work.contracts(p,run,branch,focal)

    def transfer(self,old,into):
        if not len(old):
            return
        for array in (self.lead,self.second):
            mapping = np.arange(max(int(np.max(old)),int(array.max()))+1)
            mapping[old] = into
            linked = array>=0
            array[linked] = mapping[array[linked]]

    def claims(self,money,n):
        junior = np.where(self.second>=0,money*30//100,0)
        return total_by(self.lead,money-junior,n)+total_by(self.second,junior,n)

    def wealth(self,n):
        f = self.f
        return self.claims(np.maximum(0,f.capital+f.machines-f.loan)//100,n)

    def signals(self):
        f = self.f
        current = np.bincount(f.region*3+f.sector,weights=f.staff*~f.closed,minlength=self.districts*3)
        congestion = (self.initial_staff-current)/np.maximum(1,self.initial_staff)
        return np.tanh(congestion.reshape(self.districts,3)+self.market.system.demand[None,:]/6500)

    def sites(self,family,regional):
        """Reserve last month's material lots and local construction shifts."""
        p,h,b = family.p,family.h,family.units
        f = self.f
        self.stock_before = f.stock.copy()
        self.cash_before = int(f.capital.sum())
        self.material_quote = int(self.market.quote[0])
        b.lots = int(f.stock[(f.sector==0)&~f.closed].sum())
        b.needs = np.maximum(1,np.asarray(regional)*174*22//self.material_quote)
        self.builders = p.alive & p.work & (p.trade==1)
        b.crews = np.bincount(h.region[p.home[self.builders]],minlength=self.districts)//12

    def construction(self,family,rng):
        b,h,p,f = family.units,family.h,family.p,self.f
        needed = int(b.built_here@b.needs)
        weights = f.stock*((f.sector==0)&~f.closed)
        supplied = allocate(needed,weights,rng.get(f.id,"building materials",2**32))
        f.stock -= supplied
        f.capital += supplied*self.material_quote
        if (f.stock<0).any() or int((self.stock_before-f.stock).sum())!=needed:
            raise ArithmeticError("Construction stock did not clear")
        self.materials = int(supplied.sum())*self.material_quote
        pay = np.zeros_like(p.id)
        for k,units in enumerate(b.built_here):
            if units:
                people = np.flatnonzero(self.builders & (h.region[p.home]==k))
                # Household formation can change the roster, but never the district
                # of the eligible construction crews before this settlement.
                if len(people)<12*units:
                    raise ArithmeticError("Insufficient construction labor")
                rank = np.argsort(rng.get(p.id[people],"site selection",2**40))
                win = people[rank[:12*units]]
                pay[win] = int(b.cost_here[k])*35//(100*len(win))
        self.construction_wage = pay
        return dict(materialLots=needed,materialPayments=self.materials/100,sitePay=int(pay.sum()),
                    availableLand=int(b.land.sum()))

    def start(self,family,rng):
        """Select a funded proposal per founding household, then issue the title."""
        p,h,f = family.p,family.h,self.f
        self.invested = np.zeros_like(h.cash)
        self.started = self.invested.copy()
        f.equity_in[:] = 0
        choices = np.flatnonzero(p.alive & (p.plan==FOUND))
        choices = choices[np.argsort(rng.get(p.id[choices],"joint venture",2**40))]
        _,first = np.unique(p.home[choices],return_index=True)
        people = choices[first]
        home = p.home[people]
        area = h.region[home]
        sector = p.trade[people]
        skill = np.searchsorted([39000,59000,84000],p.potential[people])
        rate = np.array([1690,2630,3950,6110])[skill]
        staff = 2+rng.get(p.id[people],"venture size",4)
        cost = staff*(1950+rate*150//100)
        room = h.cash[home]-h.adults[home]*13200-h.kids[home]*6900-h.arrears[home]
        if hasattr(h,"committed"):
            room -= h.committed[home]
        # Prospective founders need an unmet local opportunity as well as funds.
        prospect = self.signals()[area,sector]
        interest = self.market.system.policy if hasattr(self.market.system,"policy") else 800
        odds = np.clip(3800+prospect*3100+4*p.ambition[people]-interest,0,10000)
        yes = (room>=cost) & (rng.get(p.id[people],"venture prospect",10000)<odds)
        people,home,staff,cost,rate,skill,sector = [v[yes] for v in (people,home,staff,cost,rate,skill,sector)]
        if len(people):
            new = np.arange(len(people))+len(f.id)
            for k,arr in vars(f).items():
                setattr(f,k,np.concatenate((arr,np.zeros(len(new),dtype=arr.dtype))))
            self.lead = np.r_[self.lead,home]
            self.second = np.r_[self.second,np.full(len(home),-1)]
            f.id[new] = new
            f.staff[new] = f.max_jobs[new] = staff
            f.region[new] = h.region[home]
            f.market[new] = h.region[home]*4+skill
            f.sector[new] = sector
            f.base_wage[new] = rate
            f.entrant[new] = True
            f.founder[new] = home+1
            f.lender[new] = -1
            f.utilization[new] = 10000
            f.equity_in[new] = f.capital[new] = cost*100
            h.cash[home] -= cost
            self.invested[home] = cost
            self.started[home] = new+1
            for i,j,c in zip(new,people,cost):
                self.launched.append((int(i),int(p.id[j]),int(c),rng.year))
        if (h.cash<0).any() or int(self.invested.sum())*100!=int(f.equity_in.sum()):
            raise ArithmeticError("Founder funding failed")

    def assign(self,p,h,rng,floor):
        """Match job seekers to opening seats. Future plant failures interrupt pay."""
        f = self.f
        workers = np.flatnonzero(p.work)
        # Non-focal earnings were external in the opening monthly economy.
        # Keep a pool of external employers, with no rescue if a local firm fails.
        local = rng.get(p.id[workers],"local work",10000)<10000*self.domestic_share
        incumbents = (p.employer[workers]>=0)&~f.closed[p.employer[workers]]
        need = round(len(workers)*self.domestic_share)
        preference = incumbents*2+local+rng.get(p.id[workers],"job preference",1000)/1000
        if hasattr(p,"outsideJob"):
            # Only the original external contract has terms carried from the survey.
            # A worker pursuing a career change after a bad year may seek a local offer.
            search = (p.plan[workers]==CAREER) & (p.experience[workers]<0)
            renew = p.outsideJob[workers] & (p.linkPay[workers]>0) & ~search
            preference -= 2*renew
        applicants = workers[np.argsort(-preference,kind="stable")[:need]]
        self.pool_size = len(applicants)
        p.work[applicants] = False
        self.recruit = None
        if self.cycle:
            self.recruit = work.Recruitment(self,p,h,applicants,rng,floor,self.cycle)
            self.external = np.where(p.work & (p.employer<0),np.maximum(floor*18,p.potential),0)
            self.local = np.flatnonzero(p.employer>=0)
            self.employers = p.employer[self.local]
            self.rates = p.contract[self.local]
            return
        old_jobs = p.employer.copy()
        p.employer.fill(-1)
        price_pressure = np.minimum(10000,f.base_wage*10000//max(1,floor))
        seats = (f.staff*f.utilization*price_pressure+50_000_000)//100_000_000
        seats[f.closed] = 0
        candidates = h.region[p.home[applicants]]*3+p.trade[applicants]
        region = f.region*3+f.sector
        ability = p.potential[applicants]+(p.plan[applicants]==CAREER)*4800+rng.get(p.id[applicants],"interview",12000)
        for k in range(self.districts*3):
            seeking = np.flatnonzero(candidates==k)
            companies = np.flatnonzero((region==k)&(seats>0))
            order = np.argsort(-f.base_wage[companies],kind="stable")
            vacancies = np.repeat(companies[order],seats[companies[order]])
            accepted = applicants[seeking[np.argsort(-ability[seeking],kind="stable")[:len(vacancies)]]]
            p.employer[accepted] = vacancies[:len(accepted)]
            p.work[accepted] = True
        self.available = int(seats.sum())
        self.external = np.where(p.work & (p.employer<0),np.maximum(floor*18,p.potential),0)
        self.local = np.flatnonzero(p.employer>=0)
        self.employers = p.employer[self.local]
        self.retained = int((old_jobs[self.local]==self.employers).sum())
        self.rates = np.maximum(floor,f.base_wage[self.employers]*(930+p.craft[self.local])//1000)

    def operate(self,family,rng,rules):
        """Post twelve settlements, with household purchases funded as work is paid."""
        f,p,h = self.f,family.p,family.h
        market,bank = self.market,self.market.system
        rule = BASE.amend({k:rules[k] for k in ("wage","business","sharing","hiring") if k in rules})
        scenario = crisis.conditions(family.conditions,rng.year)
        self.controls.update(export_demand=scenario["exportDemand"],import_cost=scenario["importCost"],
                             credit_supply=scenario["creditAvailable"])
        self.start(family,rng)
        market.procurement = tenders = family.oversight.shadow.open(family,rng.year)
        self.tenders = np.zeros_like(f.id)
        self.assign(p,h,rng,rule.wage)
        if family.conditions.incomeLink:
            self.external,self.outsideHours = outside_offer(p,self.external,rule.wage,family.conditions.incomeLink)
        if family.calendar:
            family.calendar.outside(self)
        if hasattr(p,"outsideJob"):
            p.outsideJob = self.external>0
        self.dividends = np.zeros_like(f.id)
        h.businessPay = np.zeros_like(h.cash)
        f.profit_ytd[:] = f.tax_ytd[:] = 0
        market.controls = self.controls
        market.population = int(p.alive.sum())
        market.treasury = family.budget*100
        wage = self.external*100
        opening_debt = int(f.loan.sum())
        banks = funding.BankYear(bank)
        current_pay = np.zeros_like(p.id) if self.cycle else None
        if rng.year==2027:
            self.paid_hours = np.zeros_like(p.id)
            self.base_pay = np.zeros_like(p.id)
        closing = np.zeros_like(f.id)
        # One bundle covers $300 of ordinary spending at 2026 base prices.
        # The remaining items are services and goods from outside the region.
        basic = (h.adults*13200+h.kids*6900)*68//360000
        purchases = np.zeros_like(h.cash)
        expenses = np.zeros_like(h.cash)
        external_funds = totals(p.home,self.external,len(h.live))*55//100
        household_funds = h.cash.copy() if self.cycle else h.cash+external_funds
        bridge = SimpleNamespace(size=h.adults+h.kids,job=self.employers,skill=self.rates)
        world = SimpleNamespace(h=bridge,f=f,industry=market)
        zero = np.zeros_like(f.id)
        retail = dict(shop=f.id,shopping=zero)
        sales = SimpleNamespace(filled=zero,applicants=zero)
        ledger = []
        bought = sold = trade = taxes = supported = 0
        run_program = family.economy.program
        industry_income = 0
        for month in range(1,13):
            draw = Random(rng.seed,month,rng.year)
            # Round only the basket total to a whole dollar, keeping cents
            # within the individual sector prices and company books.
            market.quote[-1] += ((int(market.quote.sum())+50)//100)*100-int(market.quote.sum())
            price = int(market.quote.sum())//100
            bank.prepare(bridge,f,self.controls,price*100)
            market.begin(f,self.cfg,draw)
            coupons = None
            if family.conditions.funding:
                market.public_interest,coupons = funding.service(family.history[-1]["budget"],
                    family.history[-1].get("regularDebt",family.original*family.conditions.publicLimit),month,bank.notes)
            if self.cycle:
                self.local,self.employers,self.rates,hours,pay = self.recruit.open(draw,rule)
                bridge.job,bridge.skill = self.employers,self.rates
                household_funds += external_funds*month//12-external_funds*(month-1)//12
            else:
                active = (~f.closed & (f.equity_in==0))[self.employers]
                bridge.job = np.where(active,self.employers,-1)
                hours = active*(np.minimum(p.timeLeft[self.local],150) if family.calendar else 150)
                pay = self.rates*hours
            if family.calendar:
                scheduled = np.minimum(p.schedule[self.local],p.timeLeft[self.local]) if self.cycle else hours
                family.calendar.post(month,self.local,hours,scheduled)
            if rng.year==2027:
                self.paid_hours[self.local] += hours+self.recruit.last_leave if self.cycle else hours
                self.base_pay[self.local] += pay
            labor = dict(hours=hours,wages=pay,firm_fee=np.zeros_like(pay))
            filled = np.bincount(bridge.job[bridge.job>=0],minlength=len(f.id))
            jobs = SimpleNamespace(filled=filled,applicants=filled)
            market.produce(f,bridge,labor)
            income = totals(p.home[self.local],pay,len(h.live))//100
            household_funds += income*55//100
            volume = np.minimum(basic,np.maximum(0,household_funds-expenses)//price)
            market.bundle_count = int(volume.sum())
            market.paid_bundles = volume*price*100
            market.extra_spend = zero
            purchases += volume
            expenses += volume*price
            data = books(world,draw,rule,labor,jobs,f.staff,f.base_wage,retail,sales,zero,run_program,month)
            monthly = pay+labor["profit_pay"]
            wage[self.local] += monthly
            industry_income += int(monthly.sum())
            banks.post(bank,coupons)
            domestic_interest = int(coupons.sum()) if coupons is not None else 0
            if self.cycle:
                current_pay[self.local] += monthly
                calendar = self.recruit.close(month,data,monthly,bank)
                current_pay[p.employer<0] = 0
            else:
                calendar = dict(displaced=int(filled[data["closed_now"]].sum()),rehired=0,
                                hours=int(hours.sum()),paidLeave=0,scheduled=int(hours.sum()))
            # Dividends are paid out of actual surplus. Do not book an
            # additional owner payment out of the same profit.
            free = np.maximum(0,f.capital-f.staff*f.base_wage*150)
            pct = np.where(f.founder>0,30,20)
            distributions = np.where((self.lead>=0)&(f.loan==0)&~f.closed,
                                     np.minimum(free,np.maximum(0,data["profit"])*pct//100)//100,0)
            self.dividends += distributions
            f.capital -= distributions*100
            data.update(distribution=distributions*100,capital=f.capital.copy())
            state = int((data["corporate_tax"]-data["subsidy"]-data["procurement"]).sum())-market.public_interest
            account = market.accounts(data,state)
            firms = int((f.capital-market.opening_cash).sum())
            recovered = int(bank.recovery.sum())
            bank_change = account["bank"]+recovered+domestic_interest
            outside = int((data["imported"]+data["fixed"]+data["investment"]-data["collateral"]
                         -data["exports"]).sum())+market.imported_bundles+market.public_interest-recovered-domestic_interest
            people = int(monthly.sum()+data["distribution"].sum()-market.paid_bundles.sum()-f.equity_in.sum())
            error = firms+bank_change+state+outside+people
            if error or int(monthly.sum())!=int((data["payroll"]+data["shared"]).sum()):
                raise ArithmeticError(f"Unmatched monthly settlement {rng.year}/{month}: {error}")
            closing += data["closed_now"]
            held = int(data["shared"].sum())
            supported += int(data["subsidy"].sum())
            taxes += int(data["corporate_tax"].sum())
            self.tenders += data["procurement"]
            bought += int(data["procurement"].sum())
            sold += int(data["exports"].sum())
            trade += int(data["imported"].sum())+market.imported_bundles
            ledger.append(dict(**calendar,month=month,jobs=int(filled.sum()),opened=int((f.equity_in>0).sum()),
                closures=int(data["closed_now"].sum()),output=account["produced"],gap=account["input_gap"],
                price=price,households=people,plants=firms,banks=bank_change,government=state,outside=outside,
                error=error,payroll=int(pay.sum()),shared=held,loans=account["loans"],loss=account["defaulted"],
                recovered=recovered,denied=bank.declined+bank.short,
                lent=account["borrowed"],repaid=account["repaid"],stock=account["stock"],rate=account["policy_bp"],
                imported=int(data["imported"].sum())+market.imported_bundles,exports=int(data["exports"].sum()),
                rescue=account["collateral"],publicInterest=market.public_interest,localInterest=domestic_interest))
            f.equity_in.fill(0)
        if self.cycle:
            self.local_wages = current_pay//100
            employment = self.recruit.report()
        else:
            p.work[self.local] = ~f.closed[self.employers]
            p.employer[~p.work] = -1
            self.local_wages = np.where(p.employer>=0,wage//100,0)
            losses = sum(m["displaced"] for m in ledger)
            employment = dict(domesticJobs=ledger[-1]["jobs"],jobPool=self.pool_size,
                              retainedJobs=self.retained,joblessMonths=12*self.pool_size-sum(m["jobs"] for m in ledger),
                              displaced=losses,rehired=0,peopleLost=losses,peopleBack=0,closureCase=None)
        survival = []
        for age in (1,3,5):
            cohort = [i for i,_,_,year in self.launched if year==rng.year-age]
            survival.append(dict(age=age,opened=len(cohort),alive=int((~f.closed[cohort]).sum())))
        p.wage = wage//100
        p.wage[:len(self.construction_wage)] += self.construction_wage
        h.business = self.wealth(len(h.live))
        h.businessPay = self.claims(self.dividends,len(h.live))
        h.cash += h.businessPay
        h.basics = purchases*300
        self.spending = expenses
        state_cents = market.treasury-family.budget*100
        self.government_change = state_cents//100
        family.budget += self.government_change
        self.remainder = int((wage%100).sum())+state_cents%100
        def total(key):
            return sum(r[key] for r in ledger)
        retained = int(f.capital.sum())-self.cash_before
        loan_error = opening_debt+total("lent")-total("repaid")-total("loss")-int(f.loan.sum())
        if (loan_error or retained!=total("plants")+self.materials or
                int(h.businessPay.sum())!=int(self.dividends.sum()) or
                state_cents!=total("government") or np.any(h.basics>h.adults*13200+h.kids*6900)
                or np.any((self.lead>=0)&~h.live[self.lead]) or np.any((self.second>=0)&~h.live[self.second])):
            raise ArithmeticError("Enterprise ledger, titles or credit failed to carry")
        stakes = np.where(f.closed,0,f.staff)
        share = stakes/max(1,stakes.sum())
        self.industrial = int(np.maximum(0,f.capital+f.machines-f.loan).sum()//100)
        ids = np.argsort(-stakes,kind="stable")[:5]
        companies = [dict(id=int(j+1),sector=int(f.sector[j]),workers=int(stakes[j]),
                     home=int(self.lead[j]+1),cash=int(f.capital[j]//100),debt=int(f.loan[j]//100),
                     result=int(f.profit_ytd[j]//100),dividend=int(self.dividends[j])) for j in ids if stakes[j]]
        launched = [dict(id=i+1,person=person,cost=cost,sector=int(f.sector[i]),closed=bool(f.closed[i]),
                         owner=int(self.lead[i]+1),dividend=int(self.dividends[i]),debt=int(f.loan[i]//100))
                    for i,person,cost,year in reversed(self.launched) if year==rng.year][:10]
        if (self.tenders[tenders.excluded].any() or np.any(tenders.extra>self.tenders)
                or self.tenders.sum()!=bought):
            raise ArithmeticError("Invalid public contract")
        suppliers = np.flatnonzero(tenders.preferred|tenders.excluded)
        awards = [dict(firm=int(j+1),barred=bool(tenders.excluded[j]),orders=int(self.tenders[j])/100,
                       extra=int(tenders.extra[j])/100) for j in suppliers]
        return dict(**scenario,months=ledger,companies=companies,founders=launched,
                favoredFirms=int(tenders.preferred.sum()),barredFirms=int(tenders.excluded.sum()),
                favoredOrders=int(tenders.extra.sum())/100,blockedOrders=tenders.unfilled/100,
                tenderAwards=awards,plantsOpen=int((~f.closed).sum()),
                sectorOutput=total("output"),stockLots=int(f.stock.sum()),
                plantClosures=int(closing.sum()),newFirms=int((self.started>0).sum()),
                ventureCash=int(self.invested.sum()),ownerPayments=int(h.businessPay.sum()),
                firmCredit=int(f.loan.sum()//100),businessDefaults=total("loss")/100,
                recovered=total("recovered")/100,unfilledCredit=total("denied")/100,
                productionCredit=total("lent")/100,
                localInterest=total("localInterest")/100,governmentInterest=total("publicInterest")/100,industrialNet=self.government_change,
                orders=bought/100,corporateTax=taxes/100,support=supported/100,profitSharing=total("shared")/100,
                **employment,survival=survival,domesticPay=industry_income/100,outsidePay=int(self.external.sum()),
                marketSpend=int(expenses.sum()),portfolioShare=round(float(share.max()*100),2),
                industrialError=loan_error,price=ledger[-1]["price"],exportSales=sold/100,importsPaid=trade/100,
                operatingCash=retained,bankFlow=total("banks"),industryOutside=total("outside"),
                collateralRecovery=total("rescue")/100,capacity=self.available,
                lenders=banks.closing(bank))
