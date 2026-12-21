"""Synthetic electoral institutions. No real donor, poll, party or candidate data."""
from itertools import combinations
import numpy as np

from ..state.markets import Random
from ..state.policy import BASE
from ..state.regions import ACTIVE
from .property import SELF, FREE, count
from .choices import CIVIC
from .assembly import PARTIES, Slates, seats
from .agenda import nominate
from .debate import ballot
from .law import awards
from .rent_aid import assess
from .ownership import portfolio, declared, totals

CHANNELS = ("campaign","lobby","media","union")
ACTORS = ("Наниматели жилья","Профсоюз","Компании жилья","Другие работодатели","Собственники жилья","Редакции")
# Campaign shares by party, not seat weights.
ALLOC = np.array([[54,39,7],[68,24,8],[6,22,72],[9,25,66],[15,49,36],[23,49,28]])


def bargain(house,senate,platform):
    """Smallest feasible alliance, breaking ties by proximity and then margin."""
    choices = []
    for n in (1,2,3):
        for group in combinations(range(3),n):
            h,s = house[list(group)].sum(),senate[list(group)].sum()
            if h>house.sum()//2 and s>senate.sum()//2:
                choices.append(((n,float(np.ptp(platform[list(group)])),-int(h+s)),group))
        if choices:
            return list(min(choices)[1])


