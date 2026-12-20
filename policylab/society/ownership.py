"""Direct titles, common control and funded reorganisation in the housing market."""
import numpy as np


def count(keys, n):
    return np.bincount(keys, minlength=n)


def totals(keys, values, n):
    out = np.zeros(n, dtype=np.int64)
    np.add.at(out, keys, values)
    return out


def groups(controller):
    """Unknown controllers cannot be assumed to be the same external owner."""
    distinct = np.where(controller>=0,controller,-1-np.arange(len(controller)))
    return np.unique(distinct,return_inverse=True)[1].reshape(-1)


def portfolio(b,consolidate):
    return groups(b.controller) if consolidate else np.arange(b.n)


def exposure(b,cap,consolidate):
    if cap is None:
        return 0
    units = totals(portfolio(b,consolidate),b.portfolios(),b.n)
    return int(np.maximum(0,units-cap).sum())


def penalties(b,cap,consolidate):
    """Joint liability within a controlled group, limited to its actual balances."""
    group = portfolio(b,consolidate)
    remaining = np.maximum(0,totals(group,b.portfolios(),b.n)-cap)*1200
    owed = int(remaining.sum())
    if not consolidate:
        return owed,np.minimum(b.balance,remaining)
    payment = np.zeros_like(b.balance)
    for j in np.argsort(-b.balance,kind="stable"):
        payment[j] = min(b.balance[j],remaining[group[j]])
        remaining[group[j]] -= payment[j]
    return owed,payment


def reorganize(b,h,rng,rules):
    """A synthetic stress scenario. Retitle real units and pay from company cash.

    The household controls the new firm, with a separate balance. It receives
    the properties in kind and a cash reserve for the first year's overhead.
    Unfunded overhead remains due. Affiliation never creates a home or a loan.
    """
    cap = rules.get("cap")
    cfg = b.conditions
    fee = cfg.filing
    overhead = 3600
    opening = int(b.balance.sum())
    prior = b.n
    parents = []
    moved = 0
    if cfg.affiliate and cap and not rules.get("consolidated"):
        occupied = np.zeros(len(b.owner),bool)
        occupied[h.unit[h.live]] = True
        stock = b.portfolios()
        for j in np.flatnonzero((stock>cap)&(b.controller>=0)):
            units = np.flatnonzero(b.owner==j)
            # Keep a liquid maintenance reserve. Only actual net operating
            # income and avoided statutory exposure motivate an in-kind split.
            reserve = int(b.price[units].sum()//80)
            funds = int(b.balance[j])-reserve-int(b.admin_due[j])
            if funds<fee+overhead:
                continue
            units = units[np.argsort(rng.get(units,"affiliate allocation",2**40),kind="stable")]
            for offset in range(cap,len(units),cap):
                batch = units[offset:offset+cap]
                if funds<fee+overhead:
                    break
                expected = int((b.rent[batch]*occupied[batch]*12*58//100).sum())
                if min(expected,1200*len(batch))<=fee+overhead:
                    break
                b.owner[batch] = prior+len(parents)
                parents.append(j)
                b.balance[j] -= fee+overhead
                funds -= fee+overhead
                moved += len(batch)
    if parents:
        n = len(parents)
        b.controller = np.r_[b.controller,b.controller[parents]]
        b.balance = np.r_[b.balance,np.full(n,overhead,dtype=np.int64)]
        for key in ("start","proceeds","acquired","admin_due"):
            setattr(b,key,np.r_[getattr(b,key),np.zeros(n,dtype=np.int64)])
        b.names.extend(f"Дочерняя компания {j+1}" for j in range(prior,prior+n))
        b.n += n
    if b.n>b.original_firms:
        live = (np.arange(b.n)>=b.original_firms)&(b.portfolios()>0)
        b.admin_due[live] += overhead
    admin = np.minimum(b.balance,b.admin_due)
    b.admin_due -= admin
    b.balance -= admin
    cost = int(admin.sum())+len(parents)*fee
    if int(b.balance.sum())+cost!=opening:
        raise ArithmeticError("Unfunded corporate reorganisation")
    return dict(newAffiliates=len(parents),reassigned=moved,registrationCost=len(parents)*fee,
                managementCost=int(admin.sum()),managementDue=int(b.admin_due.sum()),structureCost=cost)
