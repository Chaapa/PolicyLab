"""Worker–owner agreements and procurement favours. No synthetic cash injections."""
from dataclasses import dataclass

import numpy as np

from ..state.industry import allocate


class Procurement:
    """One year of contract eligibility. A preference can only redistribute existing lots."""

    def __init__(self, firms, contacts, bans, year, seats):
        self.posts = len(seats)
        position = {person:i for i,person in enumerate(seats) if person>=0}
        self.slots = np.full(firms,-1,int)
        self.preferred = np.zeros(firms,bool)
        self.excluded = np.zeros(firms,bool)
        self.extra = np.zeros(firms,dtype=np.int64)
        self.unfilled = 0
        for company,until in bans.items():
            self.excluded[company] = until>=year
        if len(set(contacts.values()))!=len(contacts):
            raise ArithmeticError("Duplicate procurement mandate")
        for company,person in contacts.items():
            if person in position and not self.excluded[company]:
                self.preferred[company] = True
                self.slots[company] = position[person]

    def __call__(self, sellers, demand, stock, order, price):
        eligible = np.where(self.excluded[sellers],0,stock)
        available = min(demand,int(eligible.sum()))
        self.unfilled += (demand-available)*price
        normal = allocate(available,eligible,order)
        priority = self.preferred[sellers]
        if not available or not priority.any():
            return normal
        # The same inventory clears again without priority as a within-month control.
        # An office can steer only its own share. Vacancies and unused authority
        # stay in the regular tender. Integer lots rotate with the monthly draw.
        share,left = divmod(available,self.posts)
        rotation = int(order[0]) % self.posts
        capacity = share+((self.slots[sellers]+rotation)%self.posts<left)
        reserved = np.minimum(eligible,capacity)*priority
        delivered = reserved+allocate(available-int(reserved.sum()),eligible-reserved,order)
        self.extra[sellers] += np.maximum(0,delivered-normal)*priority*price
        return delivered


@dataclass
class Deals:
    actor: np.ndarray
    partner: np.ndarray
    firm: np.ndarray
    amount: np.ndarray
    payroll: np.ndarray
    wages: np.ndarray
    repeated: np.ndarray


def funded_contracts(connections,owners,cash,payment):
    """Dividends can already have gone to child support. Share one remaining wallet."""
    available = {}
    funded = []
    for deal in connections:
        j = deal[1]
        home = owners[j]
        balance = available.get(home,int(cash[home]))
        payment[j] = min(int(payment[j]),max(0,balance))
        if payment[j]:
            available[home] = balance-int(payment[j])
            funded.append(deal)
    return funded


