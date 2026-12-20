"""Dollar bridge from last December's net worth to this December, for every ID."""
import numpy as np

from .ownership import totals


def stocks(f):
    h,b = f.h,f.units
    # Account balances, the rental deposit and reserves are separate assets.
    return dict(cash=h.cash.copy(),security=h.security.copy(),fund=h.fund.copy(),
                savings=f.deposits() if f.wallets else np.zeros_like(h.cash),
                business=h.business.copy(),dwelling=np.where(h.live,b.equity(h)+h.loan,0),
                investments=b.interests(h),mortgage=-h.loan,arrears=-h.arrears)


def liquid(f):
    h = f.h
    return h.cash+h.security+h.fund+f.deposits()


class YearBook:
    def __init__(self,f):
        self.live = f.h.live.copy()
        self.start = stocks(f)
        self.opening = f.wealth()
        self.money = liquid(f)

    def roster(self,f):
        n = len(f.h.live)-len(self.live)
        if n:
            self.live = np.pad(self.live,(0,n))
            self.opening = np.pad(self.opening,(0,n))
            self.money = np.pad(self.money,(0,n))
            self.start = {k:np.pad(v,(0,n)) for k,v in self.start.items()}
        self.flows = dict(transitions=liquid(f)-self.money)

    def income(self,f,wages,returns):
        h = f.h
        if f.conditions.incomeLink:
            self.flows["continuedOther"] = f.other_income
        self.flows.update(wages=wages,pensions=f.pension,tax=-h.assessed,grants=f.grants,
                          tuition=-f.decisions.paid,returns=returns,market=-f.plants.spending,
                          ownerPay=h.businessPay,venture=-f.plants.invested)

    def close(self,f):
        h,b,w = f.h,f.units,f.wallets
        self.end = stocks(f)
        self.closing = f.wealth()
        self.current = h.live.copy()
        self.flows.update(bills=-b.billsPaid,rent=-b.rent_paid,principal=-b.principal_paid,
                          interest=-b.interestPaid,rentIncome=b.propertyIncome,
                          vacancy=-b.vacancyPaid,foreclosure=b.foreclosureCash)
        if w:
            for field,amount in (("depositInterest",w.interest),("depositLoss",-w.loss),("insurance",w.covered)):
                self.flows[field] = totals(w.home,amount,len(h.live))
        for k in ("business","dwelling","investments","mortgage","arrears"):
            self.flows[k] = self.end[k]-self.start[k]
        self.delta = self.closing-self.opening
        error = self.delta-sum(self.flows.values())
        if (np.any(error) or not np.array_equal(sum(self.start.values()),self.opening)
                or not np.array_equal(sum(self.end.values()),self.closing)):
            raise ArithmeticError(f"Unmatched family net worth, max difference {np.abs(error).max()}")
        matched = self.live & self.current
        gains = matched & (self.delta>0)
        losses = matched & (self.delta<0)
        def example(mask):
            return self.record(int(np.argmax(np.where(mask,np.abs(self.delta),-1)))) if mask.any() else None
        return dict(startWealth=int(self.opening.sum()),endWealth=int(self.closing.sum()),
                    wealthChange=int(self.delta.sum()),wealthError=int(np.abs(error).sum()),
                    matchedHomes=int(matched.sum()),gained=int(gains.sum()),fell=int(losses.sum()),
                    unchanged=int((matched & (self.delta==0)).sum()),
                    newNegative=int((matched & (self.opening>=0) & (self.closing<0)).sum()),
                    negative=int((self.current & (self.closing<0)).sum()),
                    riseCase=example(gains),dropCase=example(losses),lastHome=len(self.current))

    def record(self,i):
        if i<0 or i>=len(self.current) or not (self.current[i] or self.live[i]):
            return None
        def values(table):
            return {k:int(arr[i]) for k,arr in table.items()}
        return dict(household=int(i+1),opened=bool(self.live[i]),active=bool(self.current[i]),
                    opening=int(self.opening[i]),closing=int(self.closing[i]),change=int(self.delta[i]),
                    start=values(self.start),end=values(self.end),flows=values(self.flows))
