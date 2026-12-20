"""Household-funded entry. Firms keep permanent identifiers, even after failure."""
import numpy as np


def launch_firms(world,cfg,rng,controls):
    h,f,system = world.h,world.f,world.industry.system
    f.equity_in.fill(0)
    invested = np.zeros_like(h.id)
    launched = invested.copy()
    draw = rng.get(h.id,"founding draw",10000,cfg.agent_draw)
    score = np.full_like(h.id,55)
    if world.agents is not None:
        p = world.agents
        ix = p.worker
        score[p.worker_home] = (2*p.initiative[ix]+p.craft[ix]+p.team[ix]+100-p.habit[ix])//5
    scale = 2+rng.get(h.id,"venture size",6)
    wage = np.array([1690,2630,3950,6110])[h.market%4]
    cost = scale*(60000 + wage*150*32//100)
    buffer = 2*h.essentials+h.rent+h.bills+h.rent_due+h.fees
    eligible = h.worker & (h.cash>=cost+buffer)
    active = ~f.closed
    owners = f.founder[active & (f.founder>0)]
    eligible[owners-1]=False
    capacity = np.bincount(f.market[active],weights=f.staff[active],minlength=len(system.start_staff)).astype(np.int64)
    gap = np.maximum(0,(system.start_staff-capacity)*100//system.start_staff)
    enthusiasm = (np.maximum(1,score-32)//3 + 3*(h.job<0) + 2*gap[h.market]
                  + int(np.clip(system.demand.max()//1200,-5,6)))
    odds = np.where(eligible,np.clip(enthusiasm*controls["startup_drive"]//100,0,1800),0)
    interested = np.flatnonzero(draw<odds)
    winners = []
    # Administrative capacity and district labor supply bound entry. Failed attempts pay nothing.
    cap = np.maximum(system.start_staff+2,system.start_staff*112//100)
    priority = rng.get(h.id[interested],"opening queue",2**32)
    for i in interested[np.argsort(priority,kind="stable")]:
        m = h.market[i]
        if capacity[m] >= cap[m]:
            continue
        winners.append(i)
        capacity[m] += scale[i]
    if winners:
        w = np.asarray(winners)
        n = len(f.id)
        new = np.arange(n,n+len(w))
        for key,v in vars(f).items():
            setattr(f,key,np.concatenate((v,np.zeros(len(w),dtype=v.dtype))))
        f.id[new] = new
        f.entrant[new] = True
        f.founder[new] = h.id[w]
        f.odds[new] = odds[w]
        f.roll[new] = draw[w]
        f.lender[new] = -1
        f.place[new] = h.place[w]
        f.region[new] = h.region[w]
        f.market[new] = h.market[w]
        f.staff[new] = f.max_jobs[new] = scale[w]
        f.base_wage[new] = wage[w]
        f.price[new] = 27000 + rng.get(h.id[w],"opening offer",3500)
        # Compare prior unfilled orders across industries with a founder-specific preference.
        fit = np.stack([rng.get(h.id[w],"venture niche",6001,j) for j in range(3)])
        f.sector[new] = (fit + system.demand[:,None]).argmax(axis=0)
        f.utilization[new] = 10000
        # The preparation month starts with no stock. Inputs are purchased through normal clearing.
        h.cash[w] -= cost[w]
        f.capital[new] = f.equity_in[new] = invested[w] = cost[w]
        launched[w] = new+1
    return dict(startup_cash=invested,startup_id=launched,startup_roll=draw,startup_odds=odds)
