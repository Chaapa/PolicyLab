"""Local party lists and roll calls by individual residents of the simulated region."""
import numpy as np

from ..state.markets import Random
from .choices import CIVIC
from .property import count

PARTIES = ("Солидарность","Соседи","Свободный рынок")
DISTRICT_WEIGHT = .49
PERSONAL_WEIGHT = .39


def seats(votes, places):
    """Largest remainder, deterministic tie break. Each district fills all seats."""
    x = np.asarray(votes,dtype=float)
    if not x.sum():
        x = np.ones(len(x))
    quotas = x*places/x.sum()
    result = np.floor(quotas).astype(int)
    extra = np.argsort(result-quotas,kind="stable")[:places-result.sum()]
    result[extra] += 1
    return result


class Slates:
    """Rank the candidates once. Group-removal comparisons reuse the same lists."""

    def __init__(self, family, idx, districts, affinity, rng):
        p, offices = family.p, family.oversight
        self.layout = layout = family.layout
        self.idx, self.rng = idx, rng
        self.previous = offices.seats.copy()
        self.labels = offices.parties.copy()
        self.area = np.r_[*[np.repeat(np.arange(layout.size),layout.seats(chamber))
                           for chamber in ("house","first","second")], -1]
        # An adult's initial political inclination persists across birthdays and moves.
        lean = Random(family.seed,1).get(p.id[idx],"party preference",10001)/10000-.5
        lean += affinity-.04 + .085*np.sign(2-p.affiliation[idx])*(p.affiliation[idx]>0)
        bloc = np.where(lean>.17,0,np.where(lean<-.17,2,1))
        eligible = p.alive & (p.age>=18) & (p.barred<=rng.year)
        valid = (self.previous>=0) & eligible[self.previous]
        self.previous[~valid] = -1
        # Sitting members retain their party while in office.
        bloc[np.searchsorted(idx,self.previous[valid])] = self.labels[valid]
        self.bloc = bloc
        self.supporters = count(bloc,len(PARTIES))
        self.renew = np.zeros(len(valid),bool)
        if (rng.year-2026)%2==0:
            split = layout.house+sum(layout.seats("first"))
            self.renew[:layout.house] = True
            if (rng.year-2026)%4==0:
                self.renew[layout.house:split] = True
                self.renew[-1] = True
            if rng.year==2026 or (rng.year-2026)%4==2:
                self.renew[split:-1] = True
        eligible[self.previous[valid & ~self.renew]] = False
        # Past votes in line with constituents help incumbents in the next primary.
        rank = (p.plan[idx]==CIVIC)*90 + .52*p.ambition[idx]+.18*p.craft[idx]
        rank += rng.get(p.id[idx],"candidates",10000)/100 + 35*p.mandate[idx]
        rank += 32*(p.tenure[idx]>0) - 14*p.record[idx]
        order = np.argsort(-rank,kind="stable")
        order = order[eligible[idx[order]]]
        self.by_party = [idx[order[bloc[order]==j]] for j in range(len(PARTIES))]
        groups = districts*len(PARTIES)+bloc
        sorted_order = order[np.argsort(groups[order],kind="stable")]
        bounds = count(groups[order],layout.size*len(PARTIES)).cumsum()[:-1]
        self.lists = np.split(idx[sorted_order],bounds)

    def form(self, p, splits, governor):
        """Keep unexpired terms and replace vacancies from the appropriate list."""
        labels = self.labels.copy()
        holders = self.previous.copy()
        holders[self.renew] = -1
        start = 0
        for split in splits:
            for quotas in split:
                end = start+int(quotas.sum())
                if end>start and self.renew[start]:
                    labels[start:end] = np.repeat(np.arange(len(PARTIES)),quotas)
                start = end
        labels[-1] = governor
        if holders[-1]<0 and len(self.by_party[governor]):
            holders[-1] = self.by_party[governor][0]
        open_seats = np.flatnonzero(holders[:-1]<0)
        groups = self.area[open_seats]*len(PARTIES)+labels[open_seats]
        for k in np.unique(groups):
            slots = open_seats[groups==k]
            pool = self.lists[k]
            chosen = pool[pool!=holders[-1]][:len(slots)]
            holders[slots[:len(chosen)]] = chosen
        filled = holders[holders>=0]
        if len(filled)!=len(np.unique(filled)):
            raise ArithmeticError("Two offices held by the same person")
        return Delegation(self,p,holders,labels)

    def commit(self, p, offices, elected):
        p.affiliation[self.idx] = self.bloc+1
        p.tenure[:] = 0
        p.tenure[elected.people] = elected.tenure
        offices.seats, offices.parties = elected.holders,elected.labels


