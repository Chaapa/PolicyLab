"""Physical dwellings keep their district and unit ID when the occupants change.

All amounts after the handoff from the monthly engine are whole 2026 USD.
"""

import numpy as np

SELF, COOP, PRIVATE, FREE = -2, -1, -3, -4
COMPANIES = ("Пик", "Кедр", "Меридиан", "Каньон", "Атлас", "Меза", "Кварц", "Река")


def count(keys, n):
    return np.bincount(keys, minlength=n)


def totals(keys, values, n):
    out = np.zeros(n, dtype=np.int64)
    np.add.at(out, keys, values)
    return out


class Properties:
    def __init__(self, world, h, rng):
        a, l = world.h, world.l
        n = len(a.id)
        h.unit = np.arange(n)
        self.n = len(COMPANIES)
        # Model statewide chains by grouping whole local portfolios, not single leases.
        group = np.searchsorted([25,40,52,61,68,73,77,80], rng.get(l.id, "portfolio",100), side="right")
        group[group == self.n] = PRIVATE
        occupied = a.landlord >= 0
        vacant = l.units-count(a.landlord[occupied], len(l.id))
        extra = np.repeat(l.id,vacant)
        tenure = np.select([a.tenure <= 2, a.tenure == 4, occupied],
                           [SELF,FREE,group[a.landlord]],default=COOP)
        self.owner = np.r_[tenure, group[extra]]
        self.zone = np.r_[h.region,l.region[extra]]
        self.rent = np.r_[np.where(occupied,a.rent//100,np.maximum(800,a.home_cost//100)),l.ask[extra]].clip(400,4700)
        self.price = (self.rent*164 + rng.get(self.ids,"location premium",65000)).clip(85000,900000)
        # Rent-free households have a right of occupancy, not title.
        h.loan = (a.tenure==1)*self.price[:n]*(25+rng.get(a.id,"mortgage ltv",56))//100
        h.term = (a.tenure==1)*(8+rng.get(a.id,"term",23))
        h.security = a.deposit//100
        self.controller = np.full(self.n,-1,dtype=int)
        self.balance = np.zeros(self.n,dtype=np.int64)
        self.proceeds = self.balance.copy()
        self.acquired = self.balance.copy()
        for i in range(self.n):
            block = np.flatnonzero(group==i)
            if len(block):
                self.controller[i] = world.register.lessor[block[l.units[block].argmax()]]
                self.balance[i] = max(0,int(l.balance[block].sum()//100))
        self.start = self.portfolios()
        self.total_built = 0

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
        return self.balance + totals(self.owner[ids], self.price[ids], self.n)

    def release(self,h,idx):
        """Sell an owner-occupied unit to the outside pool and release security."""
        u = h.unit[idx]
        sale = self.equity(h)[idx]
        h.cash[idx] += sale+h.security[idx]
        h.loan[idx] = h.term[idx] = h.security[idx] = 0
        self.owner[u[np.isin(self.owner[u],(SELF,FREE))]] = COOP
        return int(sale.sum())

    def place(self,h,new,regional):
        # Match only to actual vacancies. A new cooperative unit is built when a
        # new family cannot find space locally. Moving does not create dwellings.
        self.total_new = 0
        left = np.ones(len(self.owner),bool)
        left[h.unit[h.live]] = False
        for zone in range(3):
            vacancies = np.flatnonzero(left & (self.zone[:len(left)]==zone))
            incoming = new[h.region[new]==zone]
            more = len(incoming)-len(vacancies)
            if more>0:
                rent = int(regional[zone])
                vacancies = np.r_[vacancies,len(left)+self.total_new+np.arange(more)]
                self.total_new += more
                self.owner = np.r_[self.owner,np.full(more,COOP)]
                self.rent = np.r_[self.rent,np.full(more,rent)]
                self.price = np.r_[self.price,np.full(more,rent*174)]
                self.zone = np.r_[self.zone,np.full(more,zone)]
            h.unit[incoming] = vacancies[:len(incoming)]
        h.live[new] = True
        self.total_built += self.total_new

    def migrate(self,h,rng,regional):
        tenants = h.live & (self.title(h)!=SELF) & (self.title(h)!=FREE)
        target = (h.region+1+rng.get(h.key,"destination",2))%3
        pressure = (self.rent[h.unit] > np.asarray(regional)[target]) + 2*(h.arrears>0)
        applicants = tenants & (rng.get(h.key,"relocate",1000) < 16+24*pressure)
        vacant = np.ones(len(self.owner),bool)
        vacant[h.unit[h.live]] = False
        moved = np.zeros(len(h.live),bool)
        for zone in range(3):
            units = np.flatnonzero(vacant & (self.zone==zone))
            rows = np.flatnonzero(applicants & (target==zone))
            order = np.argsort(rng.get(h.key[rows],"move order",2**32))
            win = rows[order[:len(units)]]
            h.cash[win] += h.security[win]
            h.security[win] = 0
            h.unit[win] = units[:len(win)]
            h.region[win] = zone
            moved[win] = True
        return moved

    def sales(self,h,rng,rules):
        """A tenant bid has priority. The residual buyer is an external cooperative."""
        owner = self.title(h)
        values = self.price[h.unit]
        can = (h.live & (owner!=SELF) & (owner!=FREE) & (h.adults>0) &
               (h.cash+h.security >= values//10+3500) & (h.arrears==0) &
               (h.gross*32 >= values*8))
        willing = rng.get(h.key,"buy home",10000)
        before = self.portfolios()
        cap = rules.get("cap")
        forced = np.zeros(len(self.owner),bool)
        if cap is not None:
            bid = np.zeros(len(self.owner),bool)
            bid[h.unit[can & (willing<6700)]] = True
            for i,n in enumerate(before):
                if n>cap:
                    stock = np.flatnonzero(self.owner==i)
                    rank = np.lexsort((rng.get(stock,"order of sale",2**32),~bid[stock]))
                    forced[stock[rank[:n-cap]]] = True
        takes = can & (willing < np.where(forced[h.unit],6700,240))
        buy = h.unit[takes]
        down = values[takes]//10
        h.cash[takes] += h.security[takes]-down
        h.security[takes] = 0
        h.loan[takes] = values[takes]-down
        h.term[takes] = 30
        new_loan = int(h.loan[takes].sum())
        paid = np.zeros(len(self.owner),dtype=np.int64)
        paid[forced] = self.price[forced]*9//10
        paid[buy] = self.price[buy]
        corporate = self.owner>=0
        sold = corporate & (paid>0)
        earned = totals(self.owner[sold],paid[sold],self.n)
        self.balance += earned
        self.proceeds += earned
        coop = forced.copy()
        coop[buy] = False
        self.owner[coop] = COOP
        self.owner[buy] = SELF
        after = self.portfolios()
        if (cap is not None and np.any(after>cap)) or int((before-after).sum())!=int(sold.sum()):
            raise ArithmeticError("Inconsistent transfers of residential title")
        cash_in = int(paid[coop].sum())
        if int(earned.sum())+int(paid[~corporate].sum()) != int(down.sum())+new_loan+cash_in:
            raise ArithmeticError("Unfunded property transfer")
        return takes, dict(forced=int(forced.sum()), buyouts=int(forced[buy].sum()), coop=int(coop.sum()),
                           cooperativeCost=cash_in, purchases=int(takes.sum()), issued=new_loan,
                           down=int(down.sum()), sellers=int(paid.sum()), proceeds=int(earned.sum()))

    def expand(self,rng,rules):
        """Compete for a rotating pool of private listings with accumulated funds."""
        listings = np.flatnonzero((self.owner==PRIVATE) & (rng.get(self.ids,"offer to chains",100)<12))
        stock = self.portfolios()
        available = np.maximum(0,rules.get("cap",len(self.owner))-stock)
        start = int(self.balance.sum())
        acquired = np.zeros(self.n,dtype=np.int64)
        # Bound acquisitions by a capital reserve, use a common lottery for bidders.
        cash = self.balance//3
        bids = rng.get(listings,"portfolio bids",2**32)
        order = np.argsort(rng.get(listings,"portfolio listings",2**32))
        for j in order:
            unit = listings[j]
            price = self.price[unit]
            bidders = np.flatnonzero((available>0)&(cash>=price)&(stock>0))
            if not len(bidders):
                continue
            buyer = bidders[bids[j]%len(bidders)]
            self.owner[unit] = buyer
            cash[buyer] -= price
            self.balance[buyer] -= price
            available[buyer] -= 1
            acquired[buyer] += 1
        self.acquired += acquired
        if not np.array_equal(self.portfolios(),stock+acquired):
            raise ArithmeticError("Unmatched corporate purchases")
        return dict(acquired=int(acquired.sum()),acquisitionCost=start-int(self.balance.sum()))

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
        living = h.adults*13200+h.kids*6900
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
        corp = h.live & (title>=0)
        net = totals(title[corp],share[corp],self.n)*58//100
        self.balance += net
        dividends = net*30//100
        held = self.controller>=0
        self.balance[held] -= dividends[held]
        np.add.at(h.cash,self.controller[held],dividends[held])
        contribution = np.maximum(0,h.cash-18000)*14//100
        h.cash -= contribution
        h.fund += contribution
        growth = np.minimum(rules.get("rent_growth",10000),np.where(self.owner>=0,330,180))
        self.rent += (self.owner!=SELF)*self.rent*growth//10000
        self.price += self.price*(rng.get(self.ids,"house prices",901)-295)//10000
        return dict(amortized=int(principal.sum()), invested=int(contribution.sum()), dividends=int(dividends[held].sum()),
                    rents=int(share.sum()), rentMean=round(float(rent[tenant].mean())/12,2) if tenant.any() else None,
                    stressed=int((h.live & h.stress).sum()), paid=int(paid.sum()))

    def check(self,h,cap):
        units = h.unit[h.live]
        if (len(units)!=len(np.unique(units)) or np.any(h.region[h.live]!=self.zone[units])
                or np.any((h.loan>0)&((self.title(h)!=SELF)|~h.live))
                or (cap is not None and self.portfolios().max()>cap)
                or np.any(~h.live[self.controller[self.controller>=0]])):
            raise ArithmeticError("Invalid title, mortgage, controller or duplicate occupancy")
