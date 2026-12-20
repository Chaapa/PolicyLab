"""Annual external state notes and independent checks of the three operating banks."""
import numpy as np

from ..state.industry import allocate
from . import crisis


def service(opening,limit,month,notes):
    """Cents. Each creditor holds a one-year claim until December."""
    principal = max(0,-int(opening))
    outside = min(principal,limit)-int(notes.sum())
    if outside<0:
        raise ArithmeticError("State notes exceed prior principal")
    def due(annual):
        return annual*month//12-annual*(month-1)//12
    local = due(notes*4)
    return int(local.sum())+due(outside*4+max(0,principal-limit)*8),local


def apportion(amount,claims,ties):
    # Large imported programs can exceed int64 during the multiplication.
    if amount*int(claims.max(initial=0))<=np.iinfo(np.int64).max:
        return allocate(amount,claims,ties)
    total = int(claims.sum())
    products = claims.astype(object)*int(amount)
    rest = products%total
    result = (products//total).astype(np.int64)
    left = amount-int(result.sum())
    result[np.lexsort((ties,-rest))[:left]] += 1
    return result


def allocation(priority, requested, ceiling, taxes, target):
    """Return authorized grants and earmarked cash, both in whole dollars."""
    cap = min(max(0, taxes), target)
    if not priority:
        return (requested if ceiling is None else min(requested, ceiling)), 0
    if ceiling is None:
        return requested, cap
    if priority == 1 and requested + cap > ceiling:
        reserve = ceiling * cap // (requested + cap)
    else:
        reserve = min(ceiling, cap)
    return min(requested, ceiling - reserve), reserve


def transfers(family,tax,parts,benefits,rng,audit=None):
    """Scale this year's appropriations together before any recipient spends them."""
    cfg = family.conditions
    requested = sum(int(a.sum()) for a in parts.values())
    taxes = int(tax.sum())
    cash = family.budget+taxes
    limit = family.original*cfg.publicLimit
    available = crisis.ceiling(family,rng.year)
    envelope = max(0,cash+available) if cfg.funding else None
    target = (cfg.audit if audit is None else audit)*int(family.p.alive.sum())
    authorized, reserve = allocation(cfg.spendingPriority,requested,envelope,taxes,target)
    if authorized<requested:
        claims = np.stack(list(parts.values()))
        order = np.concatenate([rng.get(family.h.key,"appropriation "+name,2**40) for name in parts])
        awards = apportion(authorized,claims.ravel(),order).reshape(claims.shape)
        parts = dict(zip(parts,awards,strict=True))
    grant = np.zeros_like(tax)
    for name,value in parts.items():
        grant += value
        if name in benefits:
            entry = benefits[name]
            entry.update(requested=entry["amount"],amount=int(value.sum()),
                         fundedHomes=int((value>0).sum()))
    if int(grant.sum())!=authorized:
        raise ArithmeticError("Unmatched transfer authorization")
    return grant,dict(aidRequested=requested,aidDenied=requested-authorized,
                      spendingPriority=cfg.spendingPriority,auditRequested=target,auditReserve=reserve,
                      fundingCash=cash,publicLimit=limit if cfg.funding else None,issueLimit=available)


def close(family,e):
    prior = max(0,-family.history[-1]["budget"])
    settlement = crisis.settle(family,e,apportion)
    debt = max(0,-family.budget)
    limit = e["issueLimit"]
    regular = debt if limit is None else min(debt,limit)
    bank = family.plants.market.system
    if family.wallets:
        settlement.update(family.wallets.mature(family,e["lenders"]))
    # Mature old notes, then invest only excess liquidity in the new issue.
    # The swap itself leaves equity unchanged.
    funds = np.maximum(0,bank.reserves-(bank.deposits*bank.liquidity+99)//100)//100
    if family.wallets:
        # Keep enough liquid reserves to settle an estate or departure before
        # next January's secondary market opens. Existing liquidity counts.
        funds = np.minimum(funds,bank.reserves//100-family.wallets.next)
    funds[(bank.capital<=0)|bank.closed|np.array([b["reopened"] for b in e["lenders"]])] = 0
    local = min(regular,int(funds.sum())) if limit is not None else 0
    bank.notes = apportion(local,funds,np.arange(len(funds)))
    for k,item in enumerate(e["lenders"]):
        item["notes"] = int(bank.notes[k])*100
        item["cash"] = item["reserves"]-item["notes"]
    return dict(noteOpening=prior,regularDebt=regular,emergencyDebt=debt-regular,
                localDebt=int(bank.notes.sum()),outsideDebt=debt-int(bank.notes.sum()),
                **settlement)


class BankYear:
    """Capture flows after collateral sales, in cents. Reconcile each book separately."""
    def __init__(self,bank):
        self.opening = {k:getattr(bank,k).copy() for k in ("capital","deposits","reserves","credit")}
        self.open_notes = bank.notes.copy()
        self.coupons = np.zeros_like(bank.credit)
        self.flows = {k:np.zeros_like(bank.credit) for k in
                      ("advances","repayments","receipts","losses","recovery")}

    def post(self,bank,coupons):
        if coupons is not None:
            self.coupons += coupons
            bank.reserves += coupons
            bank.capital += coupons
        for key in self.flows:
            self.flows[key] += getattr(bank,key)

    def closing(self,bank):
        start,a = self.opening,self.flows
        net = a["advances"]-a["repayments"]
        if (not np.array_equal(self.coupons,self.open_notes*4) or np.any(a["recovery"]>a["losses"]) or
            not np.array_equal(bank.credit,start["credit"]+net-a["losses"]) or
            not np.array_equal(bank.capital,start["capital"]+a["receipts"]+a["recovery"]+self.coupons-a["losses"]) or
            not np.array_equal(bank.reserves,start["reserves"]+a["receipts"]+a["recovery"]+self.coupons) or
            not np.array_equal(bank.deposits,start["deposits"]+net)):
            raise ArithmeticError("Bank cash, principal or equity mismatch")
        return [dict(loans=int(bank.credit[k]),capital=int(bank.capital[k]),
                     deposits=int(bank.deposits[k]),reserves=int(bank.reserves[k]),
                     priorNotes=int(self.open_notes[k])*100,coupon=int(self.coupons[k]),
                     prior=int(start["credit"][k]),equity=int(start["capital"][k]),
                     **{name:int(value[k]) for name,value in a.items()}) for k in range(3)]
