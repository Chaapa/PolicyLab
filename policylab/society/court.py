"""Annual trial and appeal queues. No judgment is executed while it is under review."""
from dataclasses import dataclass, replace
from collections import defaultdict

import numpy as np

from ..state.markets import Random
from .docket import Report, enforce

TRIAL_COST = 1000
APPEAL_COST = 1500
FIELDS = ("courtLimit","courtCost","trialCost","appealCost","courtFiled","mistakenFiled",
          "trialHeard","firstConvicted","wrongFirst","firstErrors","trialPending","trialExpired","trialUnavailable",
          "appealFiled","defenceAppeals","appealHeard","appealPending","appealExpired","appealUnavailable",
          "reversed","corrected","introduced","wrongCleared","appealErrorsBefore","appealErrorsAfter",
          "finalCases","finalConvicted","wrongFinal","falseAcquittals","wrongFines","delayYears",
          "restitutionDue","fineDue","uncollected","courtBans")


@dataclass(frozen=True,slots=True)
class Charge:
    report: Report
    accused: int
    person: int
    filed: int
    fine: int
    ban: int
    debar: int
    tried: int = 0
    guilty: bool = False

    @property
    def mistaken(self):
        return self.person!=self.report.person


def draws(items,seed,key,limit):
    """Same event, same draw even when a queue changes the hearing year."""
    groups = defaultdict(list)
    for i,c in enumerate(items):
        groups[c.report.year].append(i)
    result = np.empty(len(items),dtype=np.int64)
    for year,where in groups.items():
        ids = [items[i].report.person for i in where]
        result[where] = Random(seed,0,year).get(ids,key,limit)
    return result


def file_cases(reports,f,agency,rng,fine,ban,debar):
    p = f.p
    cases = [Charge(r,r.actor,r.person,rng.year,fine,ban,debar) for r in reports]
    risk = f.conditions.wrongSuspect
    if not cases or not risk:
        return cases
    # A mistaken charge goes to a different adult, never the victim, a current
    # officeholder or the alleged offender's own household. Joint cases retain both IDs.
    eligible = p.alive & (p.age>=18)
    eligible[agency.seats[agency.seats>=0]] = False
    people = np.flatnonzero(eligible)
    if not len(people):
        return cases
    error = draws(cases,rng.seed,"mistaken identification",100)<risk
    start = draws(cases,rng.seed,"alternate suspect",len(people))
    for k in np.flatnonzero(error):
        c = cases[k]
        r = c.report
        if r.party>=0 or r.partner>=0:
            continue
        for offset in range(len(people)):
            j = int(people[(start[k]+offset)%len(people)])
            if p.home[j] not in (p.home[r.actor],r.victim):
                cases[k] = replace(c,accused=j,person=int(p.id[j]))
                break
    return cases


