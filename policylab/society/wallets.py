"""Annual personal savings, a two-round withdrawal queue and finite insurance.

A resident keeps one fixed-term deposit across household changes. Death and
emigration release the claim before estate or departure settlement.
All individual amounts are whole dollars, bank books remain in cents.
"""
import numpy as np

from ..state.markets import Random
from .funding import apportion
from .ownership import totals

FIELDS = ("depositors","placed","rushClaims","rushPaid","rushQueued","depositLoss","claimedCover",
          "coverPaid","uninsuredLoss","saversHit","depositYield")


def prorate(funds,claims,ties):
    return apportion(min(max(0,int(funds)),int(claims.sum())),claims,ties)


class Wallets:
    def __init__(self,family):
        self.insurance = family.conditions.insurancePool*family.original
        self.pressure = np.zeros(3,dtype=np.int64)
        self.shutdown = 0
        self.cohort = np.array([],dtype=int)
        self.returned = np.array([],dtype=bool)
        self.preferred = Random(family.seed,0,2026)

        p = family.p
        p.savings = np.zeros_like(p.id)
        p.savingsBank = np.zeros_like(p.id)
        p.due = np.zeros_like(p.id)

    def start_year(self,family):
        p = family.p
        bank = family.plants.market.system
        self.openDeposits = bank.deposits.copy()
        self.openReserves = bank.reserves.copy()
        self.opening = totals(p.savingsBank,p.savings,3)
        self.released = np.zeros(3,dtype=np.int64)
        if np.any(bank.reserves-bank.notes*100<100*self.opening):
            raise ArithmeticError("Unfunded January carry")

    def release(self,family,mask):
        p,h = family.p,family.h
        a = np.flatnonzero(mask & (p.savings>0))
        if not len(a):
            return
        bank = family.plants.market.system
        money = totals(p.savingsBank[a],p.savings[a],3)
        bank.deposits -= 100*money
        bank.reserves -= 100*money
        self.released += money
        np.add.at(h.cash,p.home[a],p.savings[a])
        p.savings[a] = p.due[a] = 0

    def open(self,family,rng):
        h,p,cfg = family.h,family.p,family.conditions
        bank = family.plants.market.system
        self.adults = idx = np.flatnonzero(p.alive & (p.age>=18))
        self.home = home = p.home[idx]
        self.ids = ids = p.id[idx]
        self.ties = rng.get(ids,"account queue",2**40)
        # Keep the primary relationship while the bank can accept deposits.
        first = self.preferred.get(ids,"savings bank",3)
        active = ~bank.closed & (bank.capital>0)
        self.bank = np.full(len(idx),-1,dtype=np.int64)
        for offset in range(3):
            candidate = (first+offset)%3
            take = (self.bank<0)&active[candidate]
            self.bank[take] = candidate[take]

        protected = h.adults*13200+h.kids*6900+h.arrears+getattr(h,"committed",0)
        room = np.maximum(0,h.cash-protected)
        self.carried = p.savings[idx].copy()
        held = self.carried>0
        self.bank[held] = p.savingsBank[idx[held]]
        if np.any(held & (~active[self.bank] | (p.due[idx]<rng.year))):
            raise ArithmeticError("Expired or unavailable deposit")
        self.fresh = np.where((self.bank>=0)&~held,np.minimum(cfg.accountLimit,
                              room[home]//(2*h.adults[home])),0)
        self.placed = self.carried+self.fresh
        self.due = np.where(held,p.due[idx],(self.fresh>0)*(rng.year+cfg.depositYears-1))
        self.year = rng.year
        h.cash -= totals(home,self.fresh,len(h.live))
        self.by = [np.flatnonzero((self.bank==k)&(self.placed>0)) for k in range(3)]
        amounts = np.array([self.placed[a].sum() for a in self.by],dtype=np.int64)
        new = np.array([self.fresh[a].sum() for a in self.by],dtype=np.int64)
        if not np.array_equal(amounts,self.opening-self.released+new):
            raise ArithmeticError("Unmatched personal renewals")
        self.initialNotes = bank.notes.copy()
        bank.deposits += new*100
        bank.reserves += new*100
        # January secondary market at par. Only ordinary external paper changes
        # hands. Total principal, payment dates and the treasury stay unchanged.
        old = family.history[-1]
        outside = old.get("regularDebt",0)-int(bank.notes.sum()) if cfg.funding else 0
        self.bought = prorate(outside,amounts*np.array([20,40,60])//100,np.arange(3))
        bank.notes += self.bought
        self.withdraw(family,rng)
        if (np.any(h.cash<0) or np.any(bank.reserves<bank.notes*100)
                or np.any(bank.reserves+bank.credit!=bank.capital+bank.deposits)):
            raise ArithmeticError("Unbalanced savings placement")

    def withdraw(self,family,rng):
        from .crisis import conditions
        cfg,p,h = family.conditions,family.p,family.h
        bank = family.plants.market.system
        depth = conditions(cfg,rng.year)["shock"]
        risk = p.risk[self.adults]
        draw = rng.get(self.ids,"bank news",10000)
        follow = rng.get(self.ids,"second queue",10000)
        self.wave = np.zeros_like(self.ids)
        self.early = np.zeros_like(self.placed)
        self.liquid = np.maximum(0,(bank.reserves-bank.notes*100)//100)
        self.firstPaid = np.zeros(3,dtype=np.int64)
        for k,a in enumerate(self.by):
            if not len(a):
                self.pressure[k] = 0
                continue
            # News is current, the queue signal is last year's. Neither uses
            # the December default, future wages or the insurance settlement.
            signal = min(100,depth+int(self.pressure[k])//2)
            fear = 35+(1000-risk[a])//25+15*(self.placed[a]>cfg.insuredLimit)+10*h.stress[self.home[a]]
            initial = draw[a] < cfg.panic*signal*fear//100
            crowd = int(initial.sum())*100//len(a)
            later = (~initial)&(follow[a]<cfg.panic*crowd)
            self.wave[a] = initial+2*later
            cash = int(self.liquid[k])
            for wave in (1,2):
                queue = a[self.wave[a]==wave]
                paid = prorate(cash,self.placed[queue],self.ties[queue])
                self.early[queue] = paid
                amount = int(paid.sum())
                if wave==1:
                    self.firstPaid[k] = amount
                cash -= amount
                bank.reserves[k] -= amount*100
                bank.deposits[k] -= amount*100
            requested = int(self.placed[a][initial|later].sum())
            self.pressure[k] = 100*(requested-int(self.early[a].sum()))//max(1,requested)
        h.cash += totals(self.home,self.early,len(h.live))
        self.outstanding = self.placed-self.early
        self.requested = np.where(self.wave>0,self.placed,0)

    def mature(self,family,books):
        """Other settlement balances are senior. A shortfall is absorbed once."""
        cfg,h = family.conditions,family.h
        bank = family.plants.market.system
        self.loss = np.zeros_like(self.placed)
        self.interest = np.zeros_like(self.placed)
        self.carry = np.zeros_like(self.placed)
        for k,a in enumerate(self.by):
            claims = self.outstanding[a]
            # Share a negative equity balance only after any recapitalization.
            # Round the shortfall up to a whole dollar, limited by principal.
            self.loss[a] = prorate((-int(bank.capital[k])+99)//100,claims,self.ties[a])
            if bank.capital[k]>0 and not bank.closed[k] and not books[k]["injection"]:
                # Up to 1% on unwithdrawn principal, funded only by coupons.
                capacity = min(books[k]["coupon"],int(bank.capital[k])-1)//100
                self.interest[a] = prorate(capacity,claims//100,self.ties[a])
            short = int(self.loss[a].sum())
            reward = int(self.interest[a].sum())
            owed = int(claims.sum())
            # A queued or impaired deposit closes in December even before its due date.
            if bank.capital[k]>0 and not bank.closed[k]:
                keep = (self.due[a]>self.year)&(self.wave[a]==0)
                self.carry[a] = np.where(keep,claims,0)
            released = owed-int(self.carry[a].sum())
            bank.reserves[k] -= 100*(released-short+reward)
            bank.deposits[k] -= 100*released
            bank.capital[k] += 100*(short-reward)
        self.principal = self.outstanding-self.loss-self.carry
        p = family.p
        p.savings[self.adults] = self.carry
        p.savingsBank[self.adults] = np.where(self.carry>0,self.bank,0)
        p.due[self.adults] = np.where(self.carry>0,self.due,0)
        self.next = totals(p.savingsBank,p.savings,3)
        self.claim = np.minimum(self.loss,cfg.insuredLimit)
        initial = self.insurance
        self.covered = prorate(initial,self.claim,self.ties)
        self.insurance -= int(self.covered.sum())
        self.net = self.loss-self.covered
        h.cash += totals(self.home,self.principal+self.covered+self.interest,len(h.live))
        if (np.any(self.loss>self.outstanding) or np.any(self.covered>self.claim)
                or np.any(self.early>self.requested) or np.any(self.net<0)
                or not np.array_equal(self.placed,self.early+self.principal+self.covered+self.net+self.carry)
                or np.any(bank.reserves<100*self.next) or np.any(bank.deposits<100*self.next)
                or np.any(bank.reserves<0) or np.any(bank.deposits<0)
                or np.any(bank.reserves+bank.credit!=bank.capital+bank.deposits)):
            raise ArithmeticError("Unbalanced personal accounts")
        for k,a in enumerate(self.by):
            b = books[k]
            def cents(values):
                return 100*int(values[a].sum())
            b.update(capital=int(bank.capital[k]),reserves=int(bank.reserves[k]),deposits=int(bank.deposits[k]),
                     originalNotes=100*int(self.initialNotes[k]),purchasedNotes=100*int(self.bought[k]),
                     openReserves=int(self.openReserves[k]),openMoney=int(self.openDeposits[k]),
                     saverOpening=100*int(self.opening[k]),estateExit=100*int(self.released[k]),
                     saverNew=cents(self.fresh),saverCarry=cents(self.carry),
                     clients=len(a),saverStart=cents(self.placed),queueCash=100*int(self.liquid[k]),
                     firstClaims=100*int(self.placed[a][self.wave[a]==1].sum()),
                     laterClaims=100*int(self.placed[a][self.wave[a]==2].sum()),
                     firstPaid=100*int(self.firstPaid[k]),withdrawn=cents(self.early),
                     rushCount=int((self.wave[a]>0).sum()),pendingCount=int((self.requested[a]>self.early[a]).sum()),
                     depositRecovery=cents(self.principal),writeDown=cents(self.loss),policyClaims=cents(self.claim),
                     insurance=cents(self.covered),saverYield=cents(self.interest),saverHarm=int((self.net[a]>0).sum()))
        example = None
        if self.placed.any():
            j = int(np.argmax(self.net)) if self.net.any() else int(np.argmax(self.requested-self.early))
            if not self.placed[j]:
                j = int(np.argmax(self.carry if self.carry.any() else self.placed))
            example = dict(household=int(self.home[j])+1,**self.record(j))
        # Follow the same household budget IDs that had a deposit at the first total shutdown.
        active = totals(self.home,self.placed>0,len(h.live))>0
        if not self.shutdown and bank.closed.all():
            self.shutdown = self.year
            self.cohort = np.flatnonzero(active)
            self.returned = np.zeros(len(self.cohort),bool)
        back = active[self.cohort] & (self.year>self.shutdown)
        self.returned |= back
        return dict(returnYear=self.shutdown,returnBase=len(self.cohort),
                    returnPresent=int(h.live[self.cohort].sum()),returnSavers=int(back.sum()),
                    returnEver=int(self.returned.sum()),depositors=int((self.placed>0).sum()),placed=int(self.placed.sum()),accountCase=example,
                    depositOpening=int(self.opening.sum()),releasedEarly=int(self.released.sum()),
                    newDeposits=int(self.fresh.sum()),locked=int(self.carry.sum()),depositYears=cfg.depositYears,
                    retainedSavers=int((self.carried>0).sum()),lockedSavers=int((self.carry>0).sum()),
                    rushPeople=int((self.wave>0).sum()),waiting=int((self.requested>self.early).sum()),
                    rushClaims=int(self.requested.sum()),rushPaid=int(self.early.sum()),
                    rushQueued=int((self.requested-self.early).sum()),matured=int(self.principal.sum()),
                    depositLoss=int(self.loss.sum()),depositYield=int(self.interest.sum()),
                    insuredLimit=cfg.insuredLimit,claimedCover=int(self.claim.sum()),coverPaid=initial-self.insurance,
                    coverStart=initial,coverLeft=self.insurance,uninsuredLoss=int(self.net.sum()),
                    saversHit=int((self.net>0).sum()))

    def record(self,j):
        return dict(person=int(self.ids[j]),bank=int(self.bank[j])+1,placed=int(self.placed[j]),
                     carried=int(self.carried[j]),fresh=int(self.fresh[j]),locked=int(self.carry[j]),due=int(self.due[j]),
                     wave=int(self.wave[j]),early=int(self.early[j]),principal=int(self.principal[j]),
                     loss=int(self.loss[j]),interest=int(self.interest[j]),claim=int(self.claim[j]),
                     paid=int(self.covered[j]),net=int(self.net[j]))

    def profile(self,home):
        return [self.record(j) for j in np.flatnonzero(self.home==home)]
