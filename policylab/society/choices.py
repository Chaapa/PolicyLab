"""One annual priority per adult. Use only lagged experience and local observations."""
import numpy as np

from .property import totals
from . import planning, goals, childcare, care_market
from .calendar import Calendar
from .outlook import Outlook

CAREER, TRAIN, SAVE, RENTAL, FOUND, CIVIC = range(6)
PLANS = ("Работа", "Обучение", "Сбережения", "Арендный бизнес", "Своё дело", "Политика")


def initialize(p, idx, rng):
    for key, limit in (("ambition",101),("honesty",101),("horizon",5),("trade",3)):
        getattr(p,key)[idx] = rng.get(p.id[idx],key,limit) + (key=="horizon")
    p.plan[idx] = -1


class Decisions:
    def __init__(self, p, rng):
        for key in ("ambition","honesty","horizon","trade","plan","experience","wage"):
            setattr(p,key,np.zeros_like(p.id))
        initialize(p,slice(None),rng)
        self.memory = np.zeros((len(p.id),len(PLANS)),float)
        self.scores = self.past = self.social = None

    def begin(self, family, rng, wage_floor=None):
        p,h,b = family.p,family.h,family.units
        cfg = family.conditions
        idx = np.flatnonzero(p.alive & (p.age>=18))
        self.idx = idx
        self.previous = p.plan.copy()
        self.previous_wage = p.wage.copy()
        self.prior_wealth = family.wealth()
        self.previous_firms = h.business.copy()
        self.previous_units = np.bincount(b.investor[b.investor>=0],minlength=len(h.live))
        home = p.home[idx]
        ids = p.id[idx]
        area = h.region[home]
        if len(p.id)>len(self.memory):
            self.memory = np.pad(self.memory,((0,len(p.id)-len(self.memory)),(0,0)))
        self.past = self.memory[idx].copy()
        # One other adult from this district, observed before anybody chooses.
        social = np.zeros_like(self.past)
        self.contact = np.full(len(idx),-1)
        for k in range(family.layout.size):
            loc = np.flatnonzero(area==k)
            if len(loc)<2:
                continue
            order = loc[np.argsort(rng.get(ids[loc],"neighbour",2**40),kind="stable")]
            peer = idx[np.roll(order,1)]
            ok = self.previous[peer]>=0
            self.contact[order[ok]] = peer[ok]
            social[order[ok],self.previous[peer[ok]]] = p.experience[peer[ok]] * cfg.peers/100
        self.social = social
        risk, ambition = p.risk[idx]/1000, p.ambition[idx]/100
        years = np.minimum(p.horizon[idx],np.maximum(1,80-p.age[idx]))
        self.years = years
        family.calendar = Calendar(family,idx) if cfg.timeHours else None
        if family.calendar and cfg.careMode:
            care_market.arrange(family.calendar,family,rng,wage_floor)
        elif family.calendar and (cfg.nurseryHours or cfg.nannyHours):
            childcare.arrange(family.calendar,family,rng)
        surplus = h.cash[home]-h.arrears[home]-h.adults[home]*13200-h.kids[home]*6900
        stress = h.stress[home]
        # Only local asking rents, prices and last year's sector conditions are public.
        yield_bp, values = np.zeros(family.layout.size), np.zeros(family.layout.size)
        for k in range(family.layout.size):
            properties = b.zone==k
            if properties.any():
                values[k] = np.median(b.price[properties])
                yield_bp[k] = np.median(b.ask[properties]*12*5800/b.price[properties])
        signals = family.plants.signals()
        local = signals[area,p.trade[idx]]
        importance = (100-p.habit[idx])/100
        # The horizon discounts a delayed gain in skills or equity. No future
        # wage, enforcement draw or political result enters an expected score.
        skill_value = (1-0.8**years)*(1-p.craft[idx]/130)
        wealth = np.divide(surplus,np.maximum(1,values[area]))
        scores = np.stack((
            48+18*stress+12*p.work[idx]+8*ambition+local*8,
            11+65*skill_value+20*importance+18*~p.work[idx]-9*stress,
            35+20*(1-risk)+12*stress+7*(wealth<.35),
            2+years*5+19*risk+(yield_bp[area]-250)/6+8*np.tanh(wealth-1),
            -10+years*4+22*ambition+22*risk+local*16+12*~p.work[idx],
            -11+38*ambition+13*(h.harmed[home]>0)+12*(p.honesty[idx]/100)+12*p.union[idx],
        ),axis=1)
        inertia = (np.arange(len(PLANS))[None,:]==self.previous[idx,None])*p.habit[idx,None]/8
        # The exploration draw is fixed for an individual, year and alternative.
        noise = np.stack([rng.get(ids,"opportunity",5001,j)/100-25 for j in range(len(PLANS))],axis=1)
        scores += inertia+noise
        scores[surplus<1200,TRAIN] = -np.inf
        scores[surplus<values[area]*.6,RENTAL] = -np.inf
        scores[surplus<10000,FOUND] = -np.inf
        scores[p.barred[idx]>rng.year,CIVIC] = -np.inf
        self.prior = scores
        ordinary = scores+self.past+social
        self.strategy = np.zeros_like(ordinary)
        if cfg.planning:
            pressure = planning.begin(family,rng.year,idx,years)
            self.strategy[:,SAVE] = 34*pressure
            self.strategy[:,RENTAL] = self.strategy[:,FOUND] = -12*pressure
            self.strategy[:,TRAIN] = 6*(pressure==0)
            if cfg.planning==2:
                goals.begin(family,idx)
                top = h.topGoal[home]
                self.strategy[:,TRAIN] += 24*(top==goals.SCHOOL+1)
                self.strategy[:,CAREER] += 16*(top==goals.HOME+1)
                self.strategy[:,SAVE] += 12*(top==goals.BUFFER+1)
                blocked = (h.schoolBudget[home]<1200)|(p.age[idx]>=65)|(p.craft[idx]>=100)
                scores[blocked,TRAIN] = ordinary[blocked,TRAIN] = -np.inf
        self.outlook = None
        self.time_cost = 0
        if cfg.outlook and family.calendar:
            self.outlook = Outlook(family,idx,ordinary+self.strategy,TRAIN)
            self.time_cost = np.zeros_like(ordinary)
            self.time_cost[:,TRAIN] = -self.outlook.penalty
        self.scores = ordinary+self.strategy+self.time_cost
        selected = self.scores.argmax(axis=1)
        plan_choices = int(((ordinary+self.time_cost).argmax(axis=1)!=selected).sum())
        p.plan[:] = -1
        p.plan[idx] = selected
        self.changes = int(((self.previous[idx]>=0)&(self.previous[idx]!=selected)).sum())
        self.influenced = int(((scores+self.strategy+self.time_cost).argmax(axis=1)!=selected).sum())
        self.copied = int(((scores+self.past+self.strategy+self.time_cost).argmax(axis=1)!=selected).sum())
        # Save a year's essential expenses before spending. Several adults
        # may draw from one account, so tuition is cleared in a joint queue.
        study = idx[selected==TRAIN]
        paid = np.zeros(len(h.live),dtype=np.int64)
        self.trained = np.zeros(len(p.id),bool)
        for j in study[np.argsort(rng.get(p.id[study],"course queue",2**32))]:
            i = p.home[j]
            if cfg.planning==2 and paid[i]+1200>h.schoolBudget[i]:
                continue
            if h.cash[i]-h.arrears[i]-13200*h.adults[i]-6900*h.kids[i]>=1200:
                if family.calendar and not family.calendar.enroll(j):
                    continue
                h.cash[i] -= 1200
                paid[i] += 1200
                self.trained[j] = True
        self.paid = paid
        if family.calendar:
            family.calendar.assign(family)
        if cfg.planning==2:
            h.schoolOut = paid
        students = np.flatnonzero(self.trained)
        sector = signals[h.region[p.home[students]]].argmax(axis=1)
        self.changed_trade = int((p.trade[students]!=sector).sum())
        points = 2+rng.get(p.id[students],"course outcome",5)
        if family.calendar and cfg.courseScale:
            # One random rounding threshold per learner, shared by all course lengths.
            scaled = points*min(80,cfg.studyHours)
            points = scaled//40+(rng.get(p.id[students],"course fraction",40)<scaled%40)
        self.course = students,sector,points
        if not family.calendar:
            self.complete(p)
        h.investor = totals(home,(selected==RENTAL).astype(int),len(h.live))>0
        h.savers = totals(home,(selected==SAVE).astype(int),len(h.live))
        return dict(tuition=int(paid.sum()),trainees=len(students),retrained=self.changed_trade,
                    planChoices=plan_choices,priorityChanges=self.changes,learnedChoices=self.influenced,peerChoices=self.copied,
                    strategies=np.bincount(selected,minlength=len(PLANS)).tolist())

    def complete(self,p):
        students,sector,points = self.course
        p.trade[students] = sector
        growth = np.minimum(100-p.craft[students],points)
        self.gain = growth
        p.craft[students] += growth
        p.potential[students] += growth*410

    def close(self, family, year):
        p,h,b = family.p,family.h,family.units
        idx = self.idx
        home, choice = p.home[idx],p.plan[idx]
        now = family.wealth()
        units = np.bincount(b.investor[b.investor>=0],minlength=len(h.live))
        progress = np.tanh((now[home]-self.prior_wealth[home])/40000)
        wage_growth = np.tanh((p.wage[idx]-self.previous_wage[idx])/18000)
        elected = np.isin(idx,family.oversight.seats)
        venture = family.plants.started[home]>0
        gain = (h.business[home]-self.previous_firms[home]-family.plants.invested[home])
        feedback = np.choose(choice,(
            12*np.where(p.work[idx],1,-1)+9*wage_growth,
            7*np.where(self.trained[idx],1,-1)+15*wage_growth,
            14*progress-6*h.stress[home],
            14*np.sign(units[home]-self.previous_units[home])+9*progress-6,
            np.where(venture,24*np.tanh(gain/10000),-8),
            np.where(elected,23,-5)-16*(p.barred[idx]>year),
        ))
        reward = np.clip(np.rint(feedback),-30,30).astype(int)
        p.experience[idx] = reward
        alpha = family.conditions.learning/100
        self.memory[idx,choice] += alpha*(reward-self.memory[idx,choice])

    def election(self,family,elected,year):
        """Learn the outcome after the seats have actually been filled."""
        p = family.p
        participants = np.flatnonzero(p.alive & (p.plan==CIVIC))
        if not len(participants):
            return
        score = np.where(np.isin(participants,elected),23,-5)-16*(p.barred[participants]>year)
        change = score-p.experience[participants]
        self.memory[participants,CIVIC] += family.conditions.learning/100*change
        p.experience[participants] = score
        profile = family.history[-1]["profile"]
        if profile and profile["decision"] and profile["decision"]["plan"]==CIVIC:
            profile["decision"]["reward"] = int(p.experience[family.subject])

    def profile(self, p, i):
        if self.scores is None or p.plan[i]<0:
            return None
        row = np.searchsorted(self.idx,i)
        peer = self.contact[row]
        def points(v):
            return [round(float(x),2) if np.isfinite(x) else None for x in v[row]]
        return dict(plan=int(p.plan[i]),prior=int(self.previous[i]),sector=int(p.trade[i]),
                    ambition=int(p.ambition[i]),honesty=int(p.honesty[i]),risk=round(float(p.risk[i]/10),1),
                    years=int(self.years[row]),wage=int(p.wage[i]),employed=bool(p.work[i]),
                    contact=None if peer<0 else int(p.id[peer]),training=bool(self.trained[i]),
                    reward=int(p.experience[i]),scores=points(self.scores),base=points(self.prior),
                    memory=points(self.past),social=points(self.social),strategy=points(self.strategy),
                    **(dict(timeCost=points(self.time_cost),outlook=self.outlook.record(row)) if self.outlook else {}))
