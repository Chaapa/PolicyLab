"""Synthetic household transitions. Entries and exits occur before the housing queue."""
import numpy as np

from .choices import initialize


def extend(table, n, **values):
    for k, arr in vars(table).items():
        new = np.broadcast_to(values.get(k,0),(n,)).astype(arr.dtype)
        setattr(table,k,np.concatenate([arr,new]))


def link_partners(p, left, right):
    p.spouse[left] = right
    p.spouse[right] = left


def start_relations(family):
    p = family.p
    for name in ("spouse","guardian","payer"):
        setattr(p,name,np.full_like(p.id,-1))
    p.unpaid = np.zeros_like(p.id)
    p.emigrated = np.zeros_like(p.alive)
    p.arrived = np.zeros_like(p.id)
    # The survey cells contain no spouse identifier. Infer at most one pair
    # per opening household, only among adults of similar ages.
    adults = np.flatnonzero(p.alive & (p.age>=18))
    _,first,size = np.unique(p.home[adults],return_index=True,return_counts=True)
    starts = first[size>=2]
    a,b = adults[starts],adults[starts+1]
    ok = np.abs(p.age[a]-p.age[b])<=15
    link_partners(p,a[ok],b[ok])


def guardians(family):
    """Children retain a separate household balance if no resident adult survives."""
    p,h = family.p,family.h
    kids = np.flatnonzero(p.alive & (p.age<18))
    adults = np.flatnonzero(p.alive & (p.age>=18))
    lead = np.full(len(h.live),len(p.id),int)
    np.minimum.at(lead,p.home[adults],adults)
    p.guardian[:] = -1
    parent = p.parent[kids]
    known = (parent>=0) & p.alive[parent] & (p.age[parent]>=18)
    home = p.home[kids]
    g = np.where(known & (p.home[parent]==home),parent,lead[home])
    external = g==len(p.id)
    # Prefer a living parent, then adult kin from the same family line.
    # -2 is a public trustee. Neither kind of trustee receives the estate.
    if external.any():
        kin = {}
        for j in np.flatnonzero(external):
            line = h.line[home[j]]
            if line not in kin:
                relatives = adults[h.line[p.home[adults]]==line]
                kin[line] = relatives[0] if len(relatives) else -2
            g[j] = parent[j] if known[j] else kin[line]
    p.guardian[kids] = g
    private = g>=0
    if np.any(~p.alive[g[private]]) or np.any(p.age[g[private]]<18) or (g==-1).any():
        raise ArithmeticError("Invalid guardian")
    trusts = np.flatnonzero(h.live & (h.adults==0) & (h.kids>0))
    if int(h.kids[trusts].sum())!=int(external.sum()):
        raise ArithmeticError("Mismatched wards")
    cases = [dict(child=int(p.id[kids[j]]),home=int(home[j]+1),
                  guardian=int(p.id[g[j]]) if g[j]>=0 else None,
                  trusteeHome=int(p.home[g[j]]+1) if g[j]>=0 else None,
                  unit=int(h.unit[home[j]]+1),loan=int(h.loan[home[j]]))
             for j in np.flatnonzero(external)[:20]]
    return dict(wardCases=cases,residentCare=int((~external).sum()),kinCare=int((private & external).sum()),
                publicCare=int((g==-2).sum()),trustHomes=len(trusts),
                trustAssets=int(family.wealth()[trusts].sum()),trustDebt=int(h.loan[trusts].sum()))


