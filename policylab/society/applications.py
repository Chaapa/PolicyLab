"""One open rent application per household, FIFO among reviewable requests."""
from collections import Counter
from dataclasses import dataclass, replace

import numpy as np


TOTALS = ("rentApplicants","rentReviewed","rentRefused","rentWaiting","rentUnfiled",
          "rentPotential","rentQualified","rentDeparted","rentCancelled",
          "rentLate","rentIncomeChanged","rentUnitChanged","rentIncomplete")


@dataclass(frozen=True)
class Request:
    key: int
    filed: int
    ready: int
    rank: int
    complete: bool
    unit: int
    gross: int
    amount: int


@dataclass(frozen=True)
class Decisions:
    potential: np.ndarray
    units: np.ndarray
    requests: dict
    outcomes: dict

    def record(self,i):
        status = self.outcomes.get(i,"unfiled" if self.potential[i] else "outside")
        data = dict(status=status,potential=int(self.potential[i]),unit=int(self.units[i])+1)
        if i in self.requests:
            x = self.requests[i]
            data.update(filed=x.filed,ready=x.ready,originalUnit=x.unit+1,
                        originalGross=x.gross,originalAmount=x.amount)
        return data


def process(family,assessment,policy,rng,queue):
    """No arrears accrue while waiting. A decision grants at most the current year's amount."""
    opening = len(queue)
    if policy is None:
        return assessment,{},dict(rentCancelled=opening) if opening else {}
    h,year = family.h,rng.year
    claims = assessment.claim
    approved = np.zeros_like(claims)
    requests = {i:x for i,x in queue.items() if i<len(h.live) and h.live[i] and h.key[i]==x.key}
    departed = opening-len(requests)
    candidates = claims>0
    free = candidates.copy()
    if requests:
        free[list(requests)] = False
    ids = np.flatnonzero(free & (rng.get(h.key,"rent application",100)<policy["takeup"]))
    order = rng.get(h.key[ids],"rent review order",2**40)
    complete = rng.get(h.key[ids],"rent documents",100)<policy["documents"]
    for i,rank,ok in zip(ids.tolist(),order,complete,strict=True):
        requests[i] = Request(int(h.key[i]),year,year+policy["delay"],int(rank),bool(ok),
                              int(h.unit[i]),int(assessment.gross[i]),int(claims[i]))
    limit = family.original*policy["capacity"]//1000
    ready = sorted((x.filed,x.rank,i) for i,x in requests.items() if x.ready<=year)
    remaining = requests.copy()
    status,counts = {},Counter()
    for _,_,i in ready[:limit]:
        x = remaining.pop(i)
        wait = year-x.filed
        counts["waitYears"] += wait
        counts["late"] += int(wait>0)
        counts["income"] += int(x.gross!=assessment.gross[i])
        counts["unit"] += int(x.unit!=h.unit[i])
        if not assessment.tenant[i]:
            reason = "contract"
        elif not assessment.gap[i]:
            reason = "burden"
        elif not assessment.ceiling[i]:
            reason = "target"
        elif not x.complete:
            reason = "documents"
        else:
            reason = "approved"
            approved[i] = claims[i]
            counts["revised"] += int(x.amount!=claims[i])
        status[i] = reason
        counts[reason] += 1
    for i,x in remaining.items():
        status[i] = "waiting" if x.ready>year else "backlog"
    examples = {}
    for i,reason in status.items():
        examples.setdefault(reason,i+1)
    unfiled = int(free.sum())-len(ids)
    if unfiled:
        chosen = free.copy()
        chosen[ids] = False
        examples["unfiled"] = int(np.flatnonzero(chosen)[0])+1
    decisions = Decisions(claims,h.unit.copy(),requests,status)
    reviewed = len(requests)-len(remaining)
    pending = sum(int(claims[i]) for i in remaining)
    missing = int(claims[free].sum()-claims[ids].sum())
    incomplete = sum(int(claims[i]) for i,v in status.items() if v=="documents")
    if missing+pending+incomplete+int(approved.sum())!=int(claims.sum()):
        raise ArithmeticError("Unbalanced rent application amounts")
    result = dict(rentApplicants=len(ids),rentReviewed=reviewed,rentRefused=reviewed-counts["approved"],
                  rentWaiting=len(remaining),rentDeparted=departed,rentCancelled=0,rentUnfiled=unfiled,
                  rentQualified=int(candidates.sum()),rentPotential=int(claims.sum()),
                  rentLate=counts["late"],rentIncomeChanged=counts["income"],rentUnitChanged=counts["unit"],
                  rentIncomplete=counts["documents"],
                  rentOffice=dict(opening=opening,capacity=limit,ready=len(ready),policy=policy.copy(),
                                  contract=counts["contract"],burden=counts["burden"],target=counts["target"],
                                  revised=counts["revised"],waitYears=counts["waitYears"],
                                  oldest=max((year-x.filed for x in remaining.values()),default=0),
                                  waitingAmount=pending,unfiledAmount=missing,incompleteAmount=incomplete,
                                  examples=examples))
    return replace(assessment,claim=approved,decisions=decisions),remaining,result