class Shadow:
    def __init__(self):
        # Permanent plant IDs and person indices survive moves and changes of office.
        self.contacts = {}
        self.bans = {}

    def open(self, family, year):
        p = family.p
        seats = family.oversight.seats
        incumbent = np.where((seats>=0)&p.alive[seats],seats,-1)
        self.bans = {j:y for j,y in self.bans.items() if y>=year}
        return Procurement(len(family.plants.f.id),self.contacts,self.bans,year,incumbent)

    def match(self, family, rng, office, signal, fine, ban, debar, check):
        """Both sides decide using current income, enforcement and previous outcomes."""
        p,h,a,cfg = family.p,family.h,family.plants,family.conditions
        if not hasattr(a,"tenders") or not cfg.citizen or not (cfg.payrollRisk or cfg.contractRisk):
            z = np.empty(0,dtype=np.int64)
            return Deals(z,z,z,z,z.astype(bool),z,z.astype(bool))
        adults = np.flatnonzero(p.alive & (p.age>=18) & (office<0))
        representative = np.full(len(h.live),len(p.id),int)
        np.minimum.at(representative,p.home[adults],adults)
        owners = np.where(a.lead>=0,representative[a.lead],len(p.id))
        eligible = (owners<len(p.id)) & ~a.f.closed
        owner = np.minimum(owners,len(p.id)-1)
        deterrent = 1+signal*(1+check/100)*(1+fine/100)
        def appetite(j):
            return ((.2+1.6*p.risk[j]/1000)*(1.7-1.4*p.honesty[j]/100)
                    * (1+.5*h.stress[p.home[j]]+.35*(p.illegal[j]>0))/(1+p.record[j]))

        # Employee wages were paid through the monthly books. A portion of actual
        # tax is retained, with a fee to the owner. Never pay the gross wage twice.
        workers = np.flatnonzero((p.employer>=0) & (office<0) & p.alive)
        firms = p.employer[workers]
        household = p.home[workers]
        contact = p.hiddenEmployer[workers]==firms+1
        previous = np.bincount(firms[contact],minlength=len(a.f.id))>0
        offers = rng.get(a.f.id,"payroll offer",10000)<1600*cfg.payrollRisk/100*appetite(owner)*(1+previous)/deterrent
        demand = 2600*cfg.citizen/100*appetite(workers)*(1+1.5*contact)/deterrent
        agrees = rng.get(p.id[workers],"payroll choice",10000)<demand
        selected = (eligible[firms] & offers[firms] & agrees & (a.lead[firms]!=household))
        share = 10+rng.get(p.id[workers],"undeclared fraction",31)
        wage = a.local_wages[workers]*share//100
        # Allocate the family's income tax across earners in proportion to gross income.
        saved = h.income_tax[household]*wage//np.maximum(1,h.gross[household])
        selected &= saved>=3
        workers,firms,wage,saved,contact = (x[selected] for x in (workers,firms,wage,saved,contact))

        # A contractor needs a filled public order, a willing principal with dividends
        # and a distinct incumbent. One contact per tendering firm and office in a year.
        officials = np.flatnonzero(office>=0)
        dividends = a.dividends-np.where(a.second>=0,a.dividends*30//100,0)
        # Tenders are in cents. A transfer uses at most 5% of the settled order
        # and a quarter of the primary owner’s distributed dollars.
        payment = np.minimum(a.tenders//2000,dividends//4)
        price = deterrent+signal*debar/3
        interested = rng.get(a.f.id,"tender offer",10000)<2200*cfg.contractRisk/100*appetite(owner)/price
        bids = np.flatnonzero(eligible & interested & (payment>0))
        bids = bids[np.argsort(rng.get(bids,"tender meeting",2**40),kind="stable")]
        accepts = rng.get(p.id[officials],"tender choice",10000)<(
            1700*cfg.official/100*appetite(officials)/(deterrent+signal*ban/4))
        officials = officials[accepts]
        officials = officials[np.argsort(rng.get(p.id[officials],"tender candidate",2**40),kind="stable")]
        prior = set(officials.tolist())
        connections = []
        # Continuing relationships have first refusal. No contact survives lost office.
        new = []
        for j in bids:
            known = self.contacts.get(int(j))
            if known in prior and p.home[known]!=a.lead[j]:
                connections.append((known,j,True))
                prior.remove(known)
            else:
                new.append(j)
        remaining = (i for i in officials if i in prior)
        for i,j in zip(remaining,new):
            if p.home[i]!=a.lead[j]:
                connections.append((i,j,False))
        connections = funded_contracts(connections,a.lead,h.cash,payment)
        corrupt = np.array([x[0] for x in connections],dtype=int)
        providers = np.array([x[1] for x in connections],dtype=int)
        recurring = np.array([x[2] for x in connections],dtype=bool)
        companies = np.r_[firms,providers]
        return Deals(np.r_[workers,corrupt],owner[companies],companies,np.r_[saved,payment[providers]],
                     np.arange(len(companies))<len(workers),np.r_[wage,np.zeros(len(providers),int)],
                     np.r_[contact,recurring])

    def close(self, p, deals, proved, year, debar):
        self.contacts = {}
        p.hiddenEmployer.fill(0)
        for i,j,work,guilty in zip(deals.actor,deals.firm,deals.payroll,proved):
            if work:
                if not guilty:
                    p.hiddenEmployer[i] = j+1
            elif guilty:
                if debar:
                    self.bans[int(j)] = year+debar
            else:
                self.contacts[int(j)] = int(i)
