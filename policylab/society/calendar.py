"""One monthly time budget per adult, shared care and a year of evening classes."""
import numpy as np

from .ownership import totals
from .income import scheduled_hours
from . import childcare


class Calendar:
    def __init__(self,f,idx):
        p,h,c = f.p,f.h,f.conditions
        self.idx = idx
        self.month = c.timeHours
        self.study = c.studyHours
        self.site = np.zeros_like(p.id)
        site = f.plants.construction_wage
        self.site[:len(site)] = np.minimum(self.month,10)*(site>0)
        self.free = np.zeros_like(p.id)
        self.free[idx] = self.month-self.site[idx]
        self.home = p.home
        n = len(h.live)
        # Young children need two shares. Construction shifts have already cleared.
        young = totals(p.home,p.alive & (p.age<6),n)
        self.need = (h.kids+young)*c.careHours
        self.room = totals(self.home,self.free,n)-self.need
        self.purchased = np.zeros_like(self.need)
        self.providers = {}
        self.services = {}
        self.gain = np.zeros_like(p.id)
        self.denied = np.zeros_like(p.alive)
        self.course = np.zeros_like(p.id)
        self.worked = np.zeros((12,len(p.id)),dtype=np.int16)
        self.absent = np.zeros_like(self.worked)

    def enroll(self,j):
        i = self.home[j]
        if self.room[i]<self.study or self.free[j]<self.study:
            self.denied[j] = True
            return False
        self.room[i] -= self.study
        self.course[j] = self.study
        self.free[j] -= self.study
        return True

    def split(self,f,expected=None):
        # Split care in proportion to each adult's uncommitted hours. Cumulative
        # rounding puts exactly the family's required hours on individual diaries.
        p = f.p
        order = self.idx[np.lexsort((p.id[self.idx],self.home[self.idx]))]
        homes = self.home[order]
        def allocate(available,required):
            capacity = totals(homes,available,len(self.need))
            needed = np.minimum(required,capacity)
            after = available.cumsum()-(capacity.cumsum()-capacity)[homes]
            before = after-available
            rate,divisor = needed[homes],np.maximum(1,capacity[homes])
            return after*rate//divisor-before*rate//divisor,needed
        care = np.zeros_like(p.id)
        needed = self.need-self.purchased
        reserved = np.zeros_like(self.free)
        if hasattr(p,"outsideJob") and f.conditions.incomeCycle>=3:
            # The household knows last year's jobs, not the result of this year's hiring.
            local = getattr(p,"schedule",150)
            shifts = np.where(p.employer>=0,local,scheduled_hours(p,f.conditions.incomeLink))
            reserved = p.work*shifts
        if expected is not None:
            reserved = np.where(expected.seen,(expected.hours+6)//12,reserved)
        if reserved.any():
            spare = np.maximum(0,self.free-reserved)
            care[order],covered = allocate(spare[order],needed)
            needed = needed-covered
        extra,covered = allocate(self.free[order]-care[order],needed)
        care[order] += extra
        return care,needed-covered

    def assign(self,f):
        baseline,self.short = self.split(f)
        self.care = baseline
        if f.conditions.outlook==2:
            self.care,short = self.split(f,f.decisions.outlook)
            if not np.array_equal(short,self.short):
                raise ArithmeticError("A change of caregiver changed household coverage")
            f.decisions.outlook.transfer = self.care-baseline
        self.free -= self.care
        target = np.minimum(self.need-self.purchased,totals(self.home,self.free+self.care,len(self.need)))
        if not np.array_equal(totals(self.home,self.care,len(self.need)),target) or np.any(self.free<0):
            raise ArithmeticError("Unassigned care hours")
        f.p.timeLeft = self.free

    def outside(self,plant):
        self.external = plant.external>0
        scheduled = getattr(plant,"outsideHours",150)
        hours = np.minimum(scheduled,self.free)*self.external
        plant.external = plant.external*hours//scheduled
        self.worked[:] = hours

    def post(self,month,people,worked,scheduled):
        if (np.any(self.external[people]) or np.any(worked<0) or np.any(worked>scheduled)
                or np.any(scheduled>self.free[people])):
            raise ArithmeticError("Overlapping work commitments")
        self.worked[month-1,people] = worked
        self.absent[month-1,people] = scheduled-worked

    def close(self,f,events):
        p,h = f.p,f.h
        used = self.worked+self.absent
        idle = self.free-used
        if np.any(idle<0) or np.any((self.course>0)!=f.decisions.trained):
            raise ArithmeticError("Unfunded class or overbooked month")
        hours = self.worked.sum(axis=0)
        service = getattr(self,"shift",0)*12
        employed = (hours+self.site*12+service)>0
        both = (self.course>0)&employed
        local = int(hours[~self.external].sum())
        if local!=sum(m["hours"] for m in events["months"]):
            raise ArithmeticError("Mismatched payroll hours")
        home = self.home
        n = len(h.live)
        # Prefer an actual working student from a family sharing care.
        priority = both*(1+2*(self.care>0)+(h.adults[home]>1))
        case = self.record(f,int(priority.argmax())) if both.any() else None
        return dict(timeBudget=12*self.month*len(self.idx),timeStudents=int((self.course>0).sum()),
                    workStudents=int(both.sum()),timeRefused=int(self.denied.sum()),
                    careNeeded=int(self.need.sum())*12,careUsed=int(self.care.sum())*12,
                    timeShort=int(self.short.sum())*12,studyUsed=int(self.course.sum())*12,
                    siteHours=int(self.site.sum())*12,workHours=int((hours+service).sum()),
                    awayHours=int(self.absent.sum()),freeHours=int(idle.sum()),
                    externalHours=int(hours[self.external].sum()),timeCase=case,
                    careShared=int((totals(home,self.care>0,n)>=2).sum()),**childcare.close(self,f))

    def record(self,f,j):
        p = f.p
        paid = dict(providerHours=int(self.shift[j]),providerPay=int(self.staff_pay[j])) if hasattr(self,"shift") else {}
        return dict(**paid,person=int(p.id[j]),household=int(self.home[j])+1,monthly=self.month,
                    wage=int(p.wage[j]),gain=int(self.gain[j]),care=int(self.care[j]),study=int(self.course[j]),
                    site=int(self.site[j]),available=int(self.free[j]),refused=bool(self.denied[j]),
                    external=bool(self.external[j]),worked=self.worked[:,j].tolist(),
                    absent=self.absent[:,j].tolist())

    def profile(self,f,i):
        return dict(need=int(self.need[i]),short=int(self.short[i]),paidCare=childcare.family(self,i),
                    people=[self.record(f,j) for j in self.idx[self.home[self.idx]==i]])