def passage(committee,house,senate,signed,ballot,yes,cast,layout=ACTIVE.layout):
    checks = []

    def step(name,value,need):
        ok = bool(value>=need)
        checks.append(dict(name=name,value=int(value),need=int(need),ok=ok))
        return ok

    ok = (step("Комитет",committee,layout.committee//2+1) and step("Палата",house,layout.house//2+1)
          and step("Сенат",senate,layout.senate//2+1))
    if ok and ballot:
        ok = step("Референдум",yes,cast//2+1)
    elif ok and not step("Подпись губернатора",int(signed),1):
        ok = (step("Повторно · Палата",house,(2*layout.house+2)//3)
              and step("Повторно · Сенат",senate,(2*layout.senate+2)//3))
    return bool(ok), checks


def stakes(family,terms,idx):
    """Direction and intensity vary with the concrete proposal and exposure."""
    p,h,b = family.p,family.h,family.units
    home = p.home[idx]
    kind = b.title(h)[home]
    renter = (kind!=SELF)&(kind!=FREE)
    owner = kind==SELF
    member = p.union[idx]
    scale = np.zeros(len(idx))
    actor = np.zeros(6)
    strength = 0.
    for k,v in terms.items():
        if k.endswith(("_below","_target")) or k in ("phase","startYear","endYear","consolidated"):
            continue
        if k in ("oversight","fine","audit","ban","crosscheck","debar"):
            size = np.clip((v-getattr(family.conditions,k))/max(1,getattr(family.conditions,k)),-1.,1.)
            harmed = h.harmed[home]>0
            scale += (.08+.23*harmed-.30*(p.record[idx]>0))*size
            actor += np.array([.50,.62,-.25,-.20,.40,.65])*size
        elif k=="cap":
            labels = portfolio(b,terms.get("consolidated"))
            stock = totals(labels,b.start,b.n)
            size = float(np.maximum(stock-v,0).sum())/max(1,stock.sum())
            affected = (kind>=0) & (stock[labels[kind.clip(0)]]>v)
            scale += (renter*.19+affected*.16-owner*.10)*size
            actor += np.array([1.,.51,-1.,-.37,-.31,.15])*size
        elif k=="rent_growth":
            size = max(0.,min(1,(330-v)/330))
            scale += (renter*.43-owner*.08)*size
            actor += np.array([1,.65,-1,-.38,-.24,.23])*size
        elif k in ("business","sharing","hiring"):
            owner_firm = h.business[home]>0
            employed = p.employer[idx]>=0
            if k=="business":
                size = np.clip((v-BASE.business)/600,-1,1)
                scale += (.04-.25*owner_firm)*size
            elif k=="sharing":
                size = min(1,v/3000)
                scale += (.32*employed-.29*owner_firm)*size
            else:
                size = -min(1,v/500)
                scale += (.055-.18*owner_firm-.08*employed)*size
            actor += np.array([.22,.72,-.34,-.81,-.12,.11])*size
        elif k=="wage":
            size = min(1,(v-BASE.wage)/750)
            scale += (p.work[idx]*.15+(p.potential[idx]<v*18)*.22-(h.business[home]>0)*.20)*size
            actor += np.array([.56,1,-.35,-1,-.18,.13])*size
        elif k=="campaign":
            size = max(.1,1-v/(len(idx)*30+1))
            scale += (.09-.2*(h.business[home]>0))*size
            actor += np.array([.52,-.4,-1,-1,.27,-.67])*size
        elif k=="rent_aid":
            # Use current contracts and income, never the future appropriation.
            weight = np.minimum(1,assess(family,terms).claim[home]/3600)
            size = min(1,v/300)
            scale += .41*weight-.10*size
            actor += np.array([.78,.73,-.35,-.65,-.27,.14])*size
        elif k in ("child","senior","dividend"):
            size = min(1,v/300)
            eligible = {"child":h.kids[home]>0,"senior":p.age[idx]>=65,"dividend":np.ones(len(idx),bool)}[k]
            weight = awards(family,terms,k)[home]/max(1,v*12)
            scale += (.41*eligible*weight-.1)*size
            actor += np.array([.78,.73,-.35,-.65,-.27,.14])*size
        elif k=="inherit":
            size = min(1,v/1800)
            scale += (.10-.06*(h.origin[home]-2)-.14*(h.inherited[home]>0))*size
            actor += np.array([.65,.42,-.75,-.53,-.82,.18])*size
        else:  # income tax
            size = np.clip((v-BASE.income)/300,-1,1)
            scale += (.06-h.gross[home]/600000)*size
            actor += np.array([.37,.19,-.52,-.78,-.47,.05])*size
        strength += size
    direction = np.sign(strength)
    platform = np.array([.29,.033,-.31])*direction*(.46+.54*min(abs(strength),1))
    actor[5] += np.clip(np.mean(scale)*2 if len(idx) else 0,-.22,.22)
    return scale.clip(-.4,.4),actor.clip(-1,1),platform,renter,owner,member


class Politics:
    def __init__(self):
        self.cohorts = [None,None]
        self.governor = None
        self.last = None
        self.positions = {}
        self.statutes = []

    def laws(self,year):
        return {key:value for key,value,start,end in self.statutes if start<=year<=end}

    def learn(self,key,opinion,slates):
        # Members move their party line gradually, following their own base.
        members = slates.supporters
        totals = np.bincount(slates.bloc,weights=opinion-.5,minlength=len(PARTIES))
        target = .50*totals/np.maximum(1,members)
        prior = self.positions.get(key,np.zeros(len(PARTIES)))
        self.positions[key] = .68*prior+.32*target

    def session(self,family,proposal,year,channels,active=False,details=True,formal=False,applied=None,
                *,observe_vote=None,preview=False):
        if (preview or observe_vote is not None) and proposal is None:
            raise ValueError("A roll call requires a proposal")
        p,h,b = family.p,family.h,family.units
        idx = np.flatnonzero(p.alive & (p.age>=18))
        ids,home = p.id[idx],p.home[idx]
        rng = Random(family.seed,1,year)
        # A missing proposal leaves the general election and endogenous agenda intact.
        present = proposal is not None
        rules = proposal["rules"] if present else {}
        delta,stances,platform,renter,owner,member = stakes(family,rules,idx)
        platform = platform+self.positions.get("proposal",0.)
        total = max(1,len(idx))
        center = p.opinion[idx]
        # Prior opinion moves slowly in more habitual voters. The news audience
        # and the size of each contributor pool are re-derived every year.
        base = .502 + delta + .045*h.stress[home] + .018*(p.craft[idx]-55)/45
        # Observed personal exposure, never a generic bonus for passing a bill.
        # Household stress, arrears and victimization form persistent interests.
        if "cap" in rules:
            labels = portfolio(b,rules.get("consolidated"))
            count_by_owner = totals(labels,b.start,b.n)
            stake = np.isin(home, declared(b)[count_by_owner[labels]>rules["cap"]])
            base -= .16*stake
        if "rent_growth" in rules:
            exposed = (b.rent[h.unit[home]]*12 > h.gross[home]*.30) & renter
            base += .09*exposed*(rules["rent_growth"]<330)
        if active and any(k in (rules if applied is None else applied) for k in ("child","senior","dividend","rent_aid","income","wage")):
            base += np.where(h.stress[home],-.09,.02)*np.minimum(1,np.abs(delta)*5)
        scandals = family.oversight.scandals.copy()
        inertia = .17+.36*p.habit[idx]/100
        neutral = center*inertia+(1-inertia)*base
        reach = rng.get(ids,"news",100)<(50+np.minimum(35,p.age[idx]//2))
        employers = (h.business>0)&h.live
        receipts = np.array([np.sum(h.gross[h.live & (b.title(h)!=SELF) & (b.title(h)!=FREE)])//2400,
                        int(member.sum())*130,b.company_values().sum()//1850,
                        (np.sum(h.business[employers])+family.industrial)//580+int(p.work.sum())*9,
                        np.sum(h.cash[h.live & (b.title(h)==SELF)])//2100,reach.sum()*6],dtype=np.int64)
        people = [int(renter.sum()),int(member.sum()),int((b.portfolios()>0).sum()),int(employers.sum()),int(owner.sum()),int(reach.sum())]
        lobby = receipts*27//100
        election = (year-2026)%2==0
        campaign = receipts-lobby if election else receipts*0
        campaign[-1] = lobby[-1] = 0
        in_force = rules if applied is None else applied
        if active and "campaign" in in_force:
            campaign = np.minimum(campaign,in_force["campaign"])
        if not channels["campaign"]:
            campaign[:] = 0
        if not channels["lobby"]:
            lobby[:] = 0
        if not channels["union"]:
            lobby[1] = campaign[1] = 0
        shares = campaign[:,None]*ALLOC//100
        shares[:,1] += campaign-shares.sum(axis=1)
        if np.any(shares.sum(axis=1)+lobby>receipts):
            raise ArithmeticError("Campaign funding exceeds available resources")
        weights = rng.get(ids,"civic conviction",10000)/10000
        turnout_roll = rng.get(ids,"vote",10000)/10000
        draws = np.array([rng.get(ids,"election",10000,slot)/10000 for slot in range(3)])
        districts = h.region[home]
        layout = family.layout
        local = [np.flatnonzero(districts==i) for i in range(layout.size)]
        voter_affinity = .16*(renter*1.-owner*.65)+.04*h.stress[home]-.10*(h.business[home]>0)
        slates = Slates(family,idx,districts,voter_affinity,rng)
        influence = np.tanh(lobby/(total*5))*stances*.087
        # Only the legislator who retained a bribe faces this additional pressure.
        illicit = .34*stances[2]
        campaign_reach = np.tanh(campaign/(total*12))
        persuasion = campaign_reach*stances*.048
        news = .104*stances[-1]*reach if channels["media"] else 0.
        organizing = .12*stances[1]*member if channels["union"] else 0.
        has_union = channels["union"]
        executive = (year-2026)%4==0
        part = (year-2026)//2%2

        def evaluate(off=-1):
            use_union = has_union and off!=1
            signals = persuasion.sum()-(persuasion[off] if off>=0 else 0.)
            exposure = neutral+signals+(news if off!=5 else 0.)+(organizing if use_union else 0.)
            opinion = exposure.clip(.015,.985) if present else np.full(len(idx),.5)
            support = float(opinion.sum()/total)
            eligible = turnout_roll<(.43+.0027*np.minimum(p.age[idx],80)+.15*np.abs(opinion-.5)
                         +.09*member*use_union+.035*owner+.032*(np.abs(signals)>0.02))
            ballots = int(eligible.sum())
            pro = int(((weights<opinion)&eligible).sum())
            pressure = float(influence.sum()-(influence[off] if off>=0 else 0.))
            side = shares.sum(axis=0)-(shares[off] if off>=0 else 0)
            # Spatial platforms and campaign reach affect votes. The upper chamber
            # replaces only one cohort after the initial elections.
            if election:
                affinity = voter_affinity+.11*member*use_union
                funds = .22*np.tanh(side/(total*11))
                utilities = (np.array([.328,.344,.328])+funds)[:,None]+np.array([affinity,affinity*0,-affinity])
                utilities += platform[:,None]*(opinion-.5)*1.8
                if self.governor is not None:
                    utilities[self.governor] += (.12-.65*h.stress[home])
                # Voters see adjudicated cases only. Unobserved misconduct is
                # absent from electoral inputs, including the media channel.
                utilities -= .14*np.tanh(scandals[:,None]/3)*(.5+.5*reach*channels["media"])
                utilities = utilities.clip(.015)
                cum = np.cumsum(utilities/utilities.sum(axis=0),axis=0)
                votes = (draws>=cum[0]).astype(int)+(draws>=cum[1])
                def allocation(k,sizes):
                    return np.array([seats(count(votes[k,j[eligible[j]]],3),s) for j,s in zip(local,sizes)])
                district_house = allocation(0,layout.seats("house"))
                cohorts = list(self.cohorts)
                if part==0 or cohorts[0] is None:
                    cohorts[0] = allocation(1,layout.seats("first"))
                if part==1 or cohorts[1] is None:
                    cohorts[1] = allocation(1,layout.seats("second"))
                pop_vote = count(votes[0,eligible],3)
                governor = int(np.argmax(count(votes[2,eligible],3))) if executive else self.governor
            else:
                district_house = self.house
                governor,cohorts,pop_vote = self.governor,self.cohorts,np.array(self.last["votes"])
            house = district_house.sum(axis=0)
            senate = (cohorts[0]+cohorts[1]).sum(axis=0)
            alliance = bargain(house,senate,platform)
            chamber = slates.form(p,[district_house,*cohorts],governor)
            if present:
                roll,division = chamber.roll(rng,opinion,districts,platform,alliance,family.conditions.discipline,
                                             pressure,0. if off==2 else illicit,"proposal")
                passed,steps = passage(roll["committee"],roll["lower"],roll["upper"],roll["signed"],
                                       proposal["ballot"],pro,ballots,layout)
            else:
                roll,division,passed,steps = {},None,None,[]
            out = dict(year=year,election=election,executive=executive,electorate=len(idx),turnout=ballots,
                support=round(support*100,3),prior=round(float(center.sum()*100/total),3),yes=pro,
                house=house.tolist(),senate=senate.tolist(),votes=pop_vote.tolist(),alliance=alliance,governor=governor,
                **roll,pressure=round(pressure*100,3),passed=passed,checks=steps)
            if not present:
                out.update(support=None,prior=None,yes=None,pressure=None)
            return out,opinion,cohorts,district_house,chamber,division,eligible

        result,opinion,cohorts,district_house,chamber,division,eligible = evaluate()
        if preview or observe_vote is not None:
            snapshot = ballot(result,chamber,division,float(influence.sum()),rules)
            if preview:
                # Read only. No learning, agenda, mandate, office or opinion is committed.
                return snapshot
            observe_vote(snapshot)
        parties = []
        if details and present:
            for i,name in enumerate(ACTORS):
                other = evaluate(i)[0]
                parties.append(dict(name=name,n=people[i],budget=int(receipts[i]),spending=int(campaign[i]),
                     contributions=shares[i].tolist(),lobby=int(lobby[i]),stance=round(float(stances[i]),3),
                     change=round(result["support"]-other["support"],3),seats=result["lower"]-other["lower"],
                     senators=result["upper"]-other["upper"],flip=other["passed"]!=result["passed"],
                     without=other["passed"],decider=other["checks"][-1]["name"],
                     disabled=(i==1 and not has_union) or (i==5 and not channels["media"])))
        result.update(actors=parties, funding=shares.sum(axis=0).tolist(),members=int(member.sum()),totalLobby=int(lobby.sum()),
                      audience=int(reach.sum()) if channels["media"] else 0,active=active)
        result["scandals"] = np.round(scandals,3).tolist()
        result["supporters"] = slates.supporters.tolist()
        result["platform"] = np.round(platform*100,3).tolist()
        result["roster"] = chamber.record(division)
        result["formal"] = formal
        result["current"] = self.laws(year)
        result["initiative"] = None
        if present:
            self.learn("proposal",opinion,slates)
        # Public election positions are visible in every branch, even if the bill
        # never reaches the floor. Keep paired paths identical until implementation.
        if election and present:
            chamber.feedback(p,division)
        self.initiative(family,rules,rng,chamber,slates,idx,districts,eligible,channels,reach,lobby,result)
        slates.commit(p,family.oversight,chamber)
        elected = chamber.people
        result["officeholders"] = len(elected)
        family.decisions.election(family,elected,year)
        result["volunteers"] = int(((p.plan==CIVIC)&p.alive).sum())
        result["volunteersSeated"] = int((p.plan[elected]==CIVIC).sum())
        governor = family.oversight.seats[-1]
        result["governorPerson"] = int(p.id[governor]) if governor>=0 else None
        p.opinion[idx] = opinion
        self.house = district_house
        self.cohorts = cohorts
        self.governor = result["governor"]
        self.last = result
        return result

    def initiative(self,family,rules,rng,chamber,slates,idx,districts,eligible,channels,reach,lobby,result):
        """Preview votes never affect future eligibility or policy."""
        year,p,h = rng.year,family.p,family.h
        home,ids = p.home[idx],p.id[idx]
        total = max(1,len(idx))
        bill = nominate(family,chamber,idx,districts,set(rules)|set(self.laws(year+1)),rng)
        if bill:
            key = bill["key"]
            own,groups,line,*_ = stakes(family,{key:bill["value"]},idx)
            line = line+self.positions.get(key,0.)
            preference = .502+own+.045*h.stress[home]+.018*(p.craft[idx]-55)/45
            if channels["media"]:
                preference += .104*groups[-1]*reach
            if channels["union"]:
                preference += .12*groups[1]*p.union[idx]
            preference = preference.clip(.015,.985)
            lobbying = float((np.tanh(lobby/(total*5))*groups*.087).sum())
            pro = int(((rng.get(ids,"initiative ballot "+key,10000)/10000<preference)&eligible).sum())
            roll,decision = chamber.roll(rng,preference,districts,line,result["alliance"],
                    family.conditions.discipline,lobbying,.34*groups[2],key,bill["sponsor"])
            passed,steps = passage(roll["committee"],roll["lower"],roll["upper"],roll["signed"],
                                   bill["ballot"],pro,result["turnout"],family.layout)
            enabled = bool(family.conditions.agenda)
            bill.update(**roll,checks=steps,passed=passed,enacted=enabled and passed,yes=pro,
                        support=round(float(preference.sum()*100/total),3),pressure=round(lobbying*100,3))
            if enabled:
                self.learn(key,preference,slates)
                chamber.feedback(p,decision,steps)
                if passed:
                    self.statutes.append((key,bill["value"],bill["start"],bill["end"]))
            for row,yes in zip(result["roster"],decision["yes"]):
                row["initiative"] = bool(yes)
            result["initiative"] = bill
