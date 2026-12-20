"""Optional priced offers, sales of new builds and unit-backed business credit."""
import numpy as np
from .ownership import portfolio, totals


def bid_limits(cash,operating,cost,advances):
    """Integer USD, equity hurdle in basis points. Borrow only for a shortfall."""
    cash_only=np.minimum(cash,operating*10000//cost)
    room=np.maximum(0,operating*10000-cash*cost)//500
    return cash_only+np.minimum(advances,room)


def auction(b,h,rng,rules):
    from .property import PRIVATE,COOP
    offered=(b.owner==PRIVATE)&(rng.get(b.ids,"offer to chains",100)<12)
    fresh=(b.ids>=len(b.owner)-b.total_new)&(b.owner==COOP)
    listings=np.flatnonzero(offered|fresh)
    occupied=np.zeros(len(b.owner),bool)
    occupied[h.unit[h.live]]=True
    stock=b.portfolios()
    group=portfolio(b,rules.get("consolidated",False))
    combined=totals(group,stock,b.n)
    corporate=b.owner>=0
    book=totals(b.owner[corporate],b.price[corporate],b.n)
    # Lock maintenance, overdue administration and this year's scheduled payments.
    dues=b.lien*5//100+np.minimum(b.lien,b.instalment)
    cash=np.maximum(0,b.balance-book//80-b.admin_due-totals(b.owner[corporate],dues[corporate],b.n))
    holdings=np.bincount(b.investor[b.investor>=0],minlength=len(h.live))
    room=h.cash-h.adults*13200-h.kids*6900-h.arrears-getattr(h,"committed",0)
    retail=np.flatnonzero(h.live & (h.adults>0) & (room>0) & getattr(h,"investor",False))
    order=np.argsort(rng.get(listings,"portfolio listings",2**32),kind="stable")
    priority=rng.get(listings,"equal offer",2**40)
    acquired=np.zeros(b.n,dtype=np.int64)
    capital=loans=personal=received=bought=contested=new_cash=new_count=offers=premium=0
    for j in order:
        u=listings[j]
        seller=b.investor[u]
        reserve=int(b.price[u])
        # Empty units earn only half a normal year's expected net rent. Prices
        # are capped by current yield, available funds and a 12% bid premium.
        net=int(b.rent[u])* (12 if occupied[u] else 6)*58//100
        load=stock+acquired
        cost=230+np.ceil(2*np.sqrt(load)).astype(int)
        operating=np.maximum(0,net-600*(load>=b.capacity))
        # A buyer can always make its cash-only bid. Additional debt must
        # leave the required equity return and 1.25x first-year service cover.
        advances=np.minimum(min(b.facility,reserve*b.conditions.leverage//100),operating*8)
        ceilings=bid_limits(cash,operating,cost,advances)
        if "cap" in rules:
            ceilings[combined[group]>=rules["cap"]]=0
        # A buyer offers a fraction of its surplus, not the entire valuation.
        firms=np.flatnonzero((ceilings>=reserve)&(b.controller!=seller if seller>=0 else True))
        homes=retail[(room[retail]>=reserve)&(retail!=seller)&(h.unit[retail]!=u)]
        limits=np.minimum(room[homes],net*10000//(250+10*holdings[homes]))
        eligible=limits>=reserve
        homes=homes[eligible]
        values=np.concatenate((ceilings[firms],limits[eligible]))
        if not len(values):
            continue
        surplus=values-reserve
        prices=reserve+surplus*(reserve*12//100)//(surplus+max(1,reserve*36//100))
        best=int(prices.max())
        tied=np.flatnonzero(prices==best)
        k=tied[int(priority[j])%len(tied)]
        second=int(np.partition(prices,-2)[-2]) if len(values)>1 else None
        offers+=len(values)
        contested+=int(second is not None)
        premium+=best-reserve
        loan=0
        if k<len(firms):
            buyer=firms[k]
            loan=max(0,best-int(cash[buyer]))
            if loan>advances[buyer] or best-loan>cash[buyer]:
                raise ArithmeticError("Bid exceeds funding")
            b.facility-=loan
            b.lien[u]=loan
            b.instalment[u]=(loan+19)//20
            cash[buyer]-=best-loan
            b.balance[buyer]-=best-loan
            b.owner[u]=buyer
            b.investor[u]=-1
            acquired[buyer]+=1
            combined[group[buyer]]+=1
            loans+=loan
            capital+=best
        else:
            buyer=homes[k-len(firms)]
            room[buyer]-=best
            h.cash[buyer]-=best
            b.owner[u]=PRIVATE
            b.investor[u]=buyer
            holdings[buyer]+=1
            bought+=1
            personal+=best
        if fresh[u]:
            b.development+=best
            new_cash+=best
            new_count+=1
        elif seller>=0:
            h.cash[seller]+=best
            received+=best
            holdings[seller]-=1
        if b.journal:
            b.journal.contract(u,"newSale" if fresh[u] else "bid",best,loan,
                               bids=len(values),second=second,reserve=reserve)
        b.price[u]=best
    b.acquired+=acquired
    if not np.array_equal(b.portfolios(),stock+acquired) or (b.balance<0).any():
        raise ArithmeticError("Unfunded investment")
    return dict(acquired=int(acquired.sum()),acquisitionCost=capital,privateCost=personal,
                privateProceeds=received,investorPurchases=bought,contested=contested,
                newSold=new_count,newProceeds=new_cash,offers=offers,premium=premium,
                investorIssued=loans,listed=len(listings))


def discharge(b,units,prices):
    """Clear the old lender from gross proceeds first. No second claim on the buyer."""
    owners=b.owner[units]
    principal=b.lien[units]
    paid=np.minimum(principal,prices)
    np.subtract.at(b.balance,owners,paid)
    b.facility+=int(paid.sum())
    b.lien[units]=b.instalment[units]=b.missed[units]=0
    return int(principal.sum()),int(paid.sum())


def service(b,h):
    """Rent and reserves fund staff and unit loans. Two missed payments trigger sale."""
    from .property import PRIVATE
    charge=np.maximum(0,b.portfolios()-b.capacity)*600 if b.conditions.auction else np.zeros(b.n,int)
    b.service_cost=np.minimum(b.balance,charge)
    b.balance-=b.service_cost
    interest=principal=forgone=0
    for u in np.flatnonzero(b.lien):
        firm=b.owner[u]
        if firm<0:
            raise ArithmeticError("Corporate security without a corporate borrower")
        fee=int(b.lien[u])*5//100
        due=min(int(b.lien[u]),int(b.instalment[u]))
        received=min(fee,int(b.balance[firm]))
        paid=min(due,int(b.balance[firm])-received)
        interest+=received
        forgone+=fee-received
        principal+=paid
        b.balance[firm]-=received+paid
        b.lien[u]-=paid
        b.missed[u]=0 if paid==due else b.missed[u]+1
    b.facility+=principal+interest
    if b.journal:
        b.journal.capture(b,h,"principal")
    ids=np.flatnonzero(b.missed>=2)
    sales=b.price[ids]*85//100
    np.add.at(b.balance,b.owner[ids],sales)
    retired,recovered=discharge(b,ids,sales)
    b.owner[ids]=PRIVATE
    if b.journal:
        for u,price in zip(ids,sales):
            b.journal.contract(u,"seizure",price)
        b.journal.capture(b,h,"seizure")
    return dict(investorPrincipal=principal,investorInterest=interest,investorSeized=len(ids),
                unpaidInterest=forgone,
                seizedPrice=int(sales.sum()),seizedDebt=retired,seizedRecovery=recovered,
                investorDebt=int(b.lien.sum()),facility=b.facility,
                servicing=int(b.service_cost.sum()),serviceGap=int((charge-b.service_cost).sum()))
