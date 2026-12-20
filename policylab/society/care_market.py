"""Child-hours bought from district providers, backed by resident shifts and a public appropriation."""
import numpy as np

from ..state.policy import BASE
from .childcare import slots
from .crisis import ceiling
from .ownership import totals


def fund(claims,priority,ties,units):
    """Allocate whole monthly hours in the same statewide priority order as local queues."""
    order = np.lexsort((np.arange(len(claims)),ties,-priority))
    awarded = np.zeros_like(claims)
    before = claims[order].cumsum()-claims[order]
    awarded[order] = np.minimum(claims[order],np.maximum(0,units-before))
    return awarded


def workforce(t,f,rng,wage):
    """Draw a common local pool for both services, before school and industrial hiring."""
    p,h = f.p,f.h
    previous = getattr(p,"careWorker",np.zeros_like(p.alive))
    # No provider buys its own hours. Restrict this experiment to adults without
    # children in their home. A higher offer attracts more of the local pool.
    willing = rng.get(p.id,"care applicants",1000)*np.maximum(1,p.potential)<80*wage*1800
    eligible = (p.alive & (p.age>=18) & (p.age<65) & (h.kids[p.home]==0)
                & (previous | (~p.work & willing)))
    available = np.minimum(150,t.free)*eligible
    order = np.lexsort((p.id,rng.get(p.id,"care shifts",2**40),~previous)).argsort()
    return available,order


