"""Paired roll calls for a bill that returned after a formal rejection."""
from math import isclose

from .assembly import DISTRICT_WEIGHT, PERSONAL_WEIGHT

FACTORS = ("districtEffect","personalEffect","partyEffect","lobbyEffect","illicitEffect")
REASONS = ("score","draw","either","joint")


def ballot(result,chamber,division,pressure,rules):
    """Preserve unrounded inputs for strict threshold tests. Exclude the executive."""
    reached = {s["name"] for s in result["checks"]}
    people = {}
    for i,person in enumerate(chamber.ids):
        if chamber.executive[i]:
            continue
        cast = bool(chamber.committee[i] or ("Палата" if chamber.house[i] else "Сенат") in reached)
        terms = (DISTRICT_WEIGHT*(float(division["district"][i])-.5),
                 PERSONAL_WEIGHT*(float(division["personal"][i])-.5),
                 float(division["line"][i]),pressure,float(division["payment"][i]))
        chance = float(division["probability"][i])
        draw = float(division["draw"][i])
        yes = bool(division["yes"][i])
        if (yes!=(draw<chance) or not isclose(chance,min(1,max(0,.5+sum(terms))),abs_tol=1e-12)
                or int(person) in people):
            raise ArithmeticError("Inconsistent legislative roll call")
        people[int(person)] = dict(seat=int(chamber.slot[i]+1),party=int(chamber.party[i]),
                                   district=int(chamber.area[i]),committee=bool(chamber.committee[i]),
                                   cast=cast,yes=yes,chance=chance,draw=draw,terms=terms)
    return dict(year=result["year"],passed=result["passed"],stop=result["checks"][-1]["name"],
                rules=dict(rules),people=people)


def explain(person,before,after):
    """Swap probability and draw separately. Either, both or only one can suffice."""
    score = (before["draw"]<after["chance"])==after["yes"]
    draw = (after["draw"]<before["chance"])==after["yes"]
    reason = ("either" if draw else "score") if score else ("draw" if draw else "joint")
    effects = {k:100*(b-a) for k,a,b in zip(FACTORS,before["terms"],after["terms"],strict=True)}
    gain = 100*(after["chance"]-before["chance"])
    return dict(person=person,reason=reason,**effects,clipping=round(gain-sum(effects.values()),12),
                **{prefix+k:v for prefix,m in (("old_",before),("new_",after))
                   for k,v in m.items() if k!="terms"})


def compare(old,new):
    """Match people, never seats. Count a committee member just once per sitting."""
    a,b = old["people"],new["people"]
    if old["year"]==new["year"] and any(a[p]["draw"]!=b[p]["draw"] for p in a.keys() & b.keys()):
        raise ArithmeticError("Different draws on the same election date")
    left = {p for p,m in a.items() if m["cast"]}
    right = {p for p,m in b.items() if m["cast"]}
    common = left & right
    changes = [explain(p,a[p],b[p]) for p in sorted(a.keys() & b.keys()) if a[p]["yes"]!=b[p]["yes"]]
    votes = [m for m in changes if m["old_cast"] and m["new_cast"]]
    def yes(roster,ids):
        return sum(roster[p]["yes"] for p in ids)
    gained = sum(m["new_yes"] for m in votes)
    lost = len(votes)-gained
    totals = dict(previousVoters=len(left),voters=len(right),previousYes=yes(a,left),yes=yes(b,right),
                  matched=len(common),entered=len(right-left),exited=len(left-right),
                  enteredYes=yes(b,right-left),exitedYes=yes(a,left-right),
                  newMembers=len(right-a.keys()),formerMembers=len(left-b.keys()),
                  matchedPositions=len(a.keys() & b.keys()),changedPositions=len(changes),
                  changed=len(votes),toYes=gained,toNo=lost,
                  **{k:sum(m["reason"]==k for m in votes) for k in REASONS})
    if not balanced(totals):
        raise ArithmeticError("Unbalanced change in legislative votes")
    return dict(**totals,changes=changes)


def balanced(r):
    return (all(r[k]>=0 for k in (*REASONS,"toYes","toNo"))
            and r["changed"]==r["toYes"]+r["toNo"]==sum(r[k] for k in REASONS)<=r["matched"]
            and r["matched"]<=r["matchedPositions"] and r["changed"]<=r["changedPositions"]<=r["matchedPositions"]
            and r["changedPositions"]-r["changed"]<=r["matchedPositions"]-r["matched"]
            and 0<=r["newMembers"]<=r["entered"] and 0<=r["formerMembers"]<=r["exited"]
            and r["voters"]==r["matched"]+r["entered"] and r["previousVoters"]==r["matched"]+r["exited"]
            and 0<=r["enteredYes"]<=r["entered"] and 0<=r["exitedYes"]<=r["exited"]
            and 0<=r["previousYes"]<=r["previousVoters"] and 0<=r["yes"]<=r["voters"]
            and r["toNo"]<=r["previousYes"]-r["exitedYes"]<=r["matched"]-r["toYes"]
            and r["yes"]-r["previousYes"]==r["toYes"]-r["toNo"]+r["enteredYes"]-r["exitedYes"])


def report(actual,fresh):
    """Compare successive formal ballots and a first introduction on the retry date."""
    output = []
    for prior,current in zip(actual,actual[1:]):
        alternative = fresh[current["year"]]
        if (prior["passed"] or prior["year"]>=current["year"]
                or alternative["year"]!=current["year"] or alternative["rules"]!=current["rules"]):
            raise ArithmeticError("Mismatched bill or invalid retry")
        repeat = compare(prior,current)
        history = compare(alternative,current)
        # Three-way overlap. A changed vote cannot be tested against a missing voter.
        for change in repeat["changes"]:
            m = alternative["people"].get(change["person"])
            change["freshVote"] = m["yes"] if m and m["cast"] else None
        tested = [m for m in repeat["changes"] if m["old_cast"] and m["new_cast"] and m["freshVote"] is not None]
        output.append(dict(year=current["year"],previous=prior["year"],previousStop=prior["stop"],
                           passed=current["passed"],stop=current["stop"],sameTerms=prior["rules"]==current["rules"],
                           freshPassed=alternative["passed"],freshStop=alternative["stop"],
                           tested=len(tested),different=sum(m["freshVote"]!=m["new_yes"] for m in tested),
                           repeat=repeat,history=history))
    return output


def summary(rounds):
    """Keep per-date denominators for series, without duplicating personal records."""
    return [{k:{field:n for field,n in v.items() if field!="changes"} if k in ("repeat","history") else v
             for k,v in row.items()} for row in rounds]
