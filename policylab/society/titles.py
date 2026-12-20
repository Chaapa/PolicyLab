"""Event history of each physical address. IDs shown to the user start at 1."""
import numpy as np


def positions(b,h):
    """Distinguish a resident owner from a rental investor, including inheritance."""
    party=b.investor.copy()+1
    loan=b.lien.copy()
    occupied=np.flatnonzero(h.live & (b.title(h)==-2))
    units=h.unit[occupied]
    party[units]=occupied+1
    loan[units]=h.loan[occupied]
    return party,loan


def label(owner,family):
    if owner>=0:
        return f"C{owner+1}"
    if owner==-2:
        if not family:
            raise ArithmeticError("Owner-occupied dwelling without a household")
        return f"H{family}"
    if owner==-3:
        return f"L{family}" if family else "outside"
    return "coop" if owner==-1 else "free"


class Titles:
    """Track changes between settlement phases, including multiple sales in a year.

    Closing prices and secured balances are indexed by unit. No pseudo-sales
    are inserted to explain a change of market value or a principal payment.
    """
    def __init__(self,b,h):
        self.owner=b.owner.copy()
        self.family,self.debt=positions(b,h)
        self.book=b.price.copy()
        self.opening=dict(zone=b.zone.tolist(),owner=[label(o,f) for o,f in zip(self.owner,self.family)])
        self.rows=[dict(year=2026,moves=[],price=self.book.tolist(),debt=self.debt.tolist())]
        self.moves=[]
        self.offers={}

    def contract(self,u,kind,price,borrowed=0,**info):
        u=int(u)
        if u in self.offers:
            raise ArithmeticError("Duplicate contract in one settlement phase")
        self.offers[u]=dict(kind=kind,price=int(price),borrowed=int(borrowed),**info)

    def capture(self,b,h,phase):
        family,loans=positions(b,h)
        size=len(self.owner)
        changed=np.flatnonzero((self.owner!=b.owner[:size]) | (self.family!=family[:size]))
        for u in np.r_[changed,np.arange(size,len(b.owner))]:
            new=u>=size
            before=None if new else label(self.owner[u],self.family[u])
            after=label(b.owner[u],family[u])
            old=0 if new else int(self.debt[u])
            current=int(loans[u])
            kind=phase
            quoted=int(b.price[u])
            info=self.offers.pop(int(u),{})
            if info:
                kind=info.pop("kind")
            elif phase in ("sales","market"):
                raise ArithmeticError("Unpriced property transfer")
            elif new:
                kind="build"
            elif before.startswith("H") and after=="coop":
                kind={"estate":"estateSale","merge":"mergerSale","exit":"exitSale"}[phase]
            elif before=="free" and after=="coop":
                kind="released"
            elif phase=="estate":
                kind="inherit" if after!="outside" else "unclaimed"
            paid=kind in ("build","estateSale","mergerSale","exitSale")
            price=info.pop("price",quoted if paid else 0)
            borrowed=info.pop("borrowed",0)
            # Old secured debt passes with gifts and subsidiaries. Sales retire it.
            carry=old if kind in ("inherit","affiliate") else 0
            retired=old-carry
            recovered=min(retired,price) if kind in ("foreclosure","seizure","tenant","buyout") else retired
            if (borrowed>price or borrowed+carry!=current or price<0 or before==after or
                (new and kind!="build")):
                raise ArithmeticError(f"Inconsistent financing for {kind} of {u+1}")
            self.moves.append(dict(unit=int(u+1),kind=kind,seller=before,buyer=after,
                                   price=price,cash=price-borrowed,borrowed=borrowed,
                                   before=old,after=current,paid=recovered,loss=retired-recovered,
                                   value=quoted,**info))
        if self.offers:
            raise ArithmeticError("Payment without a title change")
        self.owner=b.owner.copy()
        self.family,self.debt=family,loans

    def close(self,b,h,year,events):
        family,loans=positions(b,h)
        if (not np.array_equal(self.owner,b.owner) or not np.array_equal(self.family,family)
                or np.any(loans<0) or not np.array_equal(self.debt,loans)):
            raise ArithmeticError("Unrecorded title or lien change")
        built=sum(m["value"] for m in self.moves if m["kind"]=="build")
        # A buyer's cash and loan must match gross consideration, before paying off any old lien.
        groups={"sellers":("tenant","buyout"),"auction":("foreclosure",),
                "constructionCost":("build",),"seizedPrice":("seizure",)}
        for field,kinds in groups.items():
            if sum(m["price"] for m in self.moves if m["kind"] in kinds)!=events[field]:
                raise ArithmeticError(f"Unmatched contracts for {field}")
        transfers=[v for v in self.moves if v["kind"] in ("bid","listed","newSale")]
        if (sum(m["price"] for m in transfers)!=events["acquisitionCost"]+events["privateCost"]
                or sum(m["borrowed"] for m in self.moves)!=events["issued"]+events["investorIssued"]
                or int(loans.sum())!=sum(self.rows[-1]["debt"])+
                   sum(m["after"]-m["before"] for m in self.moves)-events["amortized"]-events["investorPrincipal"]):
            raise ArithmeticError("Unmatched debt or acquisition journal")
        if int(b.price.sum()-self.book.sum())-built!=events["housingGain"]:
            raise ArithmeticError("Construction conflated with a gain in market prices")
        self.rows.append(dict(year=year,moves=self.moves,price=b.price.tolist(),debt=loans.tolist(),
                              revaluation=int(b.price.sum()-self.book.sum())-built))
        self.book=b.price.copy()
        self.moves=[]

    def report(self):
        return dict(opening=self.opening,years=self.rows)
