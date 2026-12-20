"""Temporary demand shock, December note settlement and bank resolution."""
import numpy as np


def in_window(cfg,year):
    return cfg.shockYear<=year<cfg.shockYear+cfg.shockYears


def conditions(cfg,year):
    # Always derive from the original settings. Inventories, loans and contracts persist.
    depth = cfg.shockDepth if in_window(cfg,year) else 0
    return dict(shock=depth,exportDemand=max(25,cfg.exports*(100-depth)//100),
                importCost=min(250,cfg.imports*(100+depth)//100),
                creditAvailable=cfg.creditSupply*(100-depth)//100)


def ceiling(family,year):
    cfg = family.conditions
    if not cfg.funding:
        return None
    limit = family.original*cfg.publicLimit
    if in_window(cfg,year) and cfg.rollover<100:
        prior = max(0,-family.history[-1]["budget"])
        return min(limit,prior*cfg.rollover//100)
    return limit


def resolve(bank,books,mode,delay=0):
    """One outside fund. First handle current failures, then fully elapsed closures."""
    was_closed = bank.closed.copy()
    failure = (bank.capital<=0) & ~was_closed & (mode>0)
    idle = np.where(was_closed,getattr(bank,"idle",0)+1,0)
    ready = was_closed & (delay>0) & (idle>=delay) & (mode>0)
    aid = np.zeros_like(bank.capital)
    opening = bank.backstop
    target = np.maximum(1,getattr(bank,"initial_equity",np.ones_like(aid)))
    needs = np.maximum(0,target-bank.capital)
    reopened = np.zeros_like(was_closed)
    # A bank in run-off services existing claims until the end of its last idle year.
    for candidates,late in ((failure & (mode==2),False),(ready,True)):
        for k in sorted(np.flatnonzero(candidates),key=lambda j:(needs[j],j)):
            cost = int(needs[k])
            if cost<=bank.backstop:
                aid[k] = cost
                bank.backstop -= cost
                reopened[k] = late
    bank.capital += aid
    bank.reserves += aid
    bank.closed = (was_closed & ~reopened) | (failure & (aid==0))
    bank.idle = idle
    for k,item in enumerate(books):
        item.update(capital=int(bank.capital[k]),reserves=int(bank.reserves[k]),
                    failed=bool(failure[k]),closed=bool(bank.closed[k]),injection=int(aid[k]),
                    idleYears=int(idle[k]),reopenReady=bool(ready[k]),reopened=bool(reopened[k]),
                    targetCapital=int(target[k]))
    return dict(bankFailures=int(failure.sum()),banksClosed=int(bank.closed.sum()),
                recapitalized=int(((aid>0)&failure).sum()),bankAid=int(aid.sum())/100,
                safetyOpening=opening,safetyLeft=bank.backstop,resolutionMode=mode,
                reopenYears=delay,banksReopened=int(reopened.sum()),reopenDenied=int((ready&~reopened).sum()),
                reopenSpent=int(aid[reopened].sum())/100)


def settle(family,e,apportion):
    """Default only on unpaid maturing principal, after tax and mandatory payments."""
    bank = family.plants.market.system
    prior = max(0,-family.history[-1]["budget"])
    need = max(0,-family.budget)
    limit = e["issueLimit"]
    cfg = family.conditions
    restricted = cfg.funding and cfg.rollover<100 and in_window(cfg,family.history[-1]["year"]+1)
    loss = max(0,min(prior,need)-limit) if restricted else 0
    claims = np.append(bank.notes,prior-int(bank.notes.sum()))
    if np.any(claims<0):
        raise ArithmeticError("Unmatched note ownership")
    shares = apportion(loss,claims,np.arange(len(claims))) if loss else np.zeros_like(claims)
    if int(shares.sum())!=loss or np.any(shares>claims):
        raise ArithmeticError("Invalid default allocation")
    family.budget += loss
    # Cancel old assets before new placement. Treasury and notes in dollars,
    # bank balance sheets and outside capital transfers in cents.
    bank.reserves -= shares[:-1]*100
    bank.capital -= shares[:-1]*100
    for item,amount in zip(e["lenders"],shares[:-1],strict=True):
        item["noteLoss"] = int(amount)*100
    status = resolve(bank,e["lenders"],cfg.resolution,cfg.reopenYears)
    return dict(stateDefault=loss,localWriteoff=int(shares[:-1].sum()),
                externalWriteoff=int(shares[-1]),rollRestricted=bool(restricted),
                rolloverRate=cfg.rollover if restricted else 100,
                publicDraw=max(0,need-prior),publicRepaid=max(0,prior-need),**status)
