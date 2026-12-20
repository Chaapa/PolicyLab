"""A rolling household reserve, financed only from its existing disposable cash."""
import numpy as np

from .ownership import totals


def begin(family,year,adults,horizon):
    h = family.h
    n = len(h.live)
    if not hasattr(h,"target"):
        # New household slots are subsequently zero-filled by kinship.extend.
        for key in ("target","dueYear","started","monthsNeeded","basis"):
            setattr(h,key,np.zeros_like(h.cash))
    home = family.p.home[adults]
    term = np.clip(totals(home,horizon,n)//np.maximum(1,h.adults),2,5)
    costs = h.adults*13200+h.kids*6900
    eligible = h.live & (h.adults>0)
    opening = eligible & (h.dueYear==0)
    renew = eligible & ~opening & (h.dueYear<year)
    reset = opening|renew
    # Keep the deadline through changes in household size or financial stress.
    # After an arrears episode retain the higher target until the next term.
    h.started[reset] = year
    h.dueYear[reset] = year+term[reset]-1
    old = h.monthsNeeded.copy()
    h.monthsNeeded[reset] = term[reset]+1
    h.monthsNeeded[eligible & h.stress] = 9
    h.revised = eligible & ~reset & ((costs!=h.basis)|(old!=h.monthsNeeded))
    h.basis = costs
    h.target = np.where(eligible,(costs*h.monthsNeeded+11)//12,0)
    h.reason = np.select([opening,renew,h.revised & (old!=h.monthsNeeded),h.revised],
                         [1,2,3,4],default=0)
    h.fundStart = h.fund.copy()
    h.remaining = np.maximum(1,h.dueYear-year+1)
    gap = np.maximum(0,h.target[home]-h.fund[home])
    return gap/np.maximum(1,h.target[home])/np.sqrt(h.remaining[home])


def save(h,draw,normal):
    gap = np.maximum(0,h.target-h.fund-normal)
    installment = (gap+h.remaining-1)//h.remaining
    extra = np.minimum(installment,np.maximum(0,h.cash-18000-normal)//5)
    h.extra = np.where((h.savers>0) & ~h.stress,extra,0)
    if hasattr(h,"bufferBudget"):
        h.extra = np.minimum(h.extra,h.bufferBudget)
    h.fundDraw = draw
    h.saved = normal+h.extra
    return h.saved


def report(h,year):
    on = h.target>0
    met = on & (h.fund>=h.target)
    due = on & (h.dueYear==year)
    if not np.array_equal(h.fund,h.fundStart+h.fundReturn-h.fundDraw+h.saved):
        raise ArithmeticError("Unmatched household reserve")
    return dict(plans=int(on.sum()),plansMet=int(met.sum()),plansDue=int(due.sum()),
                plansMissed=int((due&~met).sum()),plansRevised=int(h.revised.sum()),
                planExtra=int(h.extra.sum()),planGoal=int(h.target.sum()),
                fundOpening=int(h.fundStart.sum()),fundDrawn=int(h.fundDraw.sum()),
                fundSaved=int(h.saved.sum()))


def profile(h,i):
    if not h.target[i]:
        return None
    return {k:int(getattr(h,k)[i]) for k in ("started","dueYear","monthsNeeded","target","reason",
                                             "fundStart","fundReturn","fundDraw","saved","extra")}
