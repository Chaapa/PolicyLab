"""Annual participation, individual local contracts and within-year vacancies."""
import numpy as np

from .choices import CAREER


def contracts(p,run,branch,primary):
    panel = run.law if branch else run.base
    h = run.ending_worlds[branch].h
    december = panel.households.wage.to_numpy()[-len(h.id):]
    p.schedule = np.where(primary,h.hours[p.home],150)
    p.contract = np.where(p.employer>=0,december[p.home],0)


def capacity(f,floor):
    cost = np.minimum(10000,f.base_wage*10000//max(1,floor))
    seats = (f.staff*f.utilization*cost+50_000_000)//100_000_000
    return np.where(f.closed,0,np.minimum(seats,f.max_jobs))


def retain(f,p,h,people,seats,score,floor):
    """Use last December's contract where the opening can still be filled."""
    previous = p.employer[people]
    same = ((previous>=0) & (f.region[previous]==h.region[p.home[people]]) &
            (f.sector[previous]==p.trade[people]) & (seats[previous]>0))
    idx = np.flatnonzero(same)
    idx = idx[np.lexsort((-score[idx],previous[idx]))]
    firms = previous[idx]
    position = np.arange(len(idx))
    _,first,counts = np.unique(firms,return_index=True,return_counts=True)
    rank = position-np.repeat(first,counts)
    keep = people[idx[rank<seats[firms]]]
    contracts = p.employer[keep]
    p.employer.fill(-1)
    p.employer[keep] = contracts
    p.work[keep] = True
    p.contract[keep] = np.maximum(floor,p.contract[keep])
    seats -= np.bincount(contracts,minlength=len(f.id))
    return len(keep)


def hire(f,p,h,people,seats,score,floor,districts):
    """Employers offer better paid seats first in each district and occupation."""
    market = h.region[p.home[people]]*3+p.trade[people]
    areas = f.region*3+f.sector
    for k in range(districts*3):
        seeking = np.flatnonzero(market==k)
        if not len(seeking):
            continue
        companies = np.flatnonzero((areas==k)&(seats>0))
        order = np.argsort(-f.base_wage[companies],kind="stable")
        slots = np.repeat(companies[order],seats[companies[order]])
        selected = people[seeking[np.argsort(-score[seeking],kind="stable")[:len(slots)]]]
        assigned = slots[:len(selected)]
        p.employer[selected] = assigned
        p.work[selected] = True
        p.contract[selected] = np.maximum(floor,f.base_wage[assigned]*(930+p.craft[selected])//1000)


def ability(p,people,rng):
    return p.potential[people]+(p.plan[people]==CAREER)*4800+rng.get(p.id[people],"interview",12000)


class Recruitment:
    """The search pool excludes workers with outside jobs. A closure follows payroll."""
    def __init__(self,plant,p,h,people,rng,floor,cycle):
        self.plant,self.p,self.h = plant,p,h
        self.people,self.floor,self.cycle = people,floor,cycle
        f = plant.f
        seats = capacity(f,floor)
        plant.available = int(seats.sum())
        score = ability(p,people,rng)
        self.kept = retain(f,p,h,people,seats,score,floor)
        waiting = ~p.work[people]
        hire(f,p,h,people[waiting],seats,score[waiting],floor,plant.districts)
        p.schedule[p.schedule==0] = 150
        self.leave = np.zeros_like(p.id)
        self.used = self.leave.copy()
        self.lost = self.leave.copy()
        self.returned = self.leave.copy()
        self.unpaid = self.leave.copy()
        self.previous = np.zeros_like(p.work)
        self.example = None
        self.history = []

    def open(self,draw,rule):
        p,h,f = self.p,self.h,self.plant.f
        assigned = p.employer>=0
        # Staff at a newly founded plant have a contract, but start in February.
        slots = capacity(f,self.floor)
        current = np.bincount(p.employer[assigned],minlength=len(f.id))
        vacancies = np.maximum(0,slots-current)
        vacancies[f.equity_in>0] = 0
        waiting = self.people[~assigned[self.people]]
        posted = int(vacancies.sum())
        if self.cycle==2 and draw.month>1 and len(waiting) and posted:
            score = ability(p,waiting,draw)
            hire(f,p,h,waiting,vacancies,score,self.floor,self.plant.districts)
        fresh = waiting[p.work[waiting]]
        rehired = fresh[self.lost[fresh]>0]
        self.returned[rehired] += 1
        local = np.flatnonzero((p.employer>=0)&(f.equity_in[p.employer]==0))
        firms = p.employer[local]
        scheduled = p.schedule[local]
        if hasattr(p,"timeLeft"):
            scheduled = np.minimum(scheduled,p.timeLeft[local])
        ids = p.id[local]
        ill = (draw.get(ids,"illness",100)<16)*(8+8*draw.get(ids,"duration",4))
        absent = np.minimum(scheduled,ill)
        worked = scheduled-absent
        self.leave[local] += worked
        paid = np.minimum(absent,np.maximum(0,np.minimum(rule.sick,self.leave[local]//30)-self.used[local]))
        self.used[local] += paid
        self.last_leave = paid
        self.unpaid[self.people] += 1
        self.unpaid[local] -= 1
        self.stats = dict(vacancies=posted,matched=len(fresh),rehired=len(rehired),
                          starts=int((~self.previous[local]).sum()),searching=len(waiting)-len(fresh),
                          hours=int(worked.sum()),paidLeave=int(paid.sum()),scheduled=int(scheduled.sum()))
        self.previous.fill(False)
        self.previous[local] = True
        self.local = local
        return local,firms,p.contract[local],worked,(worked+paid)*p.contract[local]

    def close(self,month,data,pay,bank):
        p,f = self.p,self.plant.f
        local = self.local
        employers = p.employer[local]
        exited = local[data["closed_now"][employers]]
        count = np.bincount(p.employer[exited],minlength=len(f.id))
        if len(exited):
            largest = int(count.argmax())
            size = int(count[largest])
            if not self.example or size>self.example["jobs"]:
                j = int(exited[p.employer[exited]==largest][0])
                debt = int(data["defaulted"][largest])
                self.example = dict(month=month,firm=largest+1,jobs=size,person=int(p.id[j]),
                                    home=int(p.home[j]+1),principal=debt,
                                    recovered=min(debt,int(bank.security[largest])))
        self.history.append((local,employers,pay))
        self.previous[exited] = False
        self.lost[exited] += 1
        self.leave[exited] = self.used[exited] = 0
        p.employer[exited] = -1
        p.work[exited] = False
        return dict(**self.stats,displaced=len(exited))

    def report(self):
        p = self.p
        case = self.example
        if case:
            j = int(np.flatnonzero(p.id==case["person"])[0])
            months = []
            for local,firms,pay in self.history:
                pos = np.searchsorted(local,j)
                active = pos<len(local) and local[pos]==j
                months.append(dict(firm=int(firms[pos]+1) if active else 0,
                                   pay=int(pay[pos]) if active else 0))
            case["months"] = months
        jobs = int((p.employer>=0).sum())
        if (np.any((p.employer>=0)&(~p.work|self.plant.f.closed[p.employer]))
                or int(self.unpaid.sum())+sum(len(v[0]) for v in self.history)!=12*len(self.people)
                or np.any(self.returned>self.lost)):
            raise ArithmeticError("Invalid employee calendar")
        return dict(jobPool=len(self.people),retainedJobs=self.kept,domesticJobs=jobs,
                    joblessMonths=int(self.unpaid.sum()),displaced=int(self.lost.sum()),
                    rehired=int(self.returned.sum()),peopleLost=int((self.lost>0).sum()),
                    peopleBack=int((self.returned>0).sum()),closureCase=case)
