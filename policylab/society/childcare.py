"""Annual purchases of monthly child-hours from capacity-limited district providers."""
import numpy as np

from .ownership import totals


def slots(region,requests,capacity,priority,ties):
    """Clear each district independently, with partial allocations to the last buyer."""
    order = np.lexsort((np.arange(len(region)),ties,-priority,region))
    district = region[order]
    demand = totals(region,requests,len(capacity))
    before = requests[order].cumsum()-requests[order]-(demand.cumsum()-demand)[district]
    assigned = np.zeros_like(requests)
    assigned[order] = np.minimum(requests[order],np.maximum(0,capacity[district]-before))
    used = totals(region,assigned,len(capacity))
    if not np.array_equal(used,np.minimum(demand,capacity)) or np.any(assigned<0):
        raise ArithmeticError("Unbalanced childcare queue")
    return assigned,used,demand


def arrange(t,f,rng):
    p,h,c = f.p,f.h,f.conditions
    n = len(h.live)
    region = h.region
    idx = t.idx
    # Compare prices with the best prior annual earning opportunity in this household.
    value = np.zeros_like(h.cash)
    np.maximum.at(value,p.home[idx],np.maximum(p.wage[idx],p.potential[idx]))
    protected = h.arrears+13200*h.adults+6900*h.kids
    available = np.maximum(0,h.cash-protected)
    young = totals(p.home,p.alive & (p.age>=2) & (p.age<6),n)
    eligible = 2*c.careHours*young
    ties = rng.get(h.key,"childcare places",2**40)
    offers = [(c.nurseryRate,"nursery",c.nurseryHours),(c.nannyRate,"nanny",c.nannyHours)]
    # The lower hourly fee goes first. A nanny can cover children of any age.
    for rate,key,supply in sorted(offers,key=lambda x:x[0]):
        capacity = f.districtHomes*supply//100
        remaining = t.need-t.purchased
        allowed = np.minimum(remaining,eligible) if key=="nursery" else remaining
        shortage = np.maximum(0,-t.room)
        desired = np.where(value>=1800*rate,allowed,np.minimum(shortage,allowed))
        requests = np.minimum(available//(12*rate),desired) if supply else np.zeros_like(available)
        priority = 2*(shortage>0)+(h.adults==1)
        paid,used,demand = slots(region,requests,capacity,priority,ties)
        charge = paid*rate*12
        h.cash -= charge
        available -= charge
        t.purchased += paid
        t.room += paid
        t.services[key] = (paid,charge,requests)
        t.providers[key] = dict(capacity=capacity.tolist(),demand=demand.tolist(),used=used.tolist(),
                                rate=rate,receipts=(used*rate*12).tolist())
        if int(charge.sum())!=sum(t.providers[key]["receipts"]) or np.any(available<0):
            raise ArithmeticError("Unmatched provider receipt")
    if np.any(t.purchased>t.need) or np.any(h.cash<0):
        raise ArithmeticError("Overpaid childcare")


def family(t,i):
    data = {}
    for key,(paid,charge,requests) in t.services.items():
        data[key] = dict(hours=int(paid[i]),fee=int(charge[i]),requested=int(requests[i]))
        if hasattr(t,"discounts"):
            data[key]["subsidy"] = int(t.discounts[key][i])
    return data


def close(t,f):
    out = dict(nurseryUsed=0,nannyUsed=0,nurseryPaid=0,nannyPaid=0,careBuyers=0,
               careWaiting=0,careReceipts=0,careCase=None,
               careShortHomes=int((t.short>0).sum()),careNoRequest=int((t.short>0).sum()))
    if not t.services:
        return out
    waiting = np.zeros_like(t.need)
    out["providers"] = t.providers
    for key,(paid,charge,requests) in t.services.items():
        waiting += requests-paid
        out[key+"Used"] = 12*int(paid.sum())
        out[key+"Paid"] = int(charge.sum())
        out["careReceipts"] += sum(t.providers[key]["receipts"])
    # A rejected request may be filled by the second provider. Count a household once.
    waiting = np.minimum(waiting,t.need-t.purchased)
    out["careWaiting"] = int((waiting>0).sum())
    out["careBuyers"] = int((t.purchased>0).sum())
    requested = sum(x[2] for x in t.services.values())
    out["careNoRequest"] = int(((t.short>0)&(requested==0)).sum())
    if out["careBuyers"]:
        course = totals(t.home,t.course>0,len(t.need))>0
        both = (t.services["nursery"][0]>0)&(t.services["nanny"][0]>0)
        high = (t.purchased>0)*(1+4*course+2*both+(waiting>0))
        i = int(high.argmax())
        out["careCase"] = dict(household=i+1,district=int(f.h.region[i]),**t.profile(f,i))
    return out