class Delegation:
    """Index adult-level preferences by officeholder. Vacancies cannot cast votes."""

    def __init__(self, slates, p, holders, labels):
        self.holders, self.labels = holders,labels
        self.slot = np.flatnonzero(holders>=0)
        self.people = holders[self.slot]
        self.row = np.searchsorted(slates.idx,self.people)
        self.party = labels[self.slot]
        self.area = slates.area[self.slot]
        self.size = slates.layout.size
        self.ids = p.id[self.people]
        self.tenure = p.tenure[self.people]+1
        self.house = self.slot<slates.layout.house
        self.senate = ~self.house & (self.slot<len(holders)-1)
        self.executive = self.slot==len(holders)-1
        self.bribed = p.bribed[self.people]
        self.committee = np.zeros(len(self.people),bool)
        size = min(slates.layout.committee,int(self.house.sum()))
        quotas = seats(count(self.party[self.house],len(PARTIES)),size)
        rank = Random(slates.rng.seed,1).get(self.ids,"committee seniority",1000)+self.tenure*100
        for k,n in enumerate(quotas):
            pool = np.flatnonzero(self.house & (self.party==k))
            self.committee[pool[np.argsort(-rank[pool],kind="stable")[:n]]] = True

    def roll(self, rng, opinion, districts, platform, alliance, discipline, pressure, illicit, key, sponsor=None):
        """The same legislator casts the committee and floor vote on one proposal."""
        weights = count(self.party[~self.executive],len(PARTIES))
        bloc = np.isin(self.party,alliance)
        agreement = np.average(platform[alliance],weights=weights[alliance]) if weights[alliance].sum() else 0.
        line = np.where(bloc,.66*platform[self.party]+.34*agreement,platform[self.party])
        support = opinion.sum()/max(1,len(opinion))
        population = count(districts,self.size)
        local = np.bincount(districts,weights=opinion,minlength=self.size)/np.maximum(1,population)
        # A senator may finish a term after moving out of the original district.
        mandate = np.r_[np.where(population,local,support),support][self.area]
        personal = opinion[self.row]
        party = line*discipline/100
        payment = self.bribed*illicit
        probability = np.clip(.50+DISTRICT_WEIGHT*(mandate-.5)+PERSONAL_WEIGHT*(personal-.5)+party+pressure+payment,0.,1.)
        if sponsor is not None:
            probability[self.ids==sponsor] = 1.
        draw = rng.get(self.ids,"roll call "+key,10000)/10000
        yes = draw<probability
        by_party = [count(self.party[mask & yes],len(PARTIES)).tolist()
                    for mask in (self.committee,self.house,self.senate)]
        committee,lower,upper = map(sum,by_party)
        result = dict(committee=committee,lower=lower,upper=upper,partyYes=by_party,
                      signed=bool(yes[self.executive].any()),
                      illicitPressure=round(100*float(payment.sum())/max(1,len(payment)),3))
        return result, dict(yes=yes, district=mandate, personal=personal, line=party,
                            payment=payment, probability=probability, draw=draw)

    def record(self, votes):
        if votes is None:
            return [dict(seat=int(slot+1),person=int(self.ids[i]),party=int(self.party[i]),
                         district=int(self.area[i]),tenure=int(self.tenure[i]),committee=bool(self.committee[i]))
                    for i,slot in enumerate(self.slot)]
        return [dict(seat=int(slot+1),person=int(self.ids[i]),party=int(self.party[i]),
                     district=int(self.area[i]),tenure=int(self.tenure[i]),committee=bool(self.committee[i]),
                     **{k:bool(v[i]) if k=="yes" else round(float(v[i])*100,3)
                        for k,v in votes.items() if k!="district"},
                     support=round(float(votes["district"][i])*100,3)) for i,slot in enumerate(self.slot)]

    def feedback(self, p, votes, steps=None):
        """Remember public campaign positions or votes on reached stages only."""
        seen = np.ones(len(self.people),bool)
        if steps is not None:
            reached = {s["name"] for s in steps}
            seen = (self.committee | (self.house & ("Палата" in reached)) |
                    (self.senate & ("Сенат" in reached)) | (self.executive & ("Подпись губернатора" in reached)))
        alignment = (votes["district"]-.5)*np.where(votes["yes"],2,-2)
        ids = self.people[seen]
        p.mandate[ids] = .55*p.mandate[ids]+.45*alignment[seen]