def arrange(t,f,rng,floor=None):
    p,h,c = f.p,f.h,f.conditions
    region,n = h.region,len(h.live)
    staff_area = region[p.home]
    districts = len(f.districtHomes)
    wage = max(c.careWage,((BASE.wage if floor is None else floor)+99)//100)
    inputs = c.careOverhead
    roster,order = workforce(t,f,rng,wage)
    t.shift = np.zeros_like(p.id)
    t.discounts = {}
    limit = ceiling(f,rng.year)
    budget = f.original*c.careBudget if c.careMode>=2 else 0
    opening = int(f.budget)
    authorized = budget if limit is None else min(budget,max(0,opening+limit))
    remaining = authorized
    expansion = purchases = benefits = extra = 0
    helped = np.zeros(n,bool)
    value = np.zeros_like(h.cash)
    np.maximum.at(value,p.home[t.idx],np.maximum(p.wage[t.idx],p.potential[t.idx]))
    cash = np.maximum(0,h.cash-h.arrears-13200*h.adults-6900*h.kids)
    young = totals(p.home,p.alive & (p.age>=2) & (p.age<6),n)
    ties = rng.get(h.key,"childcare places",2**40)
    offers = [(max(c.nurseryRate,(wage+4)//5+inputs),"nursery",c.nurseryHours,5),
              (max(c.nannyRate,wage+inputs),"nanny",c.nannyHours,1)]
    for rate,key,supply,ratio in sorted(offers,key=lambda x:x[0]):
        price = 12*rate
        gap = np.maximum(0,-t.room)
        priority = 2*(gap>0)+(h.adults==1)
        allowed = t.need-t.purchased
        if key=="nursery":
            allowed = np.minimum(allowed,2*c.careHours*young)
        if not supply:
            allowed = np.zeros_like(allowed)
        hours = totals(staff_area,roster,districts)
        base = f.districtHomes*supply//100
        capacity = np.minimum(base,hours*ratio)
        desired = np.where(value>=1800*rate,allowed,np.minimum(gap,allowed))
        requests = np.minimum(cash//price,desired)
        discount = np.zeros_like(cash)
        added = np.zeros_like(capacity)
        if c.careMode==2 and supply:
            # Temporary rooms/equipment cost another input bundle. Only pay
            # for occupied places beyond the district's normal limit.
            regular = slots(region,requests,capacity,priority,ties)[0]
            eligible = slots(region,requests-regular,hours*ratio-capacity,priority,ties)[0]
            plus = fund(eligible,priority,ties,remaining//(12*inputs))
            added = totals(region,plus,districts)
            capacity += added
            assigned,used,demand = slots(region,requests,capacity,priority,ties)
        elif c.careMode in (3,4) and remaining:
            if c.careMode==3:
                unit = price//2
                wanted = np.where(value>=900*rate,allowed,np.minimum(gap,allowed))
                claim = np.minimum(cash//unit,wanted)
            else:
                # Cover only hours the adults cannot cover and cannot self-finance.
                unit = price
                claim = np.maximum(0,np.minimum(gap,allowed)-cash//price)
            feasible = slots(region,claim,capacity,priority,ties)[0]
            subsidized = fund(feasible,priority,ties,remaining//unit)
            discount = subsidized*unit
            left = cash-(price-unit)*subsidized
            rest = np.minimum(left//price,np.maximum(0,desired-subsidized))
            taken = totals(region,subsidized,districts)
            ordinary = slots(region,rest,capacity-taken,priority,ties)[0]
            assigned = subsidized+ordinary
            requests = subsidized+rest
            used = totals(region,assigned,districts)
            demand = totals(region,requests,districts)
        else:
            assigned,used,demand = slots(region,requests,capacity,priority,ties)

        # A nursery shift opens a whole group. Leave the incomplete block
        # on the waiting list, and pay only for delivered, funded child-hours.
        if ratio>1:
            complete = used//ratio*ratio
            assigned,used,_ = slots(region,assigned,complete,priority,ties)
            if c.careMode in (3,4) and remaining:
                discount = np.minimum(discount,assigned*unit)
            added = np.maximum(0,used-base)
            capacity = np.minimum(base+added,hours*ratio)
        shifts = used//ratio
        worked = slots(staff_area,roster,shifts,np.zeros_like(roster),order)[0]
        roster -= worked
        t.shift += worked
        charge = assigned*price-discount
        h.cash -= charge
        cash -= charge
        t.purchased += assigned
        t.room += assigned
        t.services[key] = (assigned,charge,requests)
        t.discounts[key] = discount
        helped |= discount>0
        grant = totals(region,discount,districts)
        opening_cost = added*12*inputs
        remaining -= int(grant.sum()+opening_cost.sum())
        costs = used*12*inputs+opening_cost
        receipts = used*price+opening_cost
        pay = shifts*12*wage
        expansion += int(opening_cost.sum())
        extra += int(added.sum())*12
        purchases += int(costs.sum())
        benefits += int(grant.sum())
        t.providers[key] = dict(capacity=capacity.tolist(),used=used.tolist(),demand=demand.tolist(),
            rate=rate,ratio=ratio,receipts=receipts.tolist(),base=base.tolist(),available=hours.tolist(),
            shifts=shifts.tolist(),payroll=pay.tolist(),inputs=costs.tolist(),discount=grant.tolist(),
            added=added.tolist(),paid=totals(region,charge,districts).tolist())
        if (np.any(charge<0) or np.any(cash<0) or np.any(t.purchased>t.need) or np.any(receipts<pay+costs)
                or np.any(assigned>requests) or np.any(roster<0)
                or not np.array_equal(totals(staff_area,worked,districts),shifts)
                or not np.array_equal(receipts,totals(region,charge,districts)+grant+opening_cost)):
            raise ArithmeticError("Unmatched care hours or provider payments")
    t.free -= t.shift
    t.room -= totals(p.home,t.shift,n)
    t.staff_pay = t.shift*12*wage
    p.careWorker = t.shift>0
    payroll = int(t.staff_pay.sum())
    spent = expansion+benefits
    received = sum(sum(b["receipts"]) for b in t.providers.values())
    if not 0<=remaining==authorized-spent or np.any(t.free<0):
        raise ArithmeticError("Exceeded the appropriation or staff roster")
    f.budget -= spent
    t.market = dict(careMode=c.careMode,careWage=wage,careOverhead=inputs,careOpening=opening,
                    careBudget=budget,careAuthorized=authorized,carePublic=spent,careUnused=remaining,
                    careDiscount=benefits,careExpansion=expansion,careAdded=extra,
                    careHelped=int(helped.sum()),careStaff=int(p.careWorker.sum()),
                    careStaffHours=int(t.shift.sum())*12,carePayroll=payroll,careInputs=purchases,
                    careSurplus=received-purchases-payroll)
