"""Cohorts, kinship and annual household accounts following the 2026 settlement."""
from types import SimpleNamespace
import numpy as np

from ..state.markets import Random
from ..state.policy import BASE
from .property import Properties, SELF, count, totals
from .settings import INITIAL
from .law import awards
from .ownership import reorganize
from .economy import Economy, opening_employment
from .integrity import Integrity
from .choices import Decisions, initialize
from .enterprises import Enterprises
from .accounts import reconcile
from . import income, funding, planning, wallets, goals, rent_aid, applications
from .ledger import YearBook
from .audit import warnings

from .kinship import (extend, link_partners, start_relations, guardians, care_and_support,
                      cross_border, severed_pairs, divide, distribute)


def quintile(wealth, live):
    result = np.zeros(len(wealth),int)
    order = np.flatnonzero(live)
    ranked = order[np.argsort(wealth[order],kind="stable")]
    result[ranked] = 1+np.arange(len(ranked))*5//max(1,len(ranked))
    return result


def mortality(age):
    # Annual risk per 10,000. Last category is a finite lifespan in this experiment.
    return np.select([age<18,age<40,age<55,age<65,age<75,age<85,age<95,age<106],
                     [5,11,35,90,200,510,1320,3100],default=10000)


class Families:
    def __init__(self, run, branch=0, follow=1, conditions=INITIAL):
        self.conditions = conditions
        self.layout = run.layout
        self.seed = run.cfg.seed
        w = run.ending_worlds[branch]
        panel = run.law if branch else run.base
        a, frame = w.h, run.residents
        rng = Random(self.seed,0)
        ids = frame.person.to_numpy().copy()
        home = frame.home.to_numpy()-1
        band = frame.age.cat.codes.to_numpy()
        bounds = np.array([0,18,25,35,45,55,65,75,91])
        age = bounds[band]+rng.get(ids,"age in band",2**32)%(bounds[band+1]-bounds[band])
        head = a.size.cumsum()-a.size
        adult = age>=18
        # The first eligible adult is a guardian proxy. Insufficient age gap stays unknown.
        parent = np.where(~adult & (age[head[home]]>=age+16),head[home],-1)
        n = len(a.id)
        z = np.zeros(n,dtype=np.int64)
        self.h = h = SimpleNamespace(key=a.id.copy(),live=a.id>0,region=a.region.copy(),
            adults=a.size-a.kids,kids=a.kids.copy(),cash=a.cash//100,arrears=(a.bills+a.fees+a.rent_due)//100,
            gross=z.copy(),stress=(a.bills+a.fees+a.rent_due)>0,fund=z.copy(),origin=z.copy(),
            inherited=z.copy(),harmed=z.copy(),business=z.copy(),line=a.id.copy())
        self.original = n
        self.districtHomes = count(h.region,self.layout.size)
        self.units = Properties(w,h,rng,conditions,self.layout.size)
        self.stock = len(self.units.owner)

        h.gross = (panel.households.wages.to_numpy().reshape(12,n).sum(axis=0)+a.other*12)//100
        # Annual potential for an adult. Use settled wages and non-labor income to
        # anchor the initial family total, retaining an opportunity for non-workers.
        craft = (w.agents.craft.copy() if w.agents is not None else rng.get(ids,"craft",81)+10)
        routine = (w.agents.habit.copy() if w.agents is not None else rng.get(ids,"habit",101))
        potential = np.maximum(21000+craft*170,h.gross[home]//np.maximum(1,h.adults[home]))
        self.p = p = SimpleNamespace(id=ids,home=home,age=age,alive=ids>0,craft=craft,habit=routine,
            potential=potential,work=frame.focal.to_numpy() & (a.job[home]>=0),
            union=ids<0, affiliation=np.zeros_like(ids), tenure=np.zeros_like(ids),
            mandate=np.zeros(len(ids)), opinion=np.full(len(ids),.5), parent=parent, origin=home.copy(),
            generation=(~adult).astype(int),woman=(frame.sex.cat.codes.to_numpy()==1))
        self.primary_jobs = int(p.work.sum())
        opening_employment(p,frame.focal.to_numpy(),rng)
        self.opening_income = income.opening(self,panel,frame.focal.to_numpy())
        if conditions.incomeLink:
            income.sources(self,a.cell)
        self.economy = Economy(run,branch,panel,p)
        self.budget = self.economy.initial_public
        self.oversight = Integrity(p,rng,self.layout)
        self.decisions = Decisions(p,rng)
        self.plants = Enterprises(run,branch,p,conditions)
        h.business = self.plants.wealth(n)
        self.industrial = int(np.maximum(0,self.plants.f.capital+self.plants.f.machines-self.plants.f.loan).sum()//100)
        self.wallets = wallets.Wallets(self) if conditions.accountLimit else None
        self.calendar = self.book = self.inspect = None
        self.rent_assessment = self.rent_paid_aid = None
        self.rent_queue = {}
        self.trace_home = follow-1
        self.subject = int(head[follow-1])

        self.moves = []
        self.receipts = []
        self.history = []
        h.origin = quintile(self.wealth(),h.live)
        p.status = h.origin[home].copy()
        p.union = p.work & (rng.get(ids,"initial union",100)<24)

        start_relations(self)
        self.history.append(self.observe(2026,dict(stressed=int(h.stress.sum()),**guardians(self),
                                                   primaryJobs=self.primary_jobs)))

    def deposits(self):
        return totals(self.p.home,self.p.savings,len(self.h.live)) if self.wallets else 0

    def assets(self):
        h = self.h
        return int(h.cash.sum()+h.security.sum()+h.fund.sum()+(self.p.savings.sum() if self.wallets else 0))

    def wealth(self):
        h = self.h
        return np.where(h.live,h.cash+h.security+h.fund+self.deposits()+h.business+self.units.equity(h)+self.units.interests(h)-h.arrears,0)

    def roster(self):
        p,h = self.p,self.h
        h.adults = count(p.home[p.alive & (p.age>=18)],len(h.live))
        h.kids = count(p.home[p.alive & (p.age<18)],len(h.live))

    def deaths(self,rng,rules):
        p,h,b = self.p,self.h,self.units
        lost = p.alive & (rng.get(p.id,"mortality",10000)<mortality(p.age))
        if self.wallets:
            self.wallets.release(self,lost)
        p.alive[lost] = False
        p.union[lost] = p.work[lost] = False
        self.roster()
        ends = np.flatnonzero(h.live & (h.adults+h.kids==0))
        h.live[ends] = False
        homes, loans, terms = h.unit[ends], h.loan[ends].copy(), h.term[ends].copy()
        titled = b.owner[homes]==SELF
        sale = b.release(h,ends)
        heir = np.full(len(h.live),-1,dtype=int)
        # The eldest inherits indivisible business and rental titles. Divide
        # the net estate, including any home equity, between all surviving children.
        eligible = np.flatnonzero(p.alive & (p.parent>=0) & np.isin(p.home[p.parent],ends))
        children = {}
        for j in eligible[np.argsort(-p.age[eligible],kind="stable")]:
            children.setdefault(p.home[p.parent[j]],[]).append(j)
        for source,kids in children.items():
            heir[source] = p.home[kids[0]]
        counts = np.array([len(children.get(i,())) for i in ends],dtype=int)
        amounts = h.cash[ends]+h.fund[ends]-h.arrears[ends]
        remaining = np.maximum(0,amounts)
        beneficiaries = heir[ends]
        gets = beneficiaries>=0
        tax = remaining*rules.get("inherit",0)//10000*gets
        net = remaining*gets-tax
        # A local renting heir may take title and the matching mortgage together.
        # Reserve one dwelling per recipient. An estate unable to cover tax in
        # cash is liquidated instead. The seller's net equity is counted once.
        eligible = gets & titled & (h.region[beneficiaries]==h.region[ends])
        eligible &= (b.title(h)[beneficiaries]!=SELF) & (h.adults[beneficiaries]>0)
        equity = b.price[homes]-loans
        candidates = np.flatnonzero(eligible & (equity>0) & ((net+counts-1)//np.maximum(1,counts)>=equity))
        _,first = np.unique(beneficiaries[candidates],return_index=True)
        chosen = candidates[first]
        recipients = beneficiaries[chosen]
        kind = np.zeros_like(remaining)
        kind[chosen] = equity[chosen]
        b.release(h,recipients)
        h.unit[recipients] = homes[chosen]
        b.owner[homes[chosen]] = SELF
        h.loan[recipients],h.term[recipients] = loans[chosen],terms[chosen]
        cash = net-kind
        inherited = distribute(self,ends,net,tax,kind,beneficiaries,homes,rng.year,children)
        np.add.at(h.business,beneficiaries[gets],h.business[ends[gets]])
        b.reassign(ends,beneficiaries)
        self.plants.transfer(ends,beneficiaries)
        control = (b.controller>=0) & ~h.live[b.controller]
        b.controller[control] = heir[b.controller[control]]
        unclaimed = int(remaining[~gets].sum())
        changes = sale+int(cash.sum()-(h.cash[ends]+h.fund[ends]).sum())
        outside = int(np.minimum(h.arrears[ends],h.cash[ends]+h.fund[ends]).sum())
        outside -= int(b.price[homes[titled]].sum()-b.price[homes[chosen]].sum())
        h.cash[ends] = h.fund[ends] = h.arrears[ends] = h.business[ends] = 0
        h.stress[ends] = False
        self.budget += unclaimed+int(tax.sum())
        return dict(deaths=int(lost.sum()), estates=len(ends), inherited=int(net.sum()), inheritTax=int(tax.sum()),
                    **inherited, inheritedUnits=len(chosen), inheritedEquity=int(kind.sum()),
                    unclaimed=unclaimed, estateCash=changes,estateOutside=outside)

    def form(self,rng,local):
        p,h,b = self.p,self.h,self.units
        heads = np.full(len(h.live),len(p.id),int)
        adult = np.flatnonzero(p.alive & (p.age>=18))
        np.minimum.at(heads,p.home[adult],adult)
        # Adults may leave even when nobody can finance a gift. A last caregiver stays.
        chance = 1350+(100-p.habit)*10+(p.craft-50)*6
        breaking = severed_pairs(self,rng)
        formed = np.flatnonzero(p.alive & (p.age>=19) & (p.age<=34) & (h.adults[p.home]>=2)
            & (np.arange(len(p.id))!=heads[p.home]) & (p.generation>0) & (p.spouse<0)
            & (p.origin==p.home) & (rng.get(p.id,"leave",10000)<chance))
        # One shared vacancy, construction and materials queue for both reasons.
        split = np.r_[breaking,formed]
        accepted = b.departures(h,h.region[p.home[split]],p.id[split],rng,local)
        deferred = int((~accepted).sum())
        pending = int((~accepted[:len(breaking)]).sum())
        leaving = breaking[accepted[:len(breaking)]]
        split = split[accepted]
        new = len(h.live)+np.arange(len(split))
        old = p.home[split]
        keys = 10_000_000+p.id[split]
        keys[:len(leaving)] = 2**53+rng.get(p.id[leaving],"divorce household",2**49)
        extend(h,len(split),key=keys,region=h.region[old],origin=p.status[split],line=h.line[old])
        division = divide(self,leaving,new[:len(leaving)])
        standard = old[len(leaving):]
        gifts = np.maximum(h.cash[standard]-5500,0)//(6*np.maximum(1,h.adults[standard]))
        np.add.at(h.cash,standard,-gifts)
        h.cash[new[len(leaving):]] = gifts
        separated = np.isin(p.home,old[:len(leaving)])
        p.home[split] = new
        b.place(h,new,local)
        b.record(h,"division")
        self.roster()
        singles = np.flatnonzero(p.alive & (p.age>=20) & (p.age<71) & (h.adults[p.home]==1) & ~separated & (p.spouse<0)
                    & (rng.get(p.id,"pairing",10000)<np.where(p.age<45,940,280)))
        couples = []
        sale_price = 0
        if len(singles)>1:
            district = h.region[p.home[singles]]
            rank = np.lexsort((rng.get(p.id[singles],"meeting",2**32),p.age[singles]//10,district))
            left,right = singles[rank[:len(rank)//2*2]].reshape(-1,2).T
            a,c = p.home[left],p.home[right]
            ok = (h.region[a]==h.region[c]) & (h.line[a]!=h.line[c]) & (np.abs(p.age[left]-p.age[right])<=12)
            link_partners(p,left[ok],right[ok])
            a,c = a[ok],c[ok]
            prefer = (b.title(h)[c]==SELF)&(b.title(h)[a]!=SELF)
            into,out = np.where(prefer,c,a),np.where(prefer,a,c)
            couples = out
            sale_price = int(b.price[h.unit[out[b.title(h)[out]==SELF]]].sum())
            sale = b.release(h,out)
            for arr in (h.cash,h.fund,h.arrears,h.inherited,h.business,h.gross,h.harmed):
                arr[into] += arr[out]
                arr[out] = 0
            h.live[out] = h.stress[out] = False
            mapping = np.arange(len(h.live))
            mapping[out] = into
            p.home = mapping[p.home]
            b.reassign(out,into)
            self.plants.transfer(out,into)
            held = b.controller>=0
            b.controller[held] = mapping[b.controller[held]]
            self.roster()
        else:
            sale = 0
        return dict(**division,divorcesWaiting=pending,families=len(couples), departures=len(split), gifts=int(gifts.sum()), resale=sale, built=b.total_new,
                    deferred=deferred, blocked=b.blocked,mergerSale=sale_price,constructionCost=b.construction_cost)

    def births(self,rng):
        p,h = self.p,self.h
        home = p.home
        odds = np.where((p.age>=24)&(p.age<=34),1030,390)
        odds = odds * np.where(h.adults[home]>=2,115,70)//100
        odds = odds * np.where(h.stress[home],65,100)//100
        odds = odds * np.where(h.kids[home]>=3,30,100)//100
        mothers = np.flatnonzero(p.alive & p.woman & (p.age>=19) & (p.age<=43) &
                                 (rng.get(p.id,"newborn",10000)<odds))
        where = home[mothers]
        # IDs are keyed to the mother and year, independent of other families' births.
        ids = rng.get(p.id[mothers],"birth id",2**50)+2**51
        craft = 9+rng.get(ids,"child aptitude",42)+p.craft[mothers]//5
        extend(p,len(ids),id=ids,home=where,alive=True,parent=mothers,age=0,origin=where,
               spouse=-1,guardian=-1,payer=-1,
               generation=p.generation[mothers]+1,status=quintile(self.wealth(),h.live)[where],
               potential=18000+craft*245,craft=craft,habit=rng.get(ids,"child habits",101),
               opinion=.5,woman=rng.get(ids,"sex",2),risk=rng.get(ids,"risk appetite",1001))
        initialize(p,slice(len(p.id)-len(ids),None),rng)
        p.employer[len(p.id)-len(ids):] = -1
        self.roster()
        return int(len(ids))

    def earn(self,rng,rules):
        h,p = self.h,self.p
        home = p.home
        kids = (p.age<18) & p.alive
        training = np.where(kids,4800+p.status*430,950-p.habit*6)
        learns = p.alive & (rng.get(p.id,"practice",10000)<training)
        p.craft = np.minimum(100,p.craft+learns*np.where(kids,3,1))
        p.potential += learns*np.where(kids,800,400)
        floor = rules.get("wage",BASE.wage)*18
        self.economy.hire(p,h,rng,floor)
        industrial = self.plants.operate(self,rng,rules)
        self.industrial = self.plants.industrial
        self.economy.jobs = int(p.work.sum())
        if self.calendar and self.conditions.careMode:
            # The industrial market already cleared against the remaining hours.
            p.wage += self.calendar.staff_pay
            p.work |= self.calendar.shift>0
        p.union = p.work & np.where(p.union,rng.get(p.id,"leave union",100)>6,
                    rng.get(p.id,"union",1000)<48+65*h.stress[home])
        wages = totals(home,p.wage,len(h.live))
        self.pension,self.other_income = income.nonlabor(self)
        h.gross = wages+self.pension+self.other_income
        seniors = count(home[(p.age>=65)&p.alive],len(h.live))
        tax = np.maximum(0,h.gross-h.adults*15600)*rules.get("income",BASE.income)//10000
        h.income_tax = tax.copy()
        parts = {}
        benefits = {}
        for key, count_target in (("child",h.kids),("senior",seniors),("dividend",h.kids+h.adults)):
            if not rules.get(key):
                continue
            rate = awards(self,rules,key)
            paid = count_target*rate
            benefits[key] = dict(people=int(count_target[rate>0].sum()),homes=int((paid>0).sum()),amount=int(paid.sum()))
            parts[key] = paid
        self.rent_assessment = self.rent_paid_aid = None
        if "rent_aid" in rules:
            self.rent_assessment = rent_aid.assess(self,rules)
        policy = rules.get("rent_aid_target",{}).get("applications")
        applications_log = {}
        if self.rent_queue or policy is not None:
            self.rent_assessment,self.rent_queue,applications_log = applications.process(
                self,self.rent_assessment,policy,rng,self.rent_queue)
        if self.rent_assessment is not None:
            claim = self.rent_assessment.claim
            parts["rent_aid"] = claim
            benefits["rent_aid"] = dict(people=int((h.kids+h.adults)[claim>0].sum()),
                                        homes=int((claim>0).sum()),amount=int(claim.sum()))
        extra,levy = self.economy.formulas(h,p,self.units,seniors,wages)
        parts["program"] = extra
        tax += np.minimum(levy,np.minimum(h.gross-tax,h.cash+h.gross-tax-self.plants.spending))
        grant,authorization = funding.transfers(self,tax,parts,benefits,rng,rules.get("audit"))
        if self.rent_assessment is not None:
            self.rent_paid_aid = parts["rent_aid"]
            authorization.update(self.rent_assessment.settle(self.rent_paid_aid))
            if policy is None:
                applications_log.update(rentQualified=authorization["rentEligible"],rentPotential=authorization["rentClaim"])
        authorization.update(applications_log)
        h.assessed = tax
        self.grants = grant
        h.cash += h.gross-tax+grant-self.plants.spending
        self.budget += int((tax-grant).sum())
        returns = h.fund*(rng.get(h.key,"investment return",2401)-850)//10000
        if self.conditions.planning:
            h.fundReturn = returns
        h.fund += returns
        self.book.income(self,wages,returns)
        return dict(**industrial,**authorization,pensions=int(self.pension.sum()),continuedOther=int(self.other_income.sum()),
                    benefits=benefits,income=int(h.gross.sum()),tax=int(tax.sum()),aid=int(grant.sum()),
                    jobDemand=self.economy.capacity, payroll=int(wages.sum()),returns=int(returns.sum()))

    def year(self,year,rules):
        h,p,b = self.h,self.p,self.units
        rules = {**self.economy.economic_law, **rules}
        self.book = YearBook(self)
        before = self.assets()
        pool, credit, opening_firms = b.pool, b.credit, int(b.balance.sum())
        construction = b.development
        fund,secured=b.facility,int(b.lien.sum())
        loan = int(h.loan.sum())
        pop = int(p.alive.sum())

        rng = Random(self.seed,0,year)
        if self.wallets:
            self.wallets.start_year(self)
        p.age[p.alive] += 1
        local = [int(np.median(b.rent[b.zone==z])) if (b.zone==z).any() else 1300 for z in range(self.layout.size)]
        events = self.deaths(rng,rules)
        b.record(h,"estate")
        estate_loans = loan-int(h.loan.sum())
        events.update(cross_border(self,rng))
        b.record(h,"exit")
        self.plants.sites(self,local)
        events.update(self.form(rng,local))
        b.record(h,"merge")
        events.update(self.plants.construction(self,rng))
        retired = loan-int(h.loan.sum())
        events["births"] = self.births(rng)
        moved = b.migrate(h,rng,local)
        events["moved"] = int(moved.sum())
        events["migrants"] = int((h.adults[moved]+h.kids[moved]).sum())
        self.book.roster(self)
        events.update(self.decisions.begin(self,rng,rules.get("wage",BASE.wage)))
        events.update(nurseryPaid=0,nannyPaid=0,careReceipts=0)
        if self.calendar and self.calendar.services:
            if self.conditions.careMode:
                events.update(self.calendar.market)
            for key,(_,fee,_) in self.calendar.services.items():
                self.book.flows[key] = -fee
                events[key+"Paid"] = int(fee.sum())
                events["careReceipts"] += sum(self.calendar.providers[key]["receipts"])
        if self.wallets:
            self.wallets.open(self,rng)
        events.update(self.earn(rng,rules))
        prior = h.cash.copy()
        events.update(care_and_support(self))
        self.book.flows["support"] = h.cash-prior
        # Direct inheritance or a change of household can unite tenant and title.
        reunited = h.live & (b.investor[h.unit]==np.arange(len(h.live)))
        b.owner[h.unit[reunited]] = SELF
        b.investor[h.unit[reunited]] = -1
        h.cash[reunited] += h.security[reunited]
        h.security[reunited] = 0
        events["reunited"] = int(reunited.sum())
        b.record(h,"reunion")
        prior = h.cash.copy()
        events.update(self.oversight.settle(self,rng,rules,events["tax"],events["auditReserve"]))
        self.book.flows["justice"] = h.cash-prior
        prior = h.cash+h.security
        b.credit += retired
        events.update(reorganize(b,h,rng,rules))
        b.record(h,"affiliate")
        takes,transfer = b.sales(h,rng,rules)
        events.update(transfer)
        self.purchase = np.where(takes,b.price[h.unit],0)
        self.borrowed = np.where(takes,h.loan,0)
        for k in np.flatnonzero(takes)[:3]:
            self.moves.append(dict(year=year,home=int(k+1),unit=int(h.unit[k]+1),loan=int(h.loan[k])))
        opening_value=int(b.price.sum())-events["constructionCost"]
        events.update(b.expand(h,rng,rules))
        b.record(h,"market")
        self.book.flows["propertyTrade"] = h.cash+h.security-prior
        events.update(b.settle(h,rng,rules))
        events["housingGain"]=int(b.price.sum())-opening_value-events["constructionCost"]
        if events["investorSeized"]:
            events["excess"]=events["visibleExcess"] if events["consolidated"] else events["directExcess"]
        if year==2027:
            events["incomeBridge"]=income.bridge(self,self.opening_income)
            events["incomeComparable"]=events["incomeBridge"]["comparable"]
            events["incomeJumps"]=events["incomeBridge"]["largeChanges"]
        if b.journal:
            b.journal.close(b,h,year,events)
        self.economy.close(events["paid"]+events["marketSpend"],int(h.live.sum()))
        self.budget += events["complianceFines"]
        events.update(funding.close(self,events))
        if not self.wallets:
            events.update(dict.fromkeys(wallets.FIELDS,0))
            events.update(newDeposits=0,locked=0,releasedEarly=0,retainedSavers=0,
                          returnYear=0,returnBase=0,returnPresent=0,returnSavers=0,returnEver=0)
        case = events.get("closureCase")
        if case:
            j = case["home"]-1
            case.update(income=int(h.gross[j]),tax=int(h.assessed[j]),arrears=int(h.arrears[j]),
                        missed=bool(h.stress[j]),mortgage=int(h.loan[j]),aid=int(self.grants[j]))
        total = self.assets()-before
        change = (events["migrationCash"]+events["careCost"]+events["estateCash"]+events["resale"]+events["income"]+events["aid"]-events["tax"]+
                  events["returns"]-events["down"]-events["paid"]+events["dividends"]+
                  events["crimeCash"]+events["privateSales"]+events["privateProceeds"]-
                  events["privateCost"]+events["privateRent"]+events["liquidation"]-events["privateVacancy"]
                  -events["nurseryPaid"]-events["nannyPaid"]-events["tuition"]-events["ventureCash"]-events["marketSpend"]+events["ownerPayments"]
                  +events["depositYield"]-events["uninsuredLoss"])
        retired += events["written"]
        loan_error = loan+events["issued"]-retired-events["amortized"]-int(h.loan.sum())
        budget_error = (self.budget+events["careCost"]+events.get("carePublic",0)-self.history[-1]["budget"]-events["tax"]+events["aid"]
                        -events["inheritTax"]-events["unclaimed"]-events["justiceNet"]-events["complianceFines"]-events["industrialNet"]-events["stateDefault"])
        debt_retired=events["saleDebt"]+events["seizedDebt"]
        recovered=events["saleRecovery"]+events["seizedRecovery"]
        payments=events["investorPrincipal"]+events["investorInterest"]+recovered
        events["investorLoss"]=debt_retired-recovered
        if (b.facility!=fund-events["investorIssued"]+payments or
            events["investorDebt"]!=secured+events["investorIssued"]-events["investorPrincipal"]-debt_retired):
            raise ArithmeticError("Unmatched corporate credit flows")
        firm_error = (int(b.balance.sum()) - opening_firms - events["proceeds"] + events["acquisitionCost"]
                      -events["investorIssued"]+payments+events["servicing"]-events["seizedPrice"]
                      -events["netRent"] + events["dividends"] + events["complianceFines"]+events["bribeCash"]+events["firmVacancy"]+events["structureCost"])
        lender_error = (b.credit + int(h.loan.sum()) + events["bankLoss"] - credit - loan - events["mortgageRetained"])
        building_error = b.development - construction - events["newProceeds"] - events["builderSales"] + events["constructionCost"] + events["coopVacancy"] - events["retainedRent"]
        if building_error or pool-b.pool!=events["cooperativeCost"]:
            raise ArithmeticError(f"Unmatched cooperative funds in {year}")
        if budget_error or firm_error or lender_error:
            raise ArithmeticError(f"Unmatched sector flows in {year}: {budget_error}, {firm_error}, {lender_error}")
        events.update(buildingError=building_error,budgetError=budget_error,firmError=firm_error,lenderError=lender_error)
        b.check(h,rules.get("cap"),events["excess"],rules.get("consolidated",False))
        if (total!=change or loan_error or np.any(h.cash<0) or np.any(h.fund<0) or
            not np.array_equal(h.live,(h.adults+h.kids)>0) or len(b.owner)!=self.stock+b.total_built
            or int(p.alive.sum())!=pop+events["births"]-events["deaths"]+events["arrived"]-events["leftState"]
            or int(h.live.sum())+events["estates"]+events["families"]-events["departures"]+events["exitHomes"]-events["enterHomes"]!=self.history[-1]["homes"]):
            raise ArithmeticError(f"Unmatched family flows for {year}: {total-change}, {loan_error}")
        events.update(error=total-change, mortgageError=loan_error, retired=retired, estateLoans=estate_loans)
        events.update(reconcile(self,events,total,opening_firms,credit,pool,construction,fund))
        events.update(guardians(self))
        if self.conditions.planning:
            events.update(planning.report(h,year))
        else:
            events.update(plans=0,plansMet=0,plansRevised=0,plansDue=0,plansMissed=0,planExtra=0)
        events.update(goals.report(h))
        if self.calendar:
            self.decisions.complete(p)
            self.calendar.gain[self.decisions.course[0]] = self.decisions.gain
            events.update(self.calendar.close(self,events))
            if self.decisions.outlook:
                events.update(self.decisions.outlook.close(self))
        else:
            events.update(nurseryUsed=0,nannyUsed=0,careBuyers=0,careWaiting=0,timeBudget=0,workStudents=0,timeRefused=0,careUsed=0,timeShort=0,
                          studyUsed=0,workHours=0,freeHours=0)
        events.update(skillGain=int(self.decisions.gain.sum()),skilled=int((self.decisions.gain>0).sum()),
                      courseScale=int(bool(self.calendar and self.conditions.courseScale)))
        events.update(self.book.close(self))
        if self.inspect:
            i = self.inspect-1
            events["inspected"] = self.book.record(i)
            if events["inspected"] and h.live[i]:
                if self.rent_assessment is not None:
                    events["inspected"]["rentAid"] = self.rent_assessment.record(i,self.rent_paid_aid)
                if self.calendar:
                    events["inspected"]["calendar"] = self.calendar.profile(self,i)
                if self.wallets:
                    events["inspected"]["accounts"] = self.wallets.profile(i)
        self.decisions.close(self,year)
        row = self.observe(year,events)
        row["warnings"] = warnings(self.history[-1],row)
        row["warningCount"] = len(row["warnings"])
        self.history.append(row)

    def observe(self,year,events=None):
        h,p,b = self.h,self.p,self.units
        money = self.wealth()
        wealth = np.sort(money[h.live])
        pos = np.maximum(wealth,0)
        n = len(wealth)
        gini = (2*np.dot(pos.astype(float),np.arange(1,n+1))/pos.sum()-n-1)/n if pos.sum() else None
        youth = p.alive & (p.generation>0) & (p.age>=25) & (p.age<45) & (p.home!=p.origin)
        q = quintile(money,h.live)
        mobility = np.zeros((5,5),int)
        np.add.at(mobility,(p.status[youth]-1,q[p.home[youth]]-1),1)
        idx = self.subject
        focus = p.home[idx]
        linked = np.flatnonzero((p.parent==idx)&p.alive)
        if not p.alive[idx] and not p.emigrated[idx] and len(linked):
            self.subject = int(linked[p.age[linked].argmax()])
            idx = self.subject
            focus = p.home[idx]
        profile = None
        if p.alive[idx] or (h.live[focus] and not p.emigrated[idx]):
            minor = np.flatnonzero((p.home==focus)&p.alive&(p.age<18))
            profile = dict(guardians=[int(p.id[g]) if g>=0 else None for g in p.guardian[minor]],
                spouse=int(p.id[p.spouse[idx]]) if p.alive[idx] and p.spouse[idx]>=0 else None,
                supportArrears=int(p.unpaid[minor].sum()), person=int(p.id[idx]) if p.alive[idx] else None,household=int(focus+1),
                age=int(p.age[idx]) if p.alive[idx] else None,adults=int(h.adults[focus]),children=int(h.kids[focus]),
                generation=int(p.generation[idx]),district=int(h.region[focus]),fund=int(h.fund[focus]),income=int(h.gross[focus]),
                loan=int(h.loan[focus]),wealth=int(money[focus]),inherited=int(h.inherited[focus]),
                owner=int(b.title(h)[focus]),unit=int(h.unit[focus]+1),rank=int(q[focus]),
                rentalUnits=int((b.investor==focus).sum()),crimeLoss=int(h.harmed[focus]),
                agreements=int(p.agreements[idx]),proceeds=int(p.illegal[idx]),fines=int(p.penalty[idx]),record=int(p.record[idx]),
                barred=int(p.barred[idx]),decision=self.decisions.profile(p,idx) if p.alive[idx] else None,
                business=int(h.business[focus]),employer=int(p.employer[idx]+1),
                opened=int(self.plants.started[focus]) if year>2026 else 0,
                stake=int(self.plants.invested[focus]) if year>2026 else 0)
            if self.conditions.planning and year>2026:
                profile["reserve"] = planning.profile(h,focus)
                if self.conditions.planning==2:
                    profile["goals"] = goals.profile(h,focus)
            if self.wallets and year>2026:
                profile["accounts"] = self.wallets.profile(focus)
            if self.book:
                profile["balance"] = self.book.record(focus)
            if self.rent_assessment is not None:
                profile["rentAid"] = self.rent_assessment.record(focus,self.rent_paid_aid)
            if self.calendar:
                profile["calendar"] = self.calendar.profile(self,focus)
        portfolios = b.portfolios()
        liens=b.encumbered()
        vacant=np.ones(len(b.owner),bool)
        vacant[h.unit[h.live]]=False
        empty=count(b.owner[vacant & (b.owner>=0)],b.n)
        firms = [dict(name=name,units=int(portfolios[i]),initial=int(b.start[i]),controller=int(b.controller[i]+1),
                      disclosed=bool(b.disclosed[i]),parent=int(b.parent[i]+1),share=int(b.share[i]),votes=int(b.votes[i]),
                      cash=int(b.balance[i]),debt=int(liens[i]),adminDue=int(b.admin_due[i]),vacant=int(empty[i]),
                      capacity=int(b.capacity[i]),service=int(b.service_cost[i]),
                      value=int(v),proceeds=int(b.proceeds[i]),acquired=int(b.acquired[i])) for i,(name,v) in enumerate(zip(
                          b.names,b.company_values()))]
        if year==2026:
            events.update(investorDebt=0,facility=b.facility)
        return dict(year=year,couples=int((p.alive & (p.spouse>=0)).sum()//2),
             firstGenerationArrivals=int((p.alive & (p.arrived>0)).sum()),
             population=int(p.alive.sum()),homes=n,children=int(h.kids.sum()),
             seniors=int((p.alive & (p.age>=65)).sum()),employees=int((p.alive&p.work).sum()),
             regions=count(h.region[p.home[p.alive]],self.layout.size).tolist(),generations=count(p.generation[p.alive],3).tolist(),
             owners=int((h.live & (b.title(h)==SELF)).sum()),mortgages=int((h.loan>0).sum()),
             debt=int(h.loan.sum()),investment=int(h.fund.sum()),corporate=int(portfolios.sum()),
             biggest=int(portfolios.max()),units=len(b.owner),firms=firms,profile=profile,budget=self.budget,
             median=float(np.median(wealth)) if n else None,gini=round(float(gini),5) if gini is not None else None,
             top10=round(float(pos[-((n+9)//10):].sum())*100/pos.sum(),3) if pos.sum() else None,
             pool=b.pool,credit=b.credit,development=b.development,land=int(b.land.sum()),holdings=int((b.investor>=0).sum()),
             topInvestor=int(count(b.investor[b.investor>=0],len(h.live)).max()),
             mobility=mobility.tolist(), **(events or {}))
