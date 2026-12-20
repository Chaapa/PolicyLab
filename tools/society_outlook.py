"""Trace work, learning and care for a fixed set of residents in paired policy experiments."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path

import numpy as np

from policylab.society.audit import review
from policylab.society.families import Families
from policylab.society.outlook import update
from policylab.society.politics import Politics
from policylab.society.series import OUTLOOK, validate
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.library import ROOT, digest, write_json
from tools import society_care as care
from tools.society_contracts import plans as income_plans
from tools.society_families import opening

SIZE = care.SIZE
YEARS = range(2027,2031)
GROUPS = {"replay":care.GROUPS["fresh"],"fresh":range(442,462)}
BASE = care.CASES["gap"]
CASES = dict(control=BASE,course=replace(BASE,outlook=1),joint=replace(BASE,outlook=2),
             recent=replace(BASE,outlook=2,recentWeight=100),staff=replace(BASE,outlook=2,careMode=1))
PAIRS = dict(training=("control","course"),sharing=("course","joint"),combined=("control","joint"),
             memory=("recent","joint"),aid=("staff","joint"))
ARCHIVE = ROOT/"docs/review-0.32/care.csv"
FIELDS = ("employees","payroll","workHours","timeShort","carePublic","careUsed","careWaiting","trainees",
          "skillGain","timeRefused","studyUsed","awayHours","freeHours","siteHours","timeBudget",
          "budgetError","wealthError","sectorError",*OUTLOOK)
TIME = ("paid","studying","caring","sick","free")


def plans():
    result = {}
    seeds = GROUPS["fresh"]
    for name,pair in PAIRS.items():
        spec = income_plans()["combined"]
        spec["config"].update(seed=seeds.start,households=SIZE)
        spec.update(years=len(YEARS),count=len(seeds))
        for plan,case in zip(spec["plans"],pair,strict=True):
            plan["conditions"] = asdict(CASES[case])
        result[name] = validate(spec)
    return result


def trace(run,seed,name):
    f = Families(run,conditions=CASES[name])
    p,h = f.p,f.h
    idx = np.flatnonzero(p.alive & (p.age>=18) & (p.age<65) & (h.kids[p.home]>0))
    ids = p.id[idx].copy()
    council = Politics()
    data = {}
    seen = np.zeros(0,bool)
    last = smoothed = np.zeros(0,dtype=np.int64)
    for year in (2026,*YEARS):
        if year!=2026:
            f.year(year,council.laws(year))
        r = f.history[-1]
        r["active"] = False
        vote = council.session(f,None,year,DEFAULTS["channels"],False,False,formal=False,applied={})
        vote.update(vote=False,execution=[])
        r["politics"] = vote
        if year==2026:
            continue
        if not np.array_equal(p.id[idx],ids):
            raise ValueError("Resident IDs changed")
        row = dict(seed=seed,case=name,year=year,**{k:int(r.get(k,0)) for k in FIELDS})
        t = f.calendar
        # Score both predictions on the same realized hours without feeding either
        # alternative back into hiring, care or enrollment. New adults enter next year.
        n = len(p.id)-len(seen)
        seen,last,smoothed = (np.pad(a,(0,n)) for a in (seen,last,smoothed))
        observed = t.worked.sum(axis=0)
        tracked = t.idx[seen[t.idx]]
        one = np.abs(last[tracked]-observed[tracked])
        many = np.abs(smoothed[tracked]-observed[tracked])
        row.update(scored=len(tracked),actual=int(observed[tracked].sum()),
                   lastError=int(one.sum()),smoothError=int(many.sum()),
                   lastCloser=int((one<many).sum()),smoothCloser=int((many<one).sum()))
        smoothed = update(smoothed,observed,seen,50)
        last = observed
        seen[t.idx] = True
        paid = t.worked[:,idx].sum(axis=0)+12*(t.site[idx]+t.shift[idx])
        sick = t.absent[:,idx].sum(axis=0)
        free = 12*t.free[idx]-t.worked[:,idx].sum(axis=0)-sick
        values = dict(paid=paid,studying=12*t.course[idx],caring=12*t.care[idx],sick=sick,
                      free=free,earnings=p.wage[idx],students=f.decisions.trained[idx],skills=t.gain[idx])
        if np.any(sum(values[k] for k in TIME)[p.alive[idx]]!=12*t.month):
            raise ValueError("Unbalanced personal diaries")
        data[year] = row,p.alive[idx],values
    review(f.history,run.layout)
    return ids,data


def sample(seed):
    run = opening(SIZE,seed)
    data = {k:trace(run,seed,k) for k in CASES}
    if not all(np.array_equal(ids,data["control"][0]) for ids,_ in data.values()):
        raise ValueError("Opening populations differ")
    same = np.logical_and.reduce([d[y][1] for _,d in data.values() for y in YEARS])
    rows = []
    for _,d in data.values():
        for year in YEARS:
            row,_,v = d[year]
            # This subgroup is defined by a realized difference, never by benefit receipt.
            ref = data["staff"][1][year][2]
            aid = data["joint"][1][year][2]
            freed = same & (aid["caring"]<ref["caring"])
            for label,mask in (("panel",same),("freed",freed)):
                row[label] = int(mask.sum())
                row.update({label+"_"+k:int(x[mask].sum()) for k,x in v.items()})
            rows.append(row)
    return rows


def summary(rows):
    expected = [(s,c,y) for seeds in GROUPS.values() for s in seeds for c in CASES for y in YEARS]
    if [(r["seed"],r["case"],r["year"]) for r in rows]!=expected:
        raise ValueError("Incomplete outlook comparison")
    with ARCHIVE.open(encoding="utf-8",newline="") as stream:
        old = {(int(r["seed"]),int(r["year"])):r for r in csv.DictReader(stream) if r["case"]=="gap"}
    index = dict(zip(expected,rows,strict=True))
    for (s,c,y),r in index.items():
        control = index[s,"control",y]
        joint = index[s,"joint",y]
        staff = index[s,"staff",y]
        if (min(r["lastError"],r["smoothError"],r["lastCloser"],r["smoothCloser"])<0
                or not 0<=r["lastCloser"]+r["smoothCloser"]<=r["scored"]
                or not 0<=r["actual"]<=r["workHours"] or (y==2027 and r["scored"])
                or (y<=2028 and (r["lastError"]!=r["smoothError"] or r["lastCloser"] or r["smoothCloser"]))
                or (c!="control" and (r["scored"]!=r["forecastPeople"] or r["actual"]!=r["observedHours"]
                    or r["forecastError"]!=r["lastError" if c=="recent" else "smoothError"]))):
            raise ValueError(f"Inconsistent paired forecast errors in {s} {c} {y}")
        if (r["budgetError"] or r["wealthError"] or r["sectorError"]
                or r["timeBudget"]!=sum(r[k] for k in ("studyUsed","workHours","siteHours","awayHours","careUsed","freeHours"))
                or r["studyUsed"]!=12*BASE.studyHours*r["trainees"]
                or not 0<=r["choseWork"]<=r["reconsidered"]<=r["courseAtRisk"]<=r["forecastPeople"]
                or not abs(r["forecastHours"]-r["observedHours"])<=r["forecastError"]<=r["forecastHours"]+r["observedHours"]
                or (c=="staff" and r["carePublic"])
                or (c=="course" and r["careMoved"])
                or ((y==2027 or c=="control") and any(r[k] for k in OUTLOOK))
                or not 0<=r["freed"]==joint["freed"]<=r["panel"]==index[s,"control",2027]["panel"]
                or staff["freed_caring"]-joint["freed_caring"]<12*r["freed"]):
            raise ValueError(f"Unmatched time, choices, cohort or funding in {s} {c} {y}")
        for label in ("panel","freed"):
            if (sum(r[label+"_"+k] for k in TIME)!=12*BASE.timeHours*r[label]
                    or not 0<=r[label+"_students"]<=r[label]
                    or r[label+"_studying"]!=12*BASE.studyHours*r[label+"_students"]
                    or any(not 0<=r["freed_"+k]<=r["panel_"+k] for k in (*TIME,"earnings","students","skills"))):
                raise ValueError("Inconsistent diary totals")
        if (y==2027 and c!="staff") or (y==2028 and c=="recent"):
            if any(r[k]!=joint[k] for k in r if k!="case"):
                raise ValueError("Premature use of future experience")
        if s in GROUPS["replay"] and y in care.YEARS:
            prior = old[s,y]
            if any(control[k]!=int(prior[k]) for k in FIELDS if k in prior):
                raise ValueError("0.32 baseline changed")
    result = {}
    for group,seeds in GROUPS.items():
        for year in YEARS:
            for case in CASES:
                batch = [index[s,case,year] for s in seeds]
                sums = {k:sum(r[k] for r in batch) for k in batch[0] if k not in ("seed","year","case")}
                result[f"{group}.{case}.{year}"] = sums
    return result


def report(folder):
    path = folder/"outlook.csv"
    with path.open(encoding="utf-8",newline="") as stream:
        rows = [{k:v if k=="case" else int(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    return dict(model=model_id(),csv=digest(path),generator=digest(Path(__file__)),archive=digest(ARCHIVE),
                groups={k:list(v) for k,v in GROUPS.items()},size=SIZE,years=list(YEARS),
                conditions={k:asdict(c) for k,c in CASES.items()},results=summary(rows))


def verify(folder):
    data = report(folder)
    if data!=json.loads((folder/"outlook.json").read_text(encoding="utf-8")):
        raise ValueError("Outlook report differs from the published tables")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}.json").read_text(encoding="utf-8")):
            raise ValueError("Rebuild the outlook plans")
    return data


def build(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows = []
        for batch in pool.map(sample,[s for seeds in GROUPS.values() for s in seeds]):
            print("Population",batch[0]["seed"],flush=True)
            rows.extend(batch)
    if signature!=model_id():
        raise ValueError("Model changed during simulation")
    with (folder/"outlook.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"outlook.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"outlook")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,r["panel"],r["panel_earnings"],r["panel_studying"],r["reconsidered"],r["careMoved"])
