"""Synthetic electoral institutions. No real donor, poll, party or candidate data."""
from itertools import combinations
import numpy as np

from ..state.markets import Random
from ..state.policy import BASE
from ..state.regions import ACTIVE
from .property import SELF, FREE, count
from .choices import CIVIC

PARTIES = ("Солидарность","Соседи","Свободный рынок")
CHANNELS = ("campaign","lobby","media","union")
ACTORS = ("Наниматели жилья","Профсоюз","Компании жилья","Другие работодатели","Собственники жилья","Редакции")
# Campaign shares by party, not seat weights.
ALLOC = np.array([[54,39,7],[68,24,8],[6,22,72],[9,25,66],[15,49,36],[23,49,28]])


def seats(votes, places):
    """Largest remainder, deterministic tie break. Each district fills all seats."""
    x = np.asarray(votes,dtype=float)
    if not x.sum():
        x = np.ones(3)
    quotas = x*places/x.sum()
    result = np.floor(quotas).astype(int)
    extra = np.argsort(result-quotas,kind="stable")[:places-result.sum()]
    result[extra] += 1
    return result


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
        if k.endswith("_below") or k in ("phase","startYear","endYear"):
            continue
        if k in ("oversight","fine","audit","ban","crosscheck","debar"):
            size = np.clip((v-getattr(family.conditions,k))/max(1,getattr(family.conditions,k)),-1.,1.)
            harmed = h.harmed[home]>0
            scale += (.08+.23*harmed-.30*(p.record[idx]>0))*size
            actor += np.array([.50,.62,-.25,-.20,.40,.65])*size
        elif k=="cap":
            stock = b.start
            size = float(np.maximum(stock-v,0).sum())/max(1,stock.sum())
            affected = (kind>=0) & (stock[kind.clip(0)]>v)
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
        elif k in ("child","senior","dividend"):
            size = min(1,v/300)
            eligible = {"child":h.kids[home]>0,"senior":p.age[idx]>=65,"dividend":np.ones(len(idx),bool)}[k]
            if k+"_below" in terms:
                eligible &= h.gross[home]<terms[k+"_below"]*12
            scale += (.41*eligible-.1)*size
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

    def session(self,family,proposal,year,channels,active=False,details=True):
        p,h,b = family.p,family.h,family.units
        idx = np.flatnonzero(p.alive & (p.age>=18))
        ids,home = p.id[idx],p.home[idx]
        rng = Random(family.seed,1,year)
        rules = proposal["rules"]
        delta,stances,platform,renter,owner,member = stakes(family,rules,idx)
        total = max(1,len(idx))
        center = p.opinion[idx]
        # Prior opinion moves slowly in more habitual voters. The news audience
        # and the size of each contributor pool are re-derived every year.
        base = .502 + delta + .045*h.stress[home] + .018*(p.craft[idx]-55)/45
        # Observed personal exposure, never a generic bonus for passing a bill.
        # Household stress, arrears and victimization form persistent interests.
        if "cap" in rules:
            stake = np.isin(home, b.controller[b.start>rules["cap"]])
            base -= .16*stake
        if "rent_growth" in rules:
            exposed = (b.rent[h.unit[home]]*12 > h.gross[home]*.30) & renter
            base += .09*exposed*(rules["rent_growth"]<330)
        if active and any(k in rules for k in ("child","senior","dividend","income","wage")):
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
        if active and "campaign" in rules:
            campaign = np.minimum(campaign,rules["campaign"])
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
        rolls = [rng.get(np.arange(n),"roll call",10000,n)/10000 for n in (layout.committee,layout.house,layout.senate)]
        governor_roll = float(rng.get([0],"veto",10000)[0])/10000
        voter_affinity = .16*(renter*1.-owner*.65)+.04*h.stress[home]-.10*(h.business[home]>0)
        influence = np.tanh(lobby/(total*5))*stances*.087
        # Undetected payments influence the housing bloc separately from legal lobbying.
        illicit = .065 * family.oversight.capture * stances[2]
        influence[2] += illicit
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
            opinion = exposure.clip(.015,.985)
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
                    return sum((seats(count(votes[k,j[eligible[j]]],3),s) for j,s in zip(local,sizes)),start=np.zeros(3,int))
                house = allocation(0,layout.seats("house"))
                cohorts = list(self.cohorts)
                if part==0 or cohorts[0] is None:
                    cohorts[0] = allocation(1,layout.seats("first"))
                if part==1 or cohorts[1] is None:
                    cohorts[1] = allocation(1,layout.seats("second"))
                senate = cohorts[0]+cohorts[1]
                pop_vote = count(votes[0,eligible],3)
                governor = int(np.argmax(count(votes[2,eligible],3))) if executive else self.governor
            else:
                house,senate = np.array(self.last["house"]),np.array(self.last["senate"])
                governor,cohorts,pop_vote = self.governor,self.cohorts,np.array(self.last["votes"])
            alliance = bargain(house,senate,platform)
            coalition = np.isin(np.arange(3),alliance)
            agreement = float(np.average(platform[coalition],weights=(house+senate)[coalition]))
            # Committee composition follows the chamber. Coalition partners move
            # partway toward a shared position without a binding bloc vote.
            member_bias = np.where(coalition,.66*platform+.34*agreement,platform)
            common = .50+.79*(support-.50)+pressure
            odds = np.clip(common+member_bias,.035,.965)
            by_party = []
            for split,roll in zip((seats(house,layout.committee),house,senate),rolls):
                label = np.repeat(np.arange(3),split)
                by_party.append(count(label[roll<odds[label]],3))
            committee,lower,upper = [int(line.sum()) for line in by_party]
            sign = governor_roll<np.clip(common+platform[governor],.05,.95)
            passed,steps = passage(committee,lower,upper,sign,proposal["ballot"],pro,ballots,layout)
            out = dict(year=year,election=election,executive=executive,electorate=len(idx),turnout=ballots,
                support=round(support*100,3),prior=round(float(center.sum()*100/total),3),yes=pro,
                house=house.tolist(),senate=senate.tolist(),votes=pop_vote.tolist(),alliance=alliance,governor=governor,
                committee=committee,lower=lower,upper=upper,partyYes=[v.tolist() for v in by_party],
                pressure=round(pressure*100,3),signed=bool(sign),passed=passed,checks=steps)
            return out,opinion,cohorts

        result,opinion,cohorts = evaluate()
        parties = []
        if details:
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
        result["illicitPressure"] = round(float(illicit)*100,3)
        result["scandals"] = np.round(scandals,3).tolist()
        result["officeholders"] = family.oversight.appoint(p,result,rng)
        elected = family.oversight.seats[family.oversight.seats>=0]
        family.decisions.election(family,elected,year)
        result["volunteers"] = int(((p.plan==CIVIC)&p.alive).sum())
        result["volunteersSeated"] = int((p.plan[elected]==CIVIC).sum())
        governor = family.oversight.seats[-1]
        result["governorPerson"] = int(p.id[governor]) if governor>=0 else None
        p.opinion[idx] = opinion
        self.cohorts = cohorts
        self.governor = result["governor"]
        self.last = result
        return result
