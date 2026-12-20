"""Conditional synthetic residents and independent design-based survey summaries."""
from functools import lru_cache
import json

import numpy as np
import pandas as pd

from .library import write_json
from .regions import ACTIVE
from .markets import Random

LEVELS = {
    "age": ["Under 18", "18–24", "25–34", "35–44", "45–54", "55–64", "65–74", "75+"],
    "sex": ["Male", "Female"],
    "race": ["White alone", "Black alone", "American Indian or Alaska Native alone",
             "Asian alone", "Native Hawaiian or Pacific Islander alone", "Other race alone", "Two or more races"],
    "origin": ["Hispanic or Latino", "Not Hispanic or Latino"],
    "education": ["Under 18", "Below high school", "High school or GED", "Some college or associate",
                  "Bachelor’s degree", "Graduate degree"],
    "disability": ["With disability", "Without disability"],
}
CATEGORIES = {"sex":2, "education":6, "disability":2, "race_origin":14}


def classify(p):
    p["age"] = np.searchsorted([18,25,35,45,55,65,75], p.AGEP, side="right")
    p["sex"] = p.SEX-1
    p["race"] = np.array([-1,0,1,2,2,2,3,4,5,6])[p.RAC1P]
    p["origin"] = p.HISP.eq(1).astype(int)
    p["race_origin"] = p.race*2 + p.origin
    p["education"] = np.where(p.AGEP < 18, 0,
        np.searchsorted([16,18,21,22], p.SCHL.fillna(1), side="right")+1)
    p["disability"] = p.DIS-1


def estimate(p):
    """Civilian adult employment and wage gaps vs all other adults. 80 ACS replicates."""
    w = p[["PWGTP"]+[f"PWGTP{i}" for i in range(1,81)]].to_numpy(dtype=np.float64)
    adults = (p.AGEP.ge(18) & p.ESR.isin([1,2,3,6])).to_numpy()
    jobs = p.ESR.isin([1,2]).to_numpy()*100
    wages = p.earnings.to_numpy()

    def totals(mask):
        weights = w[mask]
        return np.vstack([weights.sum(axis=0), (weights*jobs[mask,None]).sum(axis=0),
                          (weights*wages[mask,None]).sum(axis=0)])

    total = totals(adults)
    def metric(x, y):
        diff = x-y
        se = float(np.sqrt(4/80*np.square(diff[1:]-diff[0]).sum()))
        return dict(mean=round(float(x[0]), 3), other=round(float(y[0]), 3),
                    gap=round(float(diff[0]), 3), moe90=round(1.645*se, 3),
                    distinguishable=bool(abs(diff[0]) > 1.645*se))

    out = {}
    for key, labels in LEVELS.items():
        out[key] = []
        for i, label in enumerate(labels):
            subset = p[key].eq(i).to_numpy()
            mask = subset & adults
            row = dict(label=label, n=int(mask.sum()), population=int(p.PWGTP[subset].sum()),
                       adults=int(p.PWGTP[mask].sum()), wage=None, job=None)
            if min(row["n"], int(adults.sum()-mask.sum())) >= 30:
                a = totals(mask)
                b = total-a
                if (a[0]>0).all() and (b[0]>0).all():
                    for j, field in enumerate(["job", "wage"],1):
                        row[field] = metric(a[j]/a[0], b[j]/b[0])
            out[key].append(row)
    return dict(groups=out, source="Colorado ACS 2024 1-year PUMS", replicates=80,
                population=int(p.PWGTP.sum()), adults=int(total[0,0]), records=len(p))


def prepare(p, employee, source_cells, folder):
    classify(p)
    p["cell"] = p.SERIALNO.map(source_cells)
    focal = p.SPORDER.eq(p.SERIALNO.map(employee.SPORDER))
    p["role"] = np.select([p.AGEP.lt(18), focal], [0,1], default=2)
    write_json(folder/"evidence.json",estimate(p))

    def counts(block, key, size):
        return np.bincount(block[key], weights=block.PWGTP, minlength=size).astype(int).tolist()

    # Each conditional distribution is pooled when its sample falls below 30.
    # Joint race/origin codes retain the distinction between these two fields.
    age, features = {}, {}
    for keys in [["role"], ["role","cell"]]:
        for spec, block in p.groupby(keys):
            if len(block) < 30:
                continue
            index = "/".join(map(str,spec))
            age[index] = counts(block,"age",8)
            for band, subset in block.groupby("age"):
                if len(subset) >= 30:
                    features[f"{index}/{band}"] = {k: counts(subset,k,n) for k,n in CATEGORIES.items()}
    for band, subset in p.groupby("age"):
        features[str(band)] = {k:counts(subset,k,n) for k,n in CATEGORIES.items()}
    write_json(folder/"person-model.json", dict(age=age, features=features, smallest_allowed=30))


@lru_cache(maxsize=1)
def model():
    return json.loads((ACTIVE.people/"person-model.json").read_text(encoding="utf-8"))


def residents(h, seed):
    home = np.repeat(h.id, h.size)
    start = np.repeat(h.size.cumsum()-h.size,h.size)
    slot = np.arange(len(home))-start
    idx = home-1
    role = np.select([slot >= h.size[idx]-h.kids[idx], (slot==0)&h.worker[idx]], [0,1], default=2)
    cell = h.cell[idx]
    ids = home*100+slot
    rng = Random(seed, 0)
    data = model()

    def draw(weights, k, mask):
        cdf = np.cumsum(weights)
        return np.searchsorted(cdf, rng.get(ids[mask], "residents/"+k, int(cdf[-1])), side="right")

    df = pd.DataFrame(dict(person=ids, home=home, focal=role==1, role=role, cell=cell))
    age = np.empty(len(home), dtype=int)
    for (r,c), mask in df.groupby(["role","cell"]).indices.items():
        counts = data["age"].get(f"{r}/{c}",data["age"][str(r)])
        age[mask] = draw(counts,"age",mask)
    df["age"] = age
    fields = {k:np.empty(len(home),dtype=int) for k in CATEGORIES}
    features = data["features"]
    for (r,c,a), mask in df.groupby(["role","cell","age"]).indices.items():
        spec = features.get(f"{r}/{c}/{a}",features.get(f"{r}/{a}",features[str(a)]))
        for k, vector in fields.items():
            vector[mask] = draw(spec[k], k, mask)
    joint = fields.pop("race_origin")
    fields.update(race=joint//2, origin=joint%2, age=age)
    for key, vector in fields.items():
        df[key] = pd.Categorical.from_codes(vector, LEVELS[key], ordered=True)
    df["senior"] = age>=6
    df["child"] = age==0
    return df.drop(columns=["role","cell"])
