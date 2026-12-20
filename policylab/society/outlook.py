"""Use completed employment diaries to price a course before this year's job search."""
import numpy as np


def update(previous,observed,seen,weight):
    """First observation in full, then a weighted average rounded to the nearest unit."""
    return np.where(seen,((100-weight)*previous+weight*observed+50)//100,observed)


class Outlook:
    def __init__(self,f,idx,scores,train):
        t,p = f.calendar,f.p
        self.idx = idx
        self.people,self.homes = p.id,p.home
        # Resident arrays grow with births and arrivals. A new adult has no diary yet.
        empty = np.zeros_like(p.id)
        self.years = getattr(p,"diaries",empty)
        self.seen = self.years>0
        self.hours = getattr(p,"expectedHours",empty)
        self.pay = getattr(p,"expectedPay",empty)
        self.transfer = empty
        self.original = scores.argmax(axis=1)
        # Use a provisional care split before any course is bought. A loss is
        # incremental to existing commitments, never the entire cost of care.
        care,_ = t.split(f,self if f.conditions.outlook==2 else None)
        available = 12*(t.free[idx]-care[idx])
        self.available = available
        self.eligible = (self.seen[idx] & np.isfinite(scores[:,train]) &
                         (t.free[idx]>=t.study) & (t.room[p.home[idx]]>=t.study))
        hours = self.hours[idx]
        lost = np.maximum(0,np.minimum(hours,available)-np.maximum(0,available-12*t.study))
        self.lost = np.where(self.eligible,lost,0)
        self.cost = (self.lost*self.pay[idx]+hours//2)//np.maximum(1,hours)
        # Bound this correction by the existing 12-point premium for having work.
        # Forgoing one tuition fee in pay corresponds to half that premium.
        self.penalty = 12*self.cost/(1200+self.cost)

    def close(self,f):
        from .choices import CAREER, TRAIN
        t,p,d = f.calendar,f.p,f.decisions
        idx = self.idx
        # Construction and provider shifts are already booked before the decision.
        # They must not be extrapolated a second time as ordinary employment.
        worked = t.worked.sum(axis=0)
        pay = p.wage-getattr(t,"staff_pay",0)
        building = f.plants.construction_wage
        pay[:len(building)] -= building
        if np.any(pay<0) or np.any(worked>12*t.month):
            raise ArithmeticError("Invalid employment diary")
        weight = f.conditions.recentWeight
        p.expectedHours = update(self.hours,worked,self.seen,weight)
        p.expectedPay = update(self.pay,pay,self.seen,weight)
        p.diaries = self.years.copy()
        p.diaries[idx] += 1
        self.observed = worked
        self.actual = p.plan[idx]
        self.enrolled = d.trained[idx]
        changed = self.original!=self.actual
        if np.any(changed & ((self.original!=TRAIN)|(self.cost<=0))):
            raise ArithmeticError("Unexplained change of priority")
        tracked = idx[self.seen[idx]]
        moved = self.transfer[idx]
        priority = 4*changed+2*(moved!=0)+(self.cost>0)
        case = self.record(int(priority.argmax())) if priority.any() else None
        return dict(outlook=f.conditions.outlook,forecastPeople=len(tracked),
                    forecastHours=int(self.hours[tracked].sum()),observedHours=int(worked[tracked].sum()),
                    forecastError=int(np.abs(self.hours[tracked]-worked[tracked]).sum()),
                    courseAtRisk=int((self.cost>0).sum()),reconsidered=int(changed.sum()),
                    choseWork=int((changed & (self.actual==CAREER)).sum()),
                    careAdjusted=int((moved!=0).sum()),careMoved=12*int(moved[moved>0].sum()),
                    outlookCase=case)

    def record(self,row):
        j = self.idx[row]
        return dict(person=int(self.people[j]),household=int(self.homes[j])+1,
                    observations=int(self.years[j]),forecast=int(self.hours[j]),pay=int(self.pay[j]),
                    observed=int(self.observed[j]),available=int(self.available[row]),
                    eligible=bool(self.eligible[row]),lost=int(self.lost[row]),cost=int(self.cost[row]),
                    penalty=round(float(self.penalty[row]),2),without=int(self.original[row]),
                    chosen=int(self.actual[row]),enrolled=bool(self.enrolled[row]),
                    careChange=12*int(self.transfer[j]))
