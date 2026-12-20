"""Reconcile the first annual pay cycle with the opening December journal."""
import numpy as np
from .ownership import totals, count


def opening(f,panel,primary):
    h,p=f.h,f.p
    focal=panel.households.wages.to_numpy().reshape(12,f.original).sum(axis=0)//100
    return dict(gross=h.gross.copy(),focal=focal,other=h.gross-focal,
                primary=primary.copy(),working=p.work.copy(),
                tenant=~np.isin(f.units.title(h),(-2,-4)),home=p.home.copy(),
                people=h.kids+h.adults,employed=count(p.home[p.work],f.original))


def bridge(f,start):
    """Other income was booked per household in 2026. Do not assign it to a person."""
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
    pension=by_home(np.where(p.alive & ~p.work & (p.age>=66),np.maximum(15200,p.potential*36//100),0))
    if (np.any(local<0) or not np.array_equal(after,local+external+site+pension)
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
    def summary(ids):
        return dict(n=int(ids.sum()),**{k:int(v[ids].sum()) for k,v in data.items()})
    j=f.trace_home
    focus=dict(id=j+1,stable=bool(stable[j]),**{k:int(v[j]) for k,v in data.items()}) if mask[j] else None
    return dict(focus=focus,accounts=summary(mask),tenants=summary(positive),
                stable=summary(stable & positive),fixedJobs=summary(stable & positive & same_jobs))
