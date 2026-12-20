"""Physical dwellings keep their district and unit ID when the occupants change.

All amounts after the handoff from the monthly engine are whole 2026 USD.
"""

import numpy as np

from .ownership import count, totals, portfolio, exposure, control_groups, penalties, chain
from . import exchange, planning

SELF, COOP, PRIVATE, FREE = -2, -1, -3, -4
COMPANIES = ("Пик", "Кедр", "Меридиан", "Каньон", "Атлас", "Меза", "Кварц", "Река")


def purchase_threshold(mode, planned, rent, payment):
    """Basis points per year for an eligible, voluntary tenant purchase."""
    if mode == 0:
        return 240 + planned * 1800
    if mode == 1:
        return 240
    # Equal monthly outlays reproduce the flat benchmark. The symmetric
    # relative difference is bounded even when one outlay approaches zero.
    return np.rint(480 * rent / np.maximum(1, rent + payment)).astype(int)


class Properties:
    def __init__(self, world, h, rng, conditions, districts):
        self.districts = districts
        a, l = world.h, world.l
        n = len(a.id)
        h.unit = np.arange(n)
        self.conditions = conditions
        self.credit = n * conditions.mortgages
        self.pool = n * conditions.cooperative
        self.development = 0  # Retained net rents, separate from the one-time buyout fund.
        self.deadline = None
        self.land = count(h.region,self.districts)*conditions.land//1000
        self.crews = self.land.copy()
        self.needs = np.zeros(self.districts,dtype=np.int64)
        self.lots = 0
        self.n = conditions.companies
        self.names = [COMPANIES[i % len(COMPANIES)] + (f" {1+i//8}" if i>=8 else "")
                      for i in range(self.n)]
        # A landlord's whole block stays together, including vacant dwellings.
        # Place its midpoint in the target distribution by units, not landlords.
        draw = rng.get(l.id, "portfolio", 100)
        # Blend uniform shares with the synthetic profile using integer arithmetic.
        # Company count and total corporate stock stay fixed for this comparison.
        profile = np.resize(np.array([25,15,12,9,7,5,4,3],dtype=np.int64), self.n)
        weight = conditions.concentration
        weights = (100-weight)*profile.sum()+weight*self.n*profile
        corporate = np.flatnonzero(draw<80)
        order = corporate[np.argsort(rng.get(l.id[corporate],"opening block",2**40),kind="stable")]
        block_size = l.units[order]
        midpoint = 2*block_size.cumsum()-block_size
        group = np.full(len(l.id),PRIVATE,dtype=int)
        if block_size.sum():
            group[order] = np.searchsorted(2*block_size.sum()*weights.cumsum(),
                                           midpoint*weights.sum(),side="left")
        occupied = a.landlord >= 0
        vacant = l.units-count(a.landlord[occupied], len(l.id))
        extra = np.repeat(l.id,vacant)
        tenure = np.select([a.tenure <= 2, a.tenure == 4, occupied],
                           [SELF,FREE,group[a.landlord]],default=COOP)
        self.owner = np.r_[tenure, group[extra]]
        self.zone = np.r_[h.region,l.region[extra]]
        self.rent = np.r_[np.where(occupied,a.rent//100,np.maximum(800,a.home_cost//100)),
                          l.ask[extra]//100].clip(400,4700)
        self.ask = np.r_[np.where(occupied,l.ask[a.landlord]//100,self.rent[:n]),
                         l.ask[extra]//100].clip(400,4700)
        self.price = (self.rent*164 + rng.get(self.ids,"location premium",65000)).clip(85000,900000)
        h.loan = (a.tenure==1)*self.price[:n]*(25+rng.get(a.id,"mortgage ltv",56))//100
        h.term = (a.tenure==1)*(8+rng.get(a.id,"term",23))
        h.security = a.deposit//100
        h.late = np.zeros(n, dtype=np.int64)
        self.controller = np.full(self.n,-1,dtype=int)
        self.balance = np.zeros(self.n,dtype=np.int64)
        self.proceeds = self.balance.copy()
        self.acquired = self.balance.copy()
        self.investor = np.full(len(self.owner), -1, dtype=int)
        lessor = np.r_[a.landlord, extra]
        private = self.owner == PRIVATE
        self.investor[private] = world.register.lessor[lessor[private]]
        # Avoid attributing an initial tenant's own lease to the same household.
        self.investor[:n][self.investor[:n] == np.arange(n)] = -1
        for i in range(self.n):
            block = np.flatnonzero(group==i)
            if len(block):
                self.controller[i] = world.register.lessor[block[l.units[block].argmax()]]
                self.balance[i] = max(0,int(l.balance[block].sum()//100))
        self.original_firms = self.n
        self.admin_due = np.zeros(self.n,dtype=np.int64)
        self.start = self.portfolios()
        self.original_units=len(self.owner)
        self.total_built = self.total_new = 0
        self.journal = None
        self.parent = np.full(self.n,-1,dtype=int)
        self.share = np.zeros(self.n,dtype=int)
        self.votes = np.zeros(self.n,dtype=int)
        self.disclosed = np.ones(self.n,bool)
        self.capacity = np.maximum(40,self.start)
        self.service_cost = np.zeros(self.n,dtype=np.int64)
        self.facility = n*conditions.investorFund if conditions.auction else 0
        self.lien = np.zeros(len(self.owner),dtype=np.int64)
        self.instalment = self.lien.copy()
        self.missed = self.lien.copy()

    def record(self,h,phase):
        if self.journal:
            self.journal.capture(self,h,phase)

    def encumbered(self):
        pledged=self.lien>0
        return totals(self.owner[pledged],self.lien[pledged],self.n)

    def interests(self, h):
        owned = self.investor >= 0
        held = self.controller >= 0
        assets = totals(self.investor[owned], self.price[owned], len(h.live))
        assets += totals(self.controller[held], self.company_values()[held], len(h.live))
        return assets

    def reassign(self, old, into):
        # A family moves its investment titles with its other assets.
        if len(old):
            mapping = np.arange(max(int(np.max(old)), int(self.investor.max()))+1)
            mapping[old] = into
            linked = self.investor >= 0
            self.investor[linked] = mapping[self.investor[linked]]

    @property
    def ids(self):
        return np.arange(len(self.owner))

    def portfolios(self):
        return count(self.owner[self.owner>=0],self.n)

    def title(self,h):
        return self.owner[h.unit]

    def equity(self,h):
        return (self.title(h)==SELF)*self.price[h.unit]-h.loan

    def company_values(self):
        ids = self.owner >= 0
        return self.balance + totals(self.owner[ids], self.price[ids], self.n) - self.admin_due - self.encumbered()

    def release(self,h,idx):
        """Sell an owner-occupied unit to the outside pool and release security."""
        u = h.unit[idx]
        sale = self.equity(h)[idx]
        h.cash[idx] += sale+h.security[idx]
        h.loan[idx] = h.term[idx] = h.security[idx] = h.late[idx] = 0
        self.owner[u[np.isin(self.owner[u],(SELF,FREE))]] = COOP
        return int(sale.sum())

    def departures(self,h,zones,ids,rng,regional):
        """Allocate vacancies first. The same saved dollar can fund only one build."""
        free = count(self.zone,self.districts)-count(h.region[h.live],self.districts)
        available = self.development
        capacity = np.minimum(self.land,self.crews)
        stock = self.lots
        self.blocked = dict(funding=0,land=0,labour=0,inputs=0)
        accepted = np.zeros(len(ids),bool)
        for i in np.argsort(rng.get(ids,"independent home queue",2**40),kind="stable"):
            area = zones[i]
            cost = int(regional[area])*174
            if free[area]:
                free[area] -= 1
            elif available<cost:
                self.blocked["funding"] += 1
                continue
            elif capacity[area]<=0:
                self.blocked["land" if self.land[area]<=self.crews[area] else "labour"] += 1
                continue
            elif stock<self.needs[area]:
                self.blocked["inputs"] += 1
                continue
            else:
                available -= cost
                capacity[area] -= 1
                stock -= self.needs[area]
            accepted[i] = True
        return accepted

    def place(self,h,new,regional):
        # New units require a funded order. Retained rents can be spent next year.
        self.total_new = 0
        self.construction_cost = 0
        self.built_here = np.zeros(self.districts,dtype=np.int64)
        self.cost_here = self.built_here.copy()
        left = np.ones(len(self.owner),bool)
        left[h.unit[h.live]] = False
        for zone in range(self.districts):
            vacancies = np.flatnonzero(left & (self.zone[:len(left)]==zone))
            incoming = new[h.region[new]==zone]
            more = len(incoming)-len(vacancies)
            if more>0:
                rent = int(regional[zone])
                cost = more*rent*174
                if cost > self.development:
                    raise ArithmeticError("Unfunded housing construction")
                if more>min(self.land[zone],self.crews[zone]) or more*self.needs[zone]>self.lots:
                    raise ArithmeticError("Unfunded land, labor or supplies")
                self.built_here[zone] = more
                self.cost_here[zone] = cost
                self.land[zone] -= more
                self.crews[zone] -= more
                self.lots -= more*self.needs[zone]
                self.development -= cost
                self.construction_cost += cost
                vacancies = np.r_[vacancies,len(left)+self.total_new+np.arange(more)]
                self.total_new += more
                self.owner = np.r_[self.owner,np.full(more,COOP)]
                self.rent = np.r_[self.rent,np.full(more,rent)]
                self.ask = np.r_[self.ask,np.full(more,rent)]
                self.investor = np.r_[self.investor,np.full(more,-1)]
                self.price = np.r_[self.price,np.full(more,rent*174)]
                self.zone = np.r_[self.zone,np.full(more,zone)]
            h.unit[incoming] = vacancies[:len(incoming)]
        self.rent[h.unit[new]] = self.ask[h.unit[new]]
        h.live[new] = True
        self.total_built += self.total_new
        if self.total_new:
            for field in ("lien","instalment","missed"):
                setattr(self,field,np.pad(getattr(self,field),(0,self.total_new)))

    def migrate(self,h,rng,regional):
        tenants = h.live & (self.title(h)!=SELF) & (self.title(h)!=FREE)
        if self.districts==1:
            return np.zeros_like(h.live)
        target = (h.region+1+rng.get(h.key,"destination",self.districts-1))%self.districts
        pressure = (self.rent[h.unit] > np.asarray(regional)[target]) + 2*(h.arrears>0)
        applicants = tenants & (rng.get(h.key,"relocate",1000) < 16+24*pressure)
        vacant = np.ones(len(self.owner),bool)
        vacant[h.unit[h.live]] = False
        moved = np.zeros(len(h.live),bool)
        for zone in range(self.districts):
            units = np.flatnonzero(vacant & (self.zone==zone))
            rows = np.flatnonzero(applicants & (target==zone))
            order = np.argsort(rng.get(h.key[rows],"move order",2**32))
            win = rows[order[:len(units)]]
            h.cash[win] += h.security[win]
            h.security[win] = 0
            h.unit[win] = units[:len(win)]
            h.region[win] = zone
            self.rent[h.unit[win]] = self.ask[h.unit[win]]
            moved[win] = True
        return moved

    def sales(self,h,rng,rules):
        """One title per sale. Cash, demand and an actual buyer precede the transfer."""
        owner = self.title(h)
        values = self.price[h.unit]
        cash = np.maximum(0, h.cash+h.security-3500)
        # Borrow only what is needed if the contractual payment would otherwise
        # exceed the lending standard. Cash buyers can transact without a lender.
        serviceable = np.maximum(0, h.gross*32//100 - values//80)*12
        request = np.minimum(values-values//10, serviceable)
        can = (h.live & (owner!=SELF) & (owner!=FREE) & (h.adults>0) &
               (cash>=values-request) & (h.arrears==0))
        if self.conditions.planning==2:
            cash = np.minimum(cash,h.homeBudget+h.security)
            can &= cash>=values-request
        willing = rng.get(h.key,"buy home",10000)
        before = self.portfolios()
        group = portfolio(self,rules.get("consolidated",False))
        cap = rules.get("cap")
        cfg = self.conditions
        forced = np.zeros(len(self.owner),bool)
        # Readiness is an initial propensity. Compare ownership cost with rent,
        # and adjust the *increment* relative to the ordinary market.
        monthly_cost = ((request*5//100 + request//30 + values//80)//12)
        relative = (self.rent[h.unit] - monthly_cost) / np.maximum(1, self.rent[h.unit])
        threshold = np.rint(cfg.takeup*100 + .40*min(cfg.takeup*100,10000-cfg.takeup*100)*
                            np.tanh(relative)).astype(int)
        planned = (h.topGoal==3) if self.conditions.planning==2 else np.zeros(len(h.live),bool)
        if cap is None:
            self.deadline = None
        else:
            if self.deadline is None:
                self.deadline = rng.year + rules.get("phase",cfg.phase) - 1
            years = max(1, self.deadline-rng.year+1)
            bid = np.zeros(len(self.owner),bool)
            bid[h.unit[can & (willing<threshold)]] = True
            labels = np.where(self.owner>=0,group[self.owner.clip(0)],-1)
            for i,n in enumerate(totals(group,before,self.n)):
                if n>cap:
                    stock = np.flatnonzero(labels==i)
                    rank = np.lexsort((rng.get(stock,"order of sale",2**32),~bid[stock]))
                    forced[stock[rank[:(n-cap+years-1)//years]]] = True
        # Planning already determines the usable down payment. In the payment
        # comparison it grants no second bonus to the probability of applying.
        ordinary = purchase_threshold(cfg.purchaseMode, planned, self.rent[h.unit], monthly_cost)
        candidates = np.flatnonzero(can & (willing < np.where(forced[h.unit],threshold,ordinary)))
        # Every applicant receives the same queue draw in each policy branch.
        order = np.argsort(rng.get(h.key[candidates],"mortgage queue",2**40),kind="stable")
        takes = np.zeros(len(h.live),bool)
        refused = 0
        for j in candidates[order]:
            loan = min(self.credit, int(request[j]))
            if cash[j] + loan < values[j]:
                refused += 1
                continue
            takes[j] = True
            h.loan[j] = loan
            self.credit -= loan
        buy = h.unit[takes]
        down = values[takes] - h.loan[takes]
        if self.conditions.planning==2:
            h.homeOut = np.zeros_like(h.cash)
            h.homeOut[takes] = np.maximum(0,down-h.security[takes])
            h.committed = h.bufferBudget+np.where(takes,0,h.homeBudget)
        h.cash[takes] += h.security[takes]-down
        h.security[takes] = 0
        h.term[takes] = np.where(h.loan[takes]>0,30,0)
        new_loan = int(h.loan[takes].sum())
        paid = np.zeros(len(self.owner),dtype=np.int64)
        paid[buy] = self.price[buy]
        residual = forced.copy()
        residual[buy] = False
        coop = np.zeros(len(forced), bool)
        stock = np.flatnonzero(residual)
        offer = self.price[stock]*cfg.offer//100
        for j in np.argsort(rng.get(stock,"cooperative queue",2**40),kind="stable"):
            price = int(offer[j])
            if 0 < price <= self.pool:
                self.pool -= price
                paid[stock[j]] = price
                coop[stock[j]] = True
        # Real sellers receive proceeds. Ordinary third-party sales are outside.
        private = (paid>0)&(self.investor>=0)
        np.add.at(h.cash,self.investor[private],paid[private])
        self.investor[private] = -1
        corporate = self.owner>=0
        sold = corporate & (paid>0)
        earned = totals(self.owner[sold],paid[sold],self.n)
        self.balance += earned
        self.proceeds += earned
        # The builder retains sales of its own new dwellings, including tenant purchases.
        builder=buy[(buy>=self.original_units)&(self.owner[buy]==COOP)] if cfg.auction else []
        builder_sales=int(paid[builder].sum())
        self.development+=builder_sales
        retired,recovered=exchange.discharge(self,np.flatnonzero(sold),paid[sold])
        if self.journal:
            for j in np.flatnonzero(takes):
                u=h.unit[j]
                self.journal.contract(u,"tenant",paid[u],h.loan[j],forced=bool(forced[u]))
            for u in np.flatnonzero(coop):
                self.journal.contract(u,"buyout",paid[u],forced=True)
        self.owner[coop] = COOP
        self.owner[buy] = SELF
        self.record(h,"sales")
        after = self.portfolios()
        pending = exposure(self,cap,rules.get("consolidated",False))
        if int((before-after).sum())!=int(sold.sum()):
            raise ArithmeticError("Inconsistent transfers of residential title")
        cash_in = int(paid[coop].sum())
        if int(earned.sum())+int(paid[~corporate].sum()) != int(down.sum())+new_loan+cash_in:
            raise ArithmeticError("Unfunded property transfer")
        return takes, dict(builderSales=builder_sales,saleDebt=retired,saleRecovery=recovered,forced=int(forced.sum()), buyouts=int(forced[buy].sum()), coop=int(coop.sum()),
                           cooperativeCost=cash_in, purchases=int(takes.sum()), issued=new_loan,
                           purchaseEligible=int(can.sum()),purchaseApplicants=len(candidates),
                           cheaperToBuy=int((can & (monthly_cost < self.rent[h.unit])).sum()),
                           down=int(down.sum()), sellers=int(paid.sum()), proceeds=int(earned.sum()),
                           unsold=int(residual.sum()-coop.sum()),excess=pending,creditDenied=refused,
                           deadline=self.deadline, privateSales=int(paid[private].sum()))

    def expand(self,h,rng,rules):
        """Bid for listed titles, constrained by cash, expected yield and law."""
        if self.conditions.auction:
            return exchange.auction(self,h,rng,rules)
        listings = np.flatnonzero((self.owner==PRIVATE) & (rng.get(self.ids,"offer to chains",100)<12))
        stock = self.portfolios()
        cap = rules.get("cap")
        group = portfolio(self,rules.get("consolidated",False))
        combined = totals(group,stock,self.n)
        start = int(self.balance.sum())
        acquired = np.zeros(self.n,dtype=np.int64)
        # Maintenance reserve depends on the portfolio. Household investors keep
        # a year of essential expenses. No numerical cap on private holdings.
        book = self.company_values()-self.balance+self.admin_due
        cash = np.maximum(0, self.balance-book//80-self.admin_due)
        investments = np.bincount(self.investor[self.investor>=0],minlength=len(h.live))
        room = h.cash-h.adults*13200-h.kids*6900-h.arrears-getattr(h,"committed",0)
        candidates = np.flatnonzero(h.live & (h.adults>0) & (room>0))
        investors = candidates[h.investor[candidates]] if hasattr(h,"investor") else np.array([],dtype=int)
        priority = rng.get(listings,"portfolio bids",2**32)
        order = np.argsort(rng.get(listings,"portfolio listings",2**32))
        private_cost = private_sale = private_count = offers = 0
        demand = np.zeros(len(self.owner),bool)
        for j in order:
            unit = listings[j]
            price = int(self.price[unit])
            seller = self.investor[unit]
            # Expected net rent must cover the opportunity cost of capital and
            # management. Only bids that can actually settle exert price pressure.
            net_bp = self.rent[unit]*12*5800//price
            firms = (cash>=price) & (net_bp > 230 + 2*np.sqrt(stock+acquired))
            if cap is not None:
                firms &= combined[group] < cap
            commercial = np.flatnonzero(firms)
            retail = investors[(room[investors]>=price) & (investors!=seller) &
                               (h.unit[investors]!=unit) & (net_bp>250+10*investments[investors])]
            count_bids = len(commercial)+len(retail)
            if not count_bids:
                continue
            offers+=count_bids
            if self.journal:
                self.journal.contract(unit,"listed",price,bids=count_bids,reserve=price)
            demand[unit] = count_bids > 1
            index = priority[j] % count_bids
            if index < len(commercial):
                buyer = commercial[index]
                self.owner[unit] = buyer
                self.investor[unit] = -1
                cash[buyer] -= price
                self.balance[buyer] -= price
                acquired[buyer] += 1
                combined[group[buyer]] += 1
            else:
                buyer = retail[index-len(commercial)]
                self.investor[unit] = buyer
                room[buyer] -= price
                h.cash[buyer] -= price
                investments[buyer] += 1
                private_count += 1
                private_cost += price
            if seller>=0:
                h.cash[seller] += price
                private_sale += price
                investments[seller] -= 1
        self.price[demand] += self.price[demand]//100
        self.acquired += acquired
        if not np.array_equal(self.portfolios(),stock+acquired) or (self.balance<0).any():
            raise ArithmeticError("Unmatched corporate purchases")
        return dict(acquired=int(acquired.sum()),acquisitionCost=start-int(self.balance.sum()),
                    privateCost=private_cost, privateProceeds=private_sale, investorPurchases=private_count,
                    contested=int(demand.sum()),newSold=0,newProceeds=0,offers=offers,
                    investorIssued=0,premium=0,listed=len(listings))

    def settle(self,h,rng,rules):
        """Clear housing and ordinary bills, then invest discretionary cash."""
        title = self.title(h)
        owner = h.live & (title==SELF)
        tenant = h.live & ~owner & (title!=FREE)
        occupied = h.unit
        rent = tenant*self.rent[occupied]*12
        upkeep = owner*self.price[occupied]//80
        interest = h.loan*5//100
        amort = np.where(h.term>0,(h.loan+h.term-1)//np.maximum(1,h.term),0)
        due = rent+upkeep+amort+interest
        living = h.adults*13200+h.kids*6900-getattr(h,"basics",0)
        expense = due+living+h.arrears
        short = np.maximum(0,expense-h.cash)
        draw = np.minimum(h.fund,short)
        h.cash += draw
        h.fund -= draw
        principal = np.minimum(amort,np.maximum(0,h.cash-interest))
        h.loan -= principal
        h.term = np.where(h.loan==0,0,np.maximum(1,h.term-(principal==amort)))
        expense -= amort-principal
        h.arrears = np.maximum(0,expense-h.cash)
        paid = np.minimum(expense,h.cash)
        h.cash -= paid
        h.stress = (h.arrears>0) | (principal<amort)
        share = np.minimum(rent,paid)
        self.rent_paid, self.principal_paid = share, principal
        self.interestPaid = np.minimum(interest,paid)
        self.billsPaid = paid-share-principal-self.interestPaid
        corp = h.live & (title>=0)
        net = totals(title[corp],share[corp],self.n)*58//100
        self.balance += net
        dividends = net*30//100
        held = self.controller>=0
        self.balance[held] -= dividends[held]
        np.add.at(h.cash,self.controller[held],dividends[held])
        saving = 9+16*getattr(h,"savers",0)//np.maximum(1,h.adults)
        contribution = np.maximum(0,h.cash-18000-getattr(h,"committed",0))*saving//100
        if self.conditions.planning:
            contribution = planning.save(h,draw,contribution)
        h.cash -= contribution
        h.fund += contribution
        # A private lessor receives net cash only for rent actually paid.
        active = tenant & (self.investor[occupied]>=0)
        personal = share[active]*58//100
        np.add.at(h.cash,self.investor[occupied[active]],personal)
        self.propertyIncome = totals(self.investor[occupied[active]],personal,len(h.live))
        np.add.at(self.propertyIncome,self.controller[held],dividends[held])
        cooperative = tenant & (title==COOP)
        retained = int(share[cooperative].sum())*58//100
        self.development += retained
        # Vacancies still cost the owners money. For occupied units the 42%
        # operating share of rent already includes ordinary maintenance.
        vacant = np.ones(len(self.owner),bool)
        vacant[h.unit[h.live]] = False
        costs = self.price//80
        managed = vacant & (self.owner>=0)
        charge = totals(self.owner[managed],costs[managed],self.n)
        commercial_cost = np.minimum(self.balance,charge)
        self.balance -= commercial_cost
        managed = vacant & (self.investor>=0)
        charge = totals(self.investor[managed],costs[managed],len(h.cash))
        household_cost = np.minimum(h.cash,charge)
        self.vacancyPaid = household_cost
        h.cash -= household_cost
        h.arrears += charge-household_cost
        h.stress |= h.arrears>0
        coop_cost = min(self.development,int(costs[vacant & (self.owner==COOP)].sum()))
        self.development -= coop_cost
        business=exchange.service(self,h)
        # A lender repossesses after two consecutive principal shortfalls.
        # The family keeps occupancy as a tenant. The recovered asset is sold
        # outside at a discount. No second collection from the household.
        h.late = np.where(principal<amort,h.late+1,0)
        failed = (h.late>=2) & owner
        repaid = np.minimum(self.price[occupied[failed]]*85//100,h.loan[failed])
        repossessed = int(h.loan[failed].sum())
        auction = int((self.price[occupied[failed]]*85//100).sum())
        residual = np.maximum(0,self.price[occupied[failed]]*85//100-h.loan[failed])
        self.foreclosureCash = np.zeros_like(h.cash)
        self.foreclosureCash[failed] = residual
        h.cash[failed] += residual
        interest_paid = int(np.minimum(interest,paid).sum())
        retained_interest = interest_paid if self.conditions.funding else 0
        self.credit += int(principal.sum()+repaid.sum())+retained_interest
        if self.journal:
            for u in occupied[failed]:
                self.journal.contract(u,"foreclosure",self.price[u]*85//100)
        self.owner[occupied[failed]] = PRIVATE
        h.loan[failed] = h.term[failed] = h.late[failed] = 0
        self.rent[occupied[failed]] = self.ask[occupied[failed]]
        self.record(h,"foreclosure")
        # Vacancies exert downward pressure on market offers. The ceiling applies
        # only to existing leases. A new lease starts at the independent ask.
        occupied_units = np.zeros(len(self.owner),bool)
        occupied_units[h.unit[tenant]] = True
        self.ask += self.ask*np.where(occupied_units,np.where(self.owner>=0,330,180),
                                        np.where(self.owner==SELF,100,-250))//10000
        self.ask = np.maximum(self.ask,1)
        growth = np.minimum(rules.get("rent_growth",10000),np.where(self.owner>=0,330,180))
        self.rent += occupied_units*self.rent*growth//10000
        self.rent[~occupied_units] = self.ask[~occupied_units]
        # House prices react to the stock of substitute homes in this district.
        # Common location shocks remain uncertain, even to well-informed buyers.
        empties = count(self.zone[vacant],self.districts)
        vacancy_bp = empties*10000//np.maximum(1,count(self.zone,self.districts))
        pressure = np.rint(320*np.tanh((400-vacancy_bp)/400)).astype(int)
        self.price += self.price*(rng.get(self.ids,"house prices",901)-420+
                                  pressure[self.zone]-vacant*210)//10000
        self.price = np.maximum(1,self.price)
        charge = owed = 0
        cap = rules.get("cap")
        consolidated = rules.get("consolidated",False)
        if self.deadline is not None and rng.year >= self.deadline and "cap" in rules:
            owed,penalty = penalties(self,cap,consolidated)
            self.balance -= penalty
            charge = int(penalty.sum())
        grouped = totals(control_groups(self),self.portfolios(),self.n)
        direct = exposure(self,cap,False)
        visible = exposure(self,cap,True)
        combined = int(np.maximum(0,grouped-cap).sum()) if cap is not None else 0
        return dict(**business,visibleExcess=visible,groupLargest=int(grouped.max()),directExcess=direct,groupExcess=combined,
                    hiddenBySplit=combined-direct,consolidated=consolidated,capValue=cap,
                    complianceDue=owed,unpaidCompliance=owed-charge,netRent=int(net.sum()), amortized=int(principal.sum()), privateRent=int(personal.sum()),
                    retainedRent=retained, coopVacancy=coop_cost, firmVacancy=int(commercial_cost.sum()),
                    privateVacancy=int(household_cost.sum()),
                    mortgageInterest=interest_paid,mortgageRetained=retained_interest,
                    mortgageRecovered=int(repaid.sum()),defaults=int(failed.sum()), written=repossessed, auction=auction, liquidation=int(residual.sum()),
                    bankLoss=repossessed-int(repaid.sum()), complianceFines=charge, invested=int(contribution.sum()), dividends=int(dividends[held].sum()),
                    rents=int(share.sum()), rentMean=round(float(rent[tenant].mean())/12,2) if tenant.any() else None,
                    stressed=int((h.live & h.stress).sum()), paid=int(paid.sum()))

    def check(self,h,cap,excess=0,consolidated=False):
        chain(self)
        if (self.facility<0 or (self.lien<0).any() or np.any((self.lien>0)&(self.owner<0))
                or np.any((self.instalment<=0)&(self.lien>0))):
            raise ArithmeticError("Invalid corporate collateral")
        units = h.unit[h.live]
        if (len(units)!=len(np.unique(units)) or np.any(h.region[h.live]!=self.zone[units])
                or np.any((h.loan>0)&((self.title(h)!=SELF)|~h.live))
                or (cap is not None and exposure(self,cap,consolidated)!=excess)
                or self.pool<0 or self.development<0 or self.credit<0 or np.any(self.balance<0)
                or np.any((self.investor>=0)&((self.owner!=PRIVATE)|~h.live[self.investor]))
                or np.any(~h.live[self.controller[self.controller>=0]])):
            raise ArithmeticError("Invalid title, mortgage, controller or duplicate occupancy")
