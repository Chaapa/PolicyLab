"""Reconcile the first annual pay cycle with the opening December journal."""
import json
import numpy as np
from ..state.library import digest
from ..state.regions import ACTIVE
from .ownership import totals, count


def split(home, eligible, budgets):
    """Whole dollars. Remainders follow stable person order within each home."""
    out = np.zeros(len(home),dtype=np.int64)
    people = np.flatnonzero(eligible)
    people = people[np.argsort(home[people],kind="stable")]
    keys = home[people]
    sizes = count(keys,len(budgets))
    rank = np.arange(len(keys)) - (sizes.cumsum()-sizes)[keys]
    out[people] = budgets[keys]//sizes[keys]+(rank<budgets[keys]%sizes[keys])
    return out


def annual_terms(pay, hours, factor):
    """Offer the same hourly rate over a full year, subject to the 150-hour schedule."""
    if np.any((factor<10000)|(factor>520000)) or np.any((hours<1)|(hours>150)):
        raise ValueError("Invalid working weeks or hours")
    schedule = np.minimum(150,(hours*factor+5000)//10000)
    return (pay*schedule+hours//2)//hours,schedule


def scheduled_hours(p, weight):
    return np.where(p.linkPay>0,(150*(100-weight)+p.linkHours*weight+50)//100,150)


def sources(f, cells):
    """Attribute only the residual. Keep the 2026 accounts and later job offers separate."""
    data = json.loads((ACTIVE.people/"income-sources.json").read_text(encoding="utf-8"))
    if data["cells"]!=digest(ACTIVE.people/"cells.csv") or data["region"]!=ACTIVE.code:
        raise ValueError("Restore income profiles for this region and donor table")
    p, start = f.p, f.opening_income
    n = f.original
    profiles = data["profiles"]
    workers = p.work & ~start["primary"]
    retired = (p.age>=66) & ~p.work
    kind = (count(p.home[workers],n)>0).astype(int)+2*(count(p.home[retired],n)>0)
    mix = np.array([[[m[k] for k in ("secondary","retirement","other")]
                     for m in r["mixes"]] for r in profiles],dtype=np.int64)
    rates = np.array([r["hourly"] for r in profiles],dtype=np.int64)
    if (mix.shape!=(len(profiles),4,3) or np.any(mix<0) or np.any(rates<=0)
            or data["scale"]!=1_000_000 or np.any(mix.sum(axis=2)>data["scale"])
            or np.any(cells<0) or np.any(cells>=len(mix))):
        raise ValueError("Invalid income profile")
    labor, retirement, other = (mix[cells,kind]*start["other"][:,None]//data["scale"]).T
    # An opening wage is an offer only for a continuing outside job. It is
    # neither a grant nor an additional payment to a locally employed person.
    p.linkPay = split(p.home,workers,labor)
    monthly = 12*rates[cells[p.home]]
    p.linkHours = np.clip((100*p.linkPay+monthly//2)//monthly,1,150)
    if f.conditions.incomeCycle:
        # The opening data only infer work. External placements are first observed in 2027.
        p.outsideJob = np.zeros_like(p.work)
    if f.conditions.incomeCycle>=2:
        factors = np.array([r["annualHoursBP"] for r in profiles],dtype=np.int64)
        p.annualOffer,p.linkHours = annual_terms(p.linkPay,p.linkHours,factors[cells[p.home]])
    p.linkPotential = p.potential.copy()
    p.linkPension = split(p.home,retired,retirement)
    p.linkOther = split(p.home,p.age>=18,other)
    assigned = dict(openPay=totals(p.home,p.linkPay,n),openPension=totals(p.home,p.linkPension,n),
                    openOther=totals(p.home,p.linkOther,n))
    assigned["unassigned"] = start["other"]-sum(assigned.values())
    if np.any(assigned["unassigned"]<0) or not np.array_equal(start["gross"],start["focal"]+sum(assigned.values())):
        raise ArithmeticError("Opening income attributed twice")
    start["sources"] = assigned


def outside_offer(p, offered, floor, weight):
    """Only uninterrupted external jobs retain their opening reference pay."""
    p.linkPay[offered==0] = 0
    keep = p.linkPay>0
    hours = scheduled_hours(p,weight)
    adjusted = getattr(p,"annualOffer",p.linkPay)+(p.potential-p.linkPotential)*p.linkHours//150
    rate = (offered*(100-weight)+adjusted*weight)//100
    offered[keep] = np.maximum(floor*hours[keep]*12//100,rate[keep])
    return offered,hours


def nonlabor(f):
    """New retirees use the normal schedule. No new resident inherits an opening flow."""
    p,h,weight = f.p,f.h,f.conditions.incomeLink
    eligible = p.alive & ~p.work & (p.age>=66)
    pension = np.where(eligible,np.maximum(15200,p.potential*36//100),0)
    if weight:
        keep = eligible & (p.linkPension>0)
        pension[keep] = (pension[keep]*(100-weight)+p.linkPension[keep]*weight)//100
        other = totals(p.home,np.where(p.alive,p.linkOther*weight//100,0),len(h.live))
    else:
        other = np.zeros_like(h.live,dtype=np.int64)
    return totals(p.home,pension,len(h.live)),other


def opening(f,panel,primary):
    h,p=f.h,f.p
    focal=panel.households.wages.to_numpy().reshape(12,f.original).sum(axis=0)//100
    return dict(gross=h.gross.copy(),focal=focal,other=h.gross-focal,
                primary=primary.copy(),working=p.work.copy(),
                tenant=~np.isin(f.units.title(h),(-2,-4)),home=p.home.copy(),
                people=h.kids+h.adults,employed=count(p.home[p.work],f.original))


def bridge(f,start):
    """Compare opening budget IDs. People can change budgets between observations."""
    h,p,b=f.h,f.p,f.units
    n=f.original
    N=len(h.live)
    def by_home(values):
        return totals(p.home[:len(values)],values,N)[:n]
    after=h.gross[:n]
    external=by_home(f.plants.external)
    site=by_home(f.plants.construction_wage)
    wages=by_home(p.wage)
    local=wages-external-site
    pension,other = f.pension[:n],f.other_income[:n]
    if (np.any(local<0) or not np.array_equal(after,local+external+site+pension+other)
            or not np.array_equal(start["gross"],start["focal"]+start["other"])):
        raise ArithmeticError("Unmatched household income components")
    home=start["home"]
    unchanged=p.alive[:len(home)] & (p.home[:len(home)]==home)
    same=count(home[unchanged],n)
    stable=(same==start["people"]) & (same==h.adults[:n]+h.kids[:n])
    mask=h.live[:n]
    tenants=mask & start["tenant"] & ~np.isin(b.title(h)[:n],(-2,-4))
    positive=tenants & (start["gross"]>0) & (after>0)
    same_jobs=count(home[start["working"]!=p.work[:len(home)]],n)==0
    primary=by_home(p.wage[:len(home)]*start["primary"])
    employed=by_home(p.work.astype(int))
    data=dict(prior=start["gross"],focal=start["focal"],other=start["other"],
              gross=after,primaryWages=primary,additionalWages=wages-primary,local=local,external=external,site=site,pension=pension,
              employedBefore=start["employed"],employedAfter=employed,
              growth=after-start["gross"])
    if "sources" in start:
        data.update(start["sources"],continuedOther=other)
    def summary(ids):
        return dict(n=int(ids.sum()),**{k:int(v[ids].sum()) for k,v in data.items()})
    j=f.trace_home
    focus=dict(id=j+1,stable=bool(stable[j]),**{k:int(v[j]) for k,v in data.items()}) if mask[j] else None
    comparable = mask & stable & same_jobs & (start["gross"]>0)
    jumps = comparable & ((after*2<=start["gross"]) | (after>=2*start["gross"]))
    return dict(focus=focus,accounts=summary(mask),tenants=summary(positive),
                stable=summary(stable & positive),fixedJobs=summary(stable & positive & same_jobs),
                comparable=int(comparable.sum()),largeChanges=int(jumps.sum()))
