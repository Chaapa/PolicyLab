"""Paired formal ballots and first-introduction controls for a rejected housing bill."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
from math import isclose
from pathlib import Path

from policylab.society.bills import EXAMPLE, analyze
from policylab.society.debate import FACTORS, REASONS, balanced, summary
from policylab.society.series import validate
from policylab.society.service import calculate, DEFAULTS, SAVED
from policylab.society.settings import model_id
from policylab.state.library import ROOT, digest, write_json
from tools import society_justice as justice
from tools.society_contracts import plans as income_plans
from tools.society_families import opening

SIZE, YEARS = justice.SIZE, justice.YEARS
GROUPS = {"replay":justice.GROUPS["fresh"],"fresh":range(642,662)}
BASE = justice.APPEAL
CASES = dict(standard=BASE,free=replace(BASE,discipline=0),preview=replace(BASE,agenda=0))
PAIRS = dict(discipline=("free","standard"),agenda=("preview","standard"))
ARCHIVE = ROOT/"docs/review-0.34/justice.csv"
KINDS = ("repeat","history")
FIELDS = ("previousVoters","voters","previousYes","yes","matched","entered","exited","enteredYes","exitedYes",
          "newMembers","formerMembers","matchedPositions","changedPositions","changed","toYes","toNo",*REASONS)
IDENTITY = ("seed","case","year")
EFFECTS = (*FACTORS,"clipping")
NUMERIC = (*EFFECTS,"old_chance","new_chance","old_draw","new_draw")


def plans():
    options = {}
    seeds = GROUPS["fresh"]
    for name,pair in PAIRS.items():
        spec = income_plans()["combined"]
        spec["config"].update(seed=seeds.start,households=SIZE)
        spec.update(years=len(YEARS),count=len(seeds))
        for plan,case in zip(spec["plans"],pair,strict=True):
            plan.update(draft=dict(text=EXAMPLE),conditions=asdict(CASES[case]))
        options[name] = validate(spec)
    return options


def sample(seed):
    run = opening(SIZE,seed)
    proposal = analyze(EXAMPLE)
    rows,changes = [],[]
    for name,cfg in CASES.items():
        out = calculate(run,proposal,years=len(YEARS),follow=1,branch=0,
                        channels=DEFAULTS["channels"],conditions=cfg,details=False)
        if name=="standard" and seed in GROUPS["replay"]:
            with ARCHIVE.open(encoding="utf-8",newline="") as stream:
                old = [r for r in csv.DictReader(stream) if int(r["seed"])==seed and r["case"]=="appeal"]
            for r,prior in zip(out["paths"]["absent"]["rows"][1:],old,strict=True):
                if r["year"]!=int(prior["year"]) or any((r.get(k) or 0)!=int(prior[k]) for k in justice.FIELDS):
                    raise ValueError("No-initiative controls no longer match the 0.34 archive")
        initial = out["paths"]["voted"]["rows"][0]["politics"]
        rows.append(dict(seed=seed,case=name,year=2026,passed=int(initial["passed"]),stop=initial["checks"][-1]["name"]))
        for event,detail in zip(summary(out["debate"]),out["debate"],strict=True):
            if not event["sameTerms"]:
                raise ValueError("Different bills in a matched comparison")
            row = dict(seed=seed,case=name,year=event["year"],passed=int(event["passed"]),stop=event["stop"],
                       freshPassed=int(event["freshPassed"]),freshStop=event["freshStop"],
                       tested=event["tested"],different=event["different"])
            for kind in KINDS:
                row.update({kind+"_"+k:event[kind][k] for k in FIELDS})
                for member in detail[kind]["changes"]:
                    if member["old_cast"] and member["new_cast"]:
                        m = {k:int(v) if type(v) is bool else v for k,v in member.items()}
                        changes.append(dict(seed=seed,case=name,year=event["year"],kind=kind,**m))
            rows.append(row)
        del out
    return rows,changes


def read(path):
    with path.open(encoding="utf-8",newline="") as stream:
        return [{k:v if k in ("case","kind","reason","stop","freshStop") else
                 float(v) if k in NUMERIC else int(v) for k,v in r.items() if v!=""} for r in csv.DictReader(stream)]


def check_changes(changes):
    by_round = defaultdict(dict)
    for m in changes:
        seed,case,year = (m[k] for k in IDENTITY)
        key = seed,case,year,m["kind"]
        person = m["person"]
        if (person in by_round[key] or m["kind"] not in KINDS or m["old_cast"]!=1 or m["new_cast"]!=1
                or m["old_yes"]==m["new_yes"] or m.get("freshVote",0) not in (0,1)):
            raise ValueError("Duplicate or invalid legislator")
        for t in ("old_","new_"):
            if not (0<=m[t+"draw"]<1 and 0<=m[t+"chance"]<=1 and m[t+"yes"]==(m[t+"draw"]<m[t+"chance"])):
                raise ValueError("Wrong threshold decision")
        score = (m["old_draw"]<m["new_chance"])==m["new_yes"]
        draw = (m["new_draw"]<m["old_chance"])==m["new_yes"]
        why = {(True,False):"score",(False,True):"draw",(True,True):"either",(False,False):"joint"}
        if (m["reason"]!=why[score,draw] or not isclose(sum(m[k] for k in EFFECTS),
                100*(m["new_chance"]-m["old_chance"]),abs_tol=1e-9)
                or m["kind"]=="history" and (m["old_draw"]!=m["new_draw"] or "freshVote" in m)):
            raise ValueError("Unexplained vote switch")
        by_round[key][person] = m
    return by_round


def results(rows,changes):
    by_round = check_changes(changes)
    outcomes = {}
    cursor = iter(rows)
    for group,seeds in GROUPS.items():
        totals = {case:Counter() for case in CASES}
        for seed in seeds:
            for case in CASES:
                t = totals[case]
                for year in range(2026,YEARS.stop,2):
                    row = next(cursor,None)
                    if not row or tuple(row[k] for k in IDENTITY)!=(seed,case,year) or row["passed"] not in (0,1):
                        raise ValueError("Missing or repeated ballot")
                    if year==2026:
                        t["initial"] += 1
                        t["firstPassed"] += row["passed"]
                    else:
                        t["retries"] += 1
                        t["returned"] += year==2028
                        t["changedOutcome"] += row["passed"]!=row["freshPassed"]
                        t["onlyWithHistory"] += row["passed"] and not row["freshPassed"]
                        t["onlyFresh"] += row["freshPassed"] and not row["passed"]
                        for kind in KINDS:
                            r = {k:row[kind+"_"+k] for k in FIELDS}
                            members = by_round.pop((seed,case,year,kind),{})
                            counts = Counter(m["reason"] for m in members.values())
                            if (not balanced(r) or len(members)!=r["changed"]
                                    or sum(m["new_yes"] for m in members.values())!=r["toYes"]
                                    or any(counts[k]!=r[k] for k in REASONS)):
                                raise ValueError("Roll call does not reconcile")
                            t.update({kind+"_"+k:v for k,v in r.items()})
                            if kind=="repeat":
                                tested = [m for m in members.values() if "freshVote" in m]
                                if len(tested)!=row["tested"] or sum(m["new_yes"]!=m["freshVote"] for m in tested)!=row["different"]:
                                    raise ValueError("Unmatched first-introduction control")
                                t["tested"] += row["tested"]
                                t["different"] += row["different"]
                    if row["passed"]:
                        t["approved"] += 1
                        break
        for case,t in totals.items():
            outcomes[group+"."+case] = dict(t)
    if by_round or next(cursor,None):
        raise ValueError("Unexpected roll calls after the last vote")
    return outcomes


def report(folder):
    files = ("ballots.csv","changes.csv")
    return dict(model=model_id(),generator=digest(Path(__file__)),archive=digest(ARCHIVE),
                files={k:digest(folder/k) for k in files},groups={k:list(v) for k,v in GROUPS.items()},
                size=SIZE,years=list(YEARS),text=EXAMPLE,conditions={k:asdict(c) for k,c in CASES.items()},
                results=results(*(read(folder/k) for k in files)))


def verify(folder):
    data = report(folder)
    if data!=json.loads((folder/"debate.json").read_text(encoding="utf-8")):
        raise ValueError("Rebuild the roll-call study")
    for name,spec in plans().items():
        if spec!=json.loads((folder/f"{name}.json").read_text(encoding="utf-8")):
            raise ValueError("Replay plan differs from the published design")
    return data


def build(folder,jobs):
    signature = model_id()
    folder.mkdir(exist_ok=True,parents=True)
    rows,changes = [],[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for batch,people in pool.map(sample,[s for seeds in GROUPS.values() for s in seeds]):
            rows.extend(batch)
            changes.extend(people)
            print("Population",batch[0]["seed"],flush=True)
    if signature!=model_id():
        raise ValueError("Model changed during simulation")
    for file,data in (("ballots.csv",rows),("changes.csv",changes)):
        with (folder/file).open("w",encoding="utf-8",newline="") as stream:
            writer = csv.DictWriter(stream,list(dict.fromkeys(k for r in data for k in r)))
            writer.writeheader()
            writer.writerows(data)
    write_json(folder/"debate.json",report(folder))
    for name,spec in plans().items():
        write_json(folder/f"{name}.json",spec)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=SAVED/"debate")
    cli.add_argument("--jobs",type=int,default=2)
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    if not args.verify:
        build(args.out,args.jobs)
    for k,r in verify(args.out)["results"].items():
        print(k,r.get("retries",0),r.get("repeat_changed",0),r.get("history_changed",0))
