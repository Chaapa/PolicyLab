"""Reported cases waiting for an investigator. Entries belong to one world only."""
from dataclasses import dataclass

UNIT_COST = 1500


@dataclass(frozen=True, slots=True)
class Report:
    year: int
    actor: int
    person: int
    amount: int
    victim: int = -1
    victim_key: int = -1
    party: int = -1
    partner: int = -1
    partner_id: int = -1
    share: int = 0
    contractor: int = -1


def schedule(waiting, p, year, years, capacity):
    """Oldest first. Keep original tie order, and expire before spending."""
    eligible = []
    expired = unavailable = 0
    for entry in waiting:
        if year - entry.year > years:
            expired += 1
        elif not p.alive[entry.actor] or p.id[entry.actor] != entry.person:
            unavailable += 1
        else:
            eligible.append(entry)
    return eligible[:capacity], eligible[capacity:], expired, unavailable


def enforce(case, family, agency, year, fine, ban, debar):
    """Execute one binding judgment. Keep the claim distinct from cash collected."""
    p,h = family.p,family.h
    i,victim = case.actor,case.victim
    present = victim >= 0 and h.live[victim] and h.key[victim] == case.victim_key
    people = [(i,case.amount-case.share)]
    j = case.partner
    if j >= 0 and p.alive[j] and p.id[j] == case.partner_id:
        people.append((j,case.share))
    recovered = charged = removed = 0
    for person,share in people:
        p.record[person] += 1
        home = p.home[person]
        due = share if victim < 0 or present else 0
        paid = min(due,int(p.illegal[person]),int(h.cash[home]))
        h.cash[home] -= paid
        p.illegal[person] -= paid
        recovered += paid
        fee = min(int(h.cash[home]),share*fine//100)
        h.cash[home] -= fee
        p.penalty[person] += fee
        charged += fee
    if present:
        h.cash[victim] += recovered
        h.harmed[victim] -= recovered
    if case.party >= 0:
        held = agency.seats == i
        removed = int(held.any())
        agency.seats[held] = -1
        p.barred[i] = max(p.barred[i],year+ban)
        agency.scandals[case.party] += 1
    if case.contractor >= 0 and debar:
        firm = case.contractor
        agency.shadow.bans[firm] = max(agency.shadow.bans.get(firm,0),year+debar)
        agency.shadow.contacts.pop(firm,None)
    return recovered,charged,removed


def resolve(reports, family, agency, rng, fine, ban, debar):
    """Collect at most the money available today. Closed victim accounts stay closed."""
    proved = restored = treasury = fines = removed = 0
    examples = []
    for case in reports:
        # A repeat offender can have several reports in the same hearing year.
        guilty = bool(rng.get([case.person], "delayed finding", 100, case.year)[0] < 84)
        recovered = charged = 0
        if guilty:
            proved += 1
            recovered,charged,lost = enforce(case,family,agency,rng.year,fine,ban,debar)
            removed += lost
            if case.victim < 0:
                treasury += recovered
            restored += recovered
            fines += charged
        if len(examples) < 12:
            examples.append(dict(year=case.year,person=case.person,amount=case.amount,
                                 proved=guilty,returned=recovered,fine=charged))
    return dict(lateInvestigated=len(reports),lateConvicted=proved,lateRestored=restored,
                latePublicRestored=treasury,lateFines=fines,lateRemoved=removed,lateCases=examples)