def care_and_support(family):
    """Custody follows the child. Collect only from cash already on the payer's books."""
    p,h = family.p,family.h
    before = family.assets()
    opening = int(p.unpaid.sum())
    children = np.flatnonzero(p.payer>=0)
    payer = p.payer[children]
    valid = (p.alive[children] & p.alive[payer] & (p.age[children]<18)
             & (p.home[children]!=p.home[payer]))
    closed = children[~valid]
    written = int(p.unpaid[closed].sum())
    p.payer[closed] = -1
    p.unpaid[closed] = 0
    children = children[valid]
    bill = family.conditions.maintenance*12
    p.unpaid[children] += bill
    paid = 0
    transfers = []
    cases = []
    # Children of one payer share available funds, with deterministic dollar rounding.
    if len(children):
        homes = p.home[p.payer[children]]
        by_home = children[np.argsort(homes,kind="stable")]
        sources,counts = np.unique(homes,return_counts=True)
        for src,group in zip(sources,np.split(by_home,counts.cumsum()[:-1]),strict=True):
            remaining = int(h.cash[src])
            for i,j in enumerate(group):
                value = min(int(p.unpaid[j]),remaining//(len(group)-i))
                transfers.append((src,p.home[j],value))
                p.unpaid[j] -= value
                remaining -= value
                paid += value
                if len(cases)<20:
                    cases.append(dict(child=int(p.id[j]),payer=int(p.id[p.payer[j]]),
                        source=int(src+1),recipient=int(p.home[j]+1),paid=value,
                        due=bill,remaining=int(p.unpaid[j])))
            h.cash[src] = remaining
        for _,dest,value in transfers:
            h.cash[dest] += value
    outstanding = int(p.unpaid.sum())
    if opening+len(children)*bill!=outstanding+paid+written or family.assets()!=before:
        raise ArithmeticError("Support settlement failed")
    # Independent child accounts receive a living allowance from the treasury.
    trustees = h.live & (h.adults==0)
    allowance = 6900*h.kids[trustees]
    h.cash[trustees] += allowance
    cost = int(allowance.sum())
    family.budget -= cost
    return dict(supportCases=cases,careCost=cost,ordersForChildren=len(children),supportDue=len(children)*bill,
                supportPaid=paid,supportArrears=outstanding,supportClosed=written)


def cross_border(family,rng):
    """Departing households settle mortgages. New residents require an actual vacancy."""
    p,h,b = family.p,family.h,family.units
    cfg = family.conditions
    opening = family.assets()
    liquid = h.cash+h.fund+h.security+family.deposits()
    eligible = h.live & (h.adults>0) & (liquid+b.equity(h)>=h.arrears)
    exits = np.flatnonzero(eligible & (rng.get(h.key,"leave Colorado",1000)<cfg.exits))
    leaving = p.alive & np.isin(p.home,exits)
    if family.wallets:
        family.wallets.release(family,leaving)
    exit_loan = int(h.loan[exits].sum())
    cash_out = int(liquid[exits].sum())
    exit_bills = int(h.arrears[exits].sum())
    equity = b.release(h,exits)
    p.alive[leaving] = p.work[leaving] = p.union[leaving] = False
    p.emigrated[leaving] = True
    h.live[exits] = h.stress[exits] = False
    for arr in (h.cash,h.fund,h.arrears,h.business,h.gross):
        arr[exits] = 0
    external = np.full(len(exits),-1,int)
    b.reassign(exits,external)
    family.plants.transfer(exits,external)
    b.controller[np.isin(b.controller,exits)] = -1
    if family.assets()!=opening-cash_out:
        raise ArithmeticError("Exit settlement failed")
    empty = np.ones(len(b.owner),bool)
    empty[h.unit[h.live]] = False
    spaces = np.flatnonzero(empty)
    # Separate identity ranges from original residents and simulated newborns.
    candidates = np.arange(family.original)
    offers = candidates[rng.get(candidates,"arrive Colorado",1000)<cfg.arrivals]
    offers = offers[np.argsort(rng.get(offers,"entry queue",2**40),kind="stable")]
    accepted = offers[:len(spaces)]
    n = len(accepted)
    incoming = 2**46+rng.year*1_000_000+accepted
    vacancies = spaces[np.argsort(rng.get(spaces,"entry vacancies",2**40),kind="stable")[:n]]
    deposit = 5000+rng.get(incoming,"entry cash",45001)
    if n:
        new = len(h.live)+np.arange(n)
        extend(h,n,key=incoming,live=True,unit=vacancies,region=b.zone[vacancies],
               cash=deposit,line=incoming,origin=3)
        b.rent[vacancies] = b.ask[vacancies]
        adults = 1+(rng.get(incoming,"entry couple",100)<45)
        kids = (rng.get(incoming,"entry child",100)<35).astype(int)
        size = adults+kids
        home = np.repeat(new,size)
        offset = np.arange(len(home))-np.repeat(size.cumsum()-size,size)
        adult = offset<np.repeat(adults,size)
        ids = np.repeat(incoming,size)*4+offset
        start = len(p.id)
        head = start+size.cumsum()-size
        age = np.where(adult,26+rng.get(ids,"entrant age",35),rng.get(ids,"entrant child",11))
        craft = 15+rng.get(ids,"entry skill",71)
        extend(p,len(home),id=ids,home=home,age=age,alive=True,craft=craft,habit=rng.get(ids,"entry habit",101),
               potential=21000+craft*380,employer=-1,spouse=-1,guardian=-1,payer=-1,
               parent=np.where(adult,-1,np.repeat(head,size)),origin=home,generation=(~adult).astype(int),
               woman=rng.get(ids,"entry sex",2),risk=rng.get(ids,"entry risk",1001),
               status=3,opinion=.5,arrived=rng.year)
        initialize(p,slice(start,None),rng)
        couples = head[adults==2]
        link_partners(p,couples,couples+1)
    family.roster()
    cash_in = int(deposit.sum())
    if family.assets()!=opening+cash_in-cash_out:
        raise ArithmeticError("Entry settlement failed")
    return dict(enterHomes=n,exitHomes=len(exits),arrived=int(size.sum()) if n else 0,
                leftState=int(leaving.sum()),entryWait=len(offers)-n,entryCash=cash_in,
                exitCash=cash_out+equity-exit_bills,exitBills=exit_bills,exitLoan=exit_loan,exitEquity=equity,
                migrationCash=cash_in-cash_out)

def severed_pairs(family,rng):
    p,h = family.p,family.h
    together = (p.alive & (p.spouse>=0) & p.alive[p.spouse]
                & (p.home==p.home[p.spouse]))
    p.spouse[~together] = -1
    pairs = np.flatnonzero(together & (p.spouse>np.arange(len(p.id))))
    if (p.spouse[p.spouse[pairs]]!=pairs).any():
        raise ArithmeticError("Asymmetric partnership")
    candidates = pairs[rng.get(p.id[pairs],"separation",1000)<family.conditions.divorce]
    # At most one separating couple per budget. Children retain the original home.
    candidates = candidates[np.unique(p.home[candidates],return_index=True)[1]]
    partner = p.spouse[candidates]
    parent = p.parent[p.alive & (p.age<18)]
    care = np.bincount(parent[parent>=0],minlength=len(p.id))
    stays = (care[candidates]>care[partner]) | ((care[candidates]==care[partner]) &
             (rng.get(p.id[candidates],"keep dwelling",2)==0))
    return np.where(stays,partner,candidates)


def divide(family,leavers,targets):
    """One budget becomes two, without splitting a registered mortgage or a dwelling."""
    p,h,b = family.p,family.h,family.units
    old = p.home[leavers]
    partner = p.spouse[leavers]
    opening = family.assets()
    # Split savings, arrears and liquid assets. A home-equity equalisation payment
    # can use available liquid funds only. Business titles stay with the home.
    liquid = h.cash[old]+h.fund[old]
    equity = np.maximum(0,b.equity(h)[old])
    paid = np.minimum(liquid,(liquid+equity)//2)
    cash = np.minimum(h.cash[old],paid)
    h.cash[old] -= cash
    h.fund[old] -= paid-cash
    h.cash[targets] = cash
    h.fund[targets] = paid-cash
    for arr in (h.arrears,h.inherited,h.gross):
        arr[targets] = arr[old]//2
        arr[old] -= arr[targets]
    h.stress[targets] = h.arrears[targets]>0
    moved = 0
    for source,dest in zip(old,targets,strict=True):
        lots = np.flatnonzero(b.investor==source)[1::2]
        b.investor[lots] = dest
        moved += len(lots)
    if len(leavers):
        orders = np.full(len(h.live),-1,int)
        orders[old] = leavers
        relatives = (p.parent<0) | (p.parent==orders[p.home]) | (p.parent==p.spouse[orders[p.home]])
        kids = p.alive & (p.age<18) & (orders[p.home]>=0) & (p.payer<0) & relatives
        p.payer[kids] = orders[p.home[kids]]
    p.spouse[partner] = p.spouse[leavers] = -1
    if opening!=family.assets() or np.any(h.cash<0) or np.any(h.fund<0):
        raise ArithmeticError("Unfunded division of assets")
    cases = [dict(leaver=int(p.id[j]),partner=int(p.id[partner[i]]),source=int(old[i]+1),
                  destination=int(targets[i]+1),amount=int(paid[i]),homeEquity=int(equity[i]),
                  mortgage=int(h.loan[old[i]]),arrears=int(h.arrears[targets[i]]))
             for i,j in enumerate(leavers[:20])]
    return dict(divorceCases=cases,divorces=len(leavers),splitAssets=int(paid.sum()),splitRentals=moved,
                equityGap=int(((liquid+equity)//2-paid).sum()))


def distribute(family,ends,net,tax,kind,primary,homes,year,children):
    """Split an estate among surviving children. A title can pass only once."""
    h,p = family.h,family.p
    shares = multi = assigned = 0
    first = len(family.receipts)
    for k in np.flatnonzero((primary>=0)&(net>0)):
        source = ends[k]
        kids = children[source]
        multiple = len(kids)>1 and net[k]>=2
        multi += int(multiple)
        paid = 0
        for j,child in enumerate(kids):
            dest = p.home[child]
            amount = net[k]//len(kids)+int(j<net[k]%len(kids))
            levy = tax[k]//len(kids)+int(j<tax[k]%len(kids))
            title = kind[k] if j==0 else 0
            if amount<title or (title and dest!=primary[k]):
                raise ArithmeticError("Unfunded inherited title")
            h.cash[dest] += amount-title
            h.inherited[dest] += amount
            paid += int(amount)
            shares += int(amount>0)
            family.receipts.append(dict(year=year, source=int(source+1), recipient=int(dest+1),
                person=int(p.id[child]),amount=int(amount),tax=int(levy),coheirs=len(kids),
                business=int(h.business[source]) if j==0 else 0,
                unit=int(homes[k]+1) if title else None,propertyEquity=int(title)))
        assigned += int(tax[k])
        if paid!=net[k]:
            raise ArithmeticError("Estate divided more than once")
    if assigned!=int(tax.sum()):
        raise ArithmeticError("Estate tax mismatch")
    samples = sorted(family.receipts[first:],key=lambda r:(-r["coheirs"],r["source"]))
    return dict(heirs=shares,sharedEstates=multi,estateCases=samples[:20])
