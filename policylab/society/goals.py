"""One household envelope for reserve top-ups, tuition and a down payment."""
import numpy as np

from .ownership import totals

BUFFER, SCHOOL, HOME = range(3)
FIELDS = ("lifeBudget","goalSpent","goalShort","goalSwitches","schoolSpent","homeSpent","bufferSpent")


def begin(family,idx):
    # All information is known at the start of the year. Goals use one deadline
    # and are repriced when the dwelling, family or income changes.
    from .property import SELF, FREE
    h,p,b = family.h,family.p,family.units
    n = len(h.live)
    people = p.home[idx]
    active = h.target>0
    eligible = (p.age[idx]<65)&(p.craft[idx]<100)
    jobless = totals(people,eligible & ~p.work[idx],n)
    courses = totals(people,eligible,n)
    tenants = active & ~np.isin(b.title(h),[SELF,FREE])
    price = b.price[h.unit]
    supported = np.minimum(price-price//10,np.maximum(0,h.gross*32//100-price//80)*12)
    gap = np.maximum(0,h.target-h.fund)
    h.bufferNeed = (gap+h.remaining-1)//h.remaining
    h.schoolNeed = (courses>0)*1200
    h.homeNeed = np.where(tenants,np.maximum(0,price-supported-h.security),0)
    h.envelope = np.where(active,np.maximum(0,h.cash-h.basis-h.arrears),0)
    needs = np.stack((h.bufferNeed,h.schoolNeed,h.homeNeed))
    prior = getattr(h,"topGoal",np.zeros(n,dtype=int))
    scores = np.stack((
        45+55*h.stress+25*gap//np.maximum(1,h.target)+15*(h.remaining==1),
        32+46*(jobless>0)+12*(h.kids>0),
        42+18*(h.kids>0)+21*(h.envelope>=h.homeNeed)+12*(h.remaining==1)))
    scores += 6*(np.arange(1,4)[:,None]==prior)
    order = np.argsort(-np.where(needs>0,scores,-1),axis=0,kind="stable")
    h.topGoal = np.where(needs.sum(axis=0)>0,order[0]+1,0)
    h.goalChanged = (prior>0)&(h.topGoal>0)&(h.topGoal!=prior)
    free = h.envelope.copy()
    rows = np.arange(n)
    allocated = np.zeros_like(needs)
    for goal in order:
        portion = np.minimum(needs[goal,rows],free)
        # One course is indivisible. A failed bid leaves money for the next goal.
        portion[(goal==SCHOOL)&(portion<1200)] = 0
        allocated[goal,rows] = portion
        free -= portion
    h.bufferBudget,h.schoolBudget,h.homeBudget = allocated
    h.committed = h.bufferBudget+h.homeBudget
    h.goalGap = needs.sum(axis=0)-allocated.sum(axis=0)
    if np.any(free<0) or np.any(allocated>needs) or np.any(h.goalGap<0):
        raise ArithmeticError("Overcommitted life goals")


def report(h):
    if not hasattr(h,"envelope"):
        return dict.fromkeys(FIELDS,0)
    costs = h.extra+h.schoolOut+h.homeOut
    if (np.any(h.schoolOut>h.schoolBudget) or np.any(h.homeOut>h.homeBudget)
            or np.any(h.extra>h.bufferBudget) or np.any(costs>h.envelope)
            or np.any(h.bufferBudget+h.schoolBudget+h.homeBudget>h.envelope)):
        raise ArithmeticError("One cash balance spent twice on competing goals")
    # The viewer can inspect a real trade-off even if the tracked family has no goal.
    competing = ((h.goalGap>0)&(h.envelope>0)&((h.bufferNeed>0).astype(int)
                 +(h.schoolNeed>0)+(h.homeNeed>0)>=2))
    case = None
    if competing.any():
        weight = 2*((h.bufferNeed>0)&(h.schoolNeed>0)&(h.homeNeed>0))+(costs>0)
        i = int(np.argmax(np.where(competing,weight,-1)))
        case = dict(household=i+1,**profile(h,i))
    return dict(lifeBudget=int(h.envelope.sum()),goalSpent=int(costs.sum()),goalCase=case,
                goalShort=int((h.goalGap>0).sum()),goalSwitches=int(h.goalChanged.sum()),
                schoolSpent=int(h.schoolOut.sum()),homeSpent=int(h.homeOut.sum()),
                bufferSpent=int(h.extra.sum()),priorities=np.bincount(h.topGoal,minlength=4)[1:].tolist(),
                homeGoals=int((h.homeOut>0).sum()),schoolGoals=int((h.schoolOut>0).sum()),
                bufferGoals=int((h.extra>0).sum()),reserved=int((h.bufferBudget+h.schoolBudget+h.homeBudget).sum()))


def profile(h,i):
    if not h.target[i]:
        return None
    return dict(primary=int(h.topGoal[i]),changed=bool(h.goalChanged[i]),available=int(h.envelope[i]),
                deadline=int(h.dueYear[i]),
                short=int(h.goalGap[i]),spent=[int(h.extra[i]),int(h.schoolOut[i]),int(h.homeOut[i])],
                need=[int(h.bufferNeed[i]),int(h.schoolNeed[i]),int(h.homeNeed[i])],
                budget=[int(h.bufferBudget[i]),int(h.schoolBudget[i]),int(h.homeBudget[i])])