class Hearings:
    def __init__(self,agency,f,year,appropriation):
        cfg,p = f.conditions,f.p
        self.year = year
        a = self.counts = dict.fromkeys(FIELDS,0)
        a["courtLimit"] = appropriation*cfg.courtShare//100
        remaining = a["courtLimit"]
        def take(queue,stage,cost,available):
            heard,waiting = [],[]
            for c in queue:
                since = c.tried or c.filed
                if since>=year:
                    raise ArithmeticError("Premature judicial hearing")
                if year-since>cfg.courtYears:
                    a[stage+"Expired"] += 1
                elif not p.alive[c.accused] or p.id[c.accused]!=c.person:
                    a[stage+"Unavailable"] += 1
                elif available>=cost:
                    heard.append(c)
                    available -= cost
                else:
                    waiting.append(c)
            a[stage+"Heard"] = len(heard)
            a[stage+"Cost"] = len(heard)*cost
            return heard,waiting,available
        # Older appeals take precedence. Only completed hearings consume public funds.
        self.appeals,agency.appeals,remaining = take(agency.appeals,"appeal",APPEAL_COST,remaining)
        self.trials,agency.trials,remaining = take(agency.trials,"trial",TRIAL_COST,remaining)
        a["courtCost"] = self.spent = a["courtLimit"]-remaining

    def finish(self,agency,f,rng,reports,old_count,fine,ban,debar):
        cfg,p,h = f.conditions,f.p,f.h
        a = self.counts
        filed = file_cases(reports,f,agency,rng,fine,ban,debar)
        agency.trials.extend(filed)
        a["courtFiled"] = len(filed)
        a["mistakenFiled"] = sum(c.mistaken for c in filed)
        treasury = restored = fees = removed = 0
        samples = []
        def record(c,status,verdict,back=0,fee=0):
            r = c.report
            samples.append(dict(year=r.year,actor=r.person,person=c.person,filed=c.filed,
                                trial=c.tried,appeal=self.year if c.tried<self.year else None,
                                mistaken=c.mistaken,first=c.guilty,status=status,proved=verdict,
                                amount=r.amount,returned=back,fine=fee,party=r.party))
        def execute(c,guilty):
            nonlocal treasury,restored,fees,removed
            r = c.report
            a["finalCases"] += 1
            a["delayYears"] += self.year-r.year
            recovered = paid = 0
            if guilty:
                a["finalConvicted"] += 1
                due = (r.amount-r.share)*c.fine//100+r.share*c.fine//100
                a["fineDue"] += due
                if c.mistaken:
                    # No proceeds from this event can be traced to the wrong person.
                    j = c.accused
                    paid = min(int(h.cash[p.home[j]]),due)
                    h.cash[p.home[j]] -= paid
                    p.penalty[j] += paid
                    p.record[j] += 1
                    a["wrongFinal"] += 1
                    a["wrongFines"] += paid
                else:
                    recovered,paid,lost = enforce(r,f,agency,self.year,c.fine,c.ban,c.debar)
                    a["restitutionDue"] += r.amount
                    a["courtBans"] += int(r.contractor>=0 and c.debar>0)
                    removed += lost
                    restored += recovered
                    if r.victim<0:
                        treasury += recovered
                fees += paid
            elif not c.mistaken:
                a["falseAcquittals"] += 1
            record(c,"convicted" if guilty else "acquitted",guilty,recovered,paid)

        # A fresh hearing can both repair a mistake and overturn a correct finding.
        for c,roll in zip(self.appeals,draws(self.appeals,rng.seed,"appeal evidence",100),strict=True):
            guilty = bool(roll<(3 if c.mistaken else 96))
            before,after = c.guilty==c.mistaken,guilty==c.mistaken
            a["appealErrorsBefore"] += int(before)
            a["appealErrorsAfter"] += int(after)
            a["reversed"] += int(c.guilty!=guilty)
            a["corrected"] += int(before and not after)
            a["introduced"] += int(after and not before)
            a["wrongCleared"] += int(c.mistaken and c.guilty and not guilty)
            execute(c,guilty)
        evidence = draws(self.trials,rng.seed,"trial evidence",100)
        challenges = draws(self.trials,rng.seed,"challenge judgment",100)
        for c,roll,request in zip(self.trials,evidence,challenges,strict=True):
            guilty = bool(roll<(12 if c.mistaken else 84))
            a["firstConvicted"] += int(guilty)
            a["wrongFirst"] += int(guilty and c.mistaken)
            a["firstErrors"] += int(guilty==c.mistaken)
            first = replace(c,tried=self.year,guilty=guilty)
            if cfg.courtMode==2 and request<cfg.appealRate:
                a["appealFiled"] += 1
                a["defenceAppeals"] += int(guilty)
                agency.appeals.append(first)
                record(first,"appealed",None)
            else:
                execute(first,guilty)
        a["trialPending"],a["appealPending"] = len(agency.trials),len(agency.appeals)
        a["uncollected"] = a["restitutionDue"]+a["fineDue"]-restored-fees
        if a["uncollected"]<0 or min(treasury,restored,fees)<0:
            raise ArithmeticError("Unbalanced court collection")
        # Show reversals and wrong IDs first. The list is a sample, counts cover all cases.
        samples.sort(key=lambda x:(x["appeal"] is None or x["first"]==x["proved"],
                                   not x["mistaken"],-x["amount"]))
        return dict(**a,courtMode=cfg.courtMode,courtCases=samples[:12],
                    lateInvestigated=old_count,lateConvicted=a["finalConvicted"],
                    lateRestored=restored,latePublicRestored=treasury,lateFines=fees,
                    lateRemoved=removed,lateCases=[x for x in samples if x["proved"] is not None][:12])
