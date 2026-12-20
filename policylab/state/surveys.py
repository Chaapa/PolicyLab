"""Independent survey comparisons and bounds when group membership is unknown."""
from functools import lru_cache
import json
import zipfile

import numpy as np
import pandas as pd

from .library import digest, write_json
from .regions import ACTIVE

CHAS = "https://www.coloradohealthinstitute.org/sites/default/files/2025-11/2025%20PUF%20Data%20Dictionary.zip"
ARCHIVE = "chas-source.zip"
HASH = "d97b786792d6b9c845a6779bfa884995c9ba5557323208a2d7305fc0098b8299"
BANDS = ["18–34", "35–54", "55+"]


def prepare_chas(folder):
    archive = folder / ARCHIVE
    if digest(archive) != HASH:
        raise ValueError("Check CHAS release and dictionary before updating the source hash")
    with zipfile.ZipFile(archive) as z, z.open("PUF/CHAS2025_PUF.csv") as f:
        d = pd.read_csv(f,usecols=["GENDER","AGE","WGT_POP","EMP_CATEGORY"],encoding="latin-1",na_values=["."])
    adult = d[d.AGE.ge(18)].copy()
    adult["code"] = adult.GENDER.fillna("0").str[0].astype(int)
    adult["band"] = np.searchsorted([35,55],adult.AGE,side="right")
    rows = []
    for code, label in enumerate(["Unreported", "Male", "Female", "Other gender identity / nonbinary"]):
        group = adult[adult.code.eq(code)]
        eligible = group[group.EMP_CATEGORY.str[0].isin(list("123456"))]
        employed = eligible.EMP_CATEGORY.str[0].isin(["1","2"])
        weights = group.groupby("band").WGT_POP.sum().reindex(range(3),fill_value=0)
        rows.append(dict(label=label,n=len(group), age_weights=(weights/weights.sum()).tolist(),
                         population=round(float(group.WGT_POP.sum())),
                         share=100*float(group.WGT_POP.sum()/adult.WGT_POP.sum()),
                         employment=100*float(np.average(employed,weights=eligible.WGT_POP)) if len(eligible)>=30 else None))
    write_json(folder/"gender.json",dict(source=CHAS,hash=HASH,total=len(d),adults=len(adult),
               age_missing=int(d.AGE.isna().sum()),bands=BANDS,groups=rows))


@lru_cache(maxsize=1)
def gender_data():
    return json.loads((ACTIVE.people/"gender.json").read_text(encoding="utf-8"))


def sensitivity(changes):
    """Sharp independent extrema for a hypothetical subgroup of each possible share."""
    delta = np.sort(np.asarray(changes,dtype=float))
    n = len(delta)
    low = np.r_[0,np.cumsum(delta)]
    wins = int((delta>0).sum())
    output = []
    if n:
        for i in range(1,101):
            k = min(n,max(1,round(n*i/100)))
            output.append(dict(n=k,lower=round(float(low[k]/k),3),
                               upper=round(float((low[-1]-low[-1-k])/k),3),
                               fewest=max(0,wins-n+k),most=min(wins,k)))
    return dict(n=n,values=output)


def supplement(pop,change,benefits):
    age = pop.age.cat.codes.to_numpy()
    bands = [(age>0)&(age<=2),(age>2)&(age<=4),age>=5]
    scenario = gender_data()
    rows = []
    for group in scenario["groups"]:
        values = {}
        for key,x in [("change", change), ("benefit",benefits), ("gain",100*(change>0))]:
            values[key] = (sum(float(x[m].mean())*w for m,w in zip(bands,group["age_weights"]))
                           if all(m.any() for m in bands) else None)
        rows.append(dict(**group,**values))
    adult = age>0
    return dict(gender={**scenario,"groups":rows}, unknown={
        "all":sensitivity(change[adult]),
        "latino":sensitivity(change[adult & pop.origin.eq("Hispanic or Latino").to_numpy()])})
