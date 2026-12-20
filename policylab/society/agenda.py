"""An annual, endogenous agenda with fixed-term measures from the executable catalog."""
import numpy as np

from ..state.policy import BASE
from .bills import CATALOG
from .property import count

# Explicit experimental amendments. Rates are in the same units as user bills.
AMENDMENTS = dict(child=90, senior=75, hiring=100, crosscheck=80, income=500)


def nominate(family, chamber, idx, districts, reserved, rng):
    """Each legislator prioritizes one measure or abstains. Only observed cases count."""
    p,h = family.p,family.h
    members = np.flatnonzero(~chamber.executive)
    if not len(members):
        return None
    local = chamber.area[members]
    person = chamber.people[members]
    party = chamber.party[members]
    n = family.layout.size
    voters = count(districts,n)
    gross = max(1,int(h.gross[h.live].sum()))
    debt = np.tanh(max(0,-family.budget)*4/gross)
    findings = family.history[-1].get("removed",0)
    complaints = family.history[-1].get("casesReported",0)
    scrutiny = np.tanh(12*findings/max(1,len(chamber.holders))+40*complaints/max(1,len(idx)))
    needs = {
        "child": h.kids[p.home[idx]]>0,
        "senior": p.age[idx]>=65,
        "hiring": ~p.work[idx] & (p.age[idx]<65),
        "crosscheck": h.harmed[p.home[idx]]>0,
        "income": h.stress[p.home[idx]],
    }
    priority = {
        "child": np.array([.21,.06,-.11]), "senior": np.array([.09,.20,-.03]),
        "hiring": np.array([-.05,.06,.24]), "crosscheck": np.array([.03,.12,-.07]),
        "income": np.array([.12,.01,-.21]),
    }
    scores, keys = [],[]
    for key,value in AMENDMENTS.items():
        carried = family.economy.economic_law
        if key in reserved or (key in carried and carried[key]!=getattr(BASE,key)):
            continue
        if key=="crosscheck" and value<=family.conditions.crosscheck:
            continue
        if key=="income" and debt==0:
            continue
        exposure = needs[key]
        local_need = count(districts[exposure],n)[local]/np.maximum(1,voters[local])
        motive = .31*exposure[chamber.row[members]].astype(float)
        if key=="crosscheck":
            motive += .48*scrutiny+.26*(p.honesty[person]/100-.5)-.55*p.bribed[person]
        elif key=="income":
            motive = .76*debt-.24*exposure[chamber.row[members]]
        else:
            motive -= .38*debt
            if key=="hiring":
                motive += .21*(h.business[p.home[person]]>0)
        noise = rng.get(p.id[person],"initiative "+key,10000)/20000-.25
        scores.append(motive+local_need+priority[key][party]+noise)
        keys.append(key)
    if not keys:
        return None
    scores = np.stack(scores)
    vote = scores.argmax(axis=0)
    willing = scores.max(axis=0)>0
    nominations = count(vote[willing],len(keys))
    if not nominations.sum():
        return None
    # Plurality, then strongest sponsor. No governor or vacant seat can nominate.
    winner = max(range(len(keys)),key=lambda i:(nominations[i],scores[i].max()))
    key = keys[winner]
    eligible = np.flatnonzero(willing & (vote==winner))
    sponsor = members[eligible[scores[winner,eligible].argmax()]]
    return dict(key=key,value=AMENDMENTS[key],label=CATALOG[key].label,unit=CATALOG[key].unit,
                sponsor=int(chamber.ids[sponsor]),party=int(chamber.party[sponsor]),
                district=int(chamber.area[sponsor]),seat=int(chamber.slot[sponsor]+1),
                nominations={k:int(v) for k,v in zip(keys,nominations)},ballot=key=="income",
                start=rng.year+1,end=rng.year+2)
