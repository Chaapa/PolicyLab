"""Reproduce the example A/B study or a plan exported by the local society viewer."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import partial
import json
from pathlib import Path

from policylab.society.series import COHORTS, TOTALS, contrasts, design, fingerprint, replicate, validate
from policylab.society.service import SAVED
from policylab.society.settings import model_id
from policylab.state.library import write_json
from tools.society_families import opening


def example():
    return design(opening(3000,42),dict(mode="laws",count=8,years=10,
        plans=[dict(draft=dict(law=dict(version=1,clauses=[dict(key="cap",value=80,phase=phase)])))
               for phase in (1,5)]))


def flat(result):
    for row in result["rows"]:
        for name,panel in sorted(row["panels"].items()):
            for i,rec in enumerate(panel):
                yield dict(seed=row["seed"],pair=name,year=2026+i,
                    **{slot+"_"+key:values[key] for slot,values in row["dates"].items()
                       for key in ("approved","effective","applied")},
                    **{k:rec["delta"][k] for k in (*TOTALS,*COHORTS)},
                    **{"matched_"+k:rec["matched"][k] for k in COHORTS})


def verify(folder=SAVED):
    data=json.loads((folder/"repeats.json").read_text(encoding="utf-8"))
    spec=validate(data["spec"])
    if (data["id"]!=fingerprint(spec) or data["model"]!=model_id() or spec["mode"]!="laws"
            or spec["years"]!=10 or spec["count"]!=8 or spec["config"]["households"]!=3000
            or [p["draft"]["law"]["clauses"] for p in spec["plans"]]!=
            [[{"key":"cap","value":80,"phase":v}] for v in (1,5)]
            or [r["seed"] for r in data["rows"]]!=list(range(42,50))):
        raise ValueError("Check the matched series design")
    for row in data["rows"]:
        if row["checks"]<2*4*10*11 or row["panels"].keys()!=contrasts(spec).keys():
            raise ValueError("Incomplete contrasts")
        for name,panel in row["panels"].items():
            if len(panel)!=11 or any(v for r in panel for v in r["delta"].values() if name=="BA.absent"):
                raise ValueError("Unmatched years or proposal effect without a proposal")
            for r in panel:
                for k in COHORTS:
                    n=r["matched"][k]
                    if not 0<=n<=row["groups"][k] or (n==0)!=(r["delta"][k] is None):
                        raise ValueError("Incorrect cohort comparison")
    with (folder/"repeats.csv").open(encoding="utf-8") as file:
        if list(csv.DictReader(file))!=[{k:"" if v is None else str(v) for k,v in r.items()} for r in flat(data)]:
            raise ValueError("Incomplete A/B export")
    detail=data["detail"]
    if detail["seed"]!=42 or detail["pair"]!="BA.law" or len(detail["years"])!=11:
        raise ValueError("Invalid sample family")
    for r in detail["years"]:
        delta=r["left"]["wealth"]-r["right"]["wealth"] if r["left"] and r["right"] else None
        if r["delta"]!=delta:
            raise ValueError("Family wealth mismatch")


def build(spec,dest,jobs):
    spec=validate(spec)
    start=spec["config"]["seed"]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        rows=list(pool.map(partial(replicate,spec),range(start,start+spec["count"])))
    pair="BA.law" if len(spec["plans"])==2 else "A.implementation"
    focus=rows[0]["panels"][pair][-1]["examples"].get("tenants",spec["follow"])
    detail=replicate(spec,start,detail=pair,focus=focus)
    if model_id()!=spec["model"]:
        raise RuntimeError("The simulation changed during the study")
    result=dict(model=spec["model"],spec=spec,id=fingerprint(spec),rows=rows,detail=detail)
    dest.parent.mkdir(parents=True,exist_ok=True)
    write_json(dest,result)
    with dest.with_suffix(".csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,list(next(flat(result))))
        writer.writeheader()
        writer.writerows(flat(result))
    print(len(rows),"matched populations",sum(r["checks"] for r in rows),"checks",focus,"example household")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--spec",type=Path)
    cli.add_argument("--out",type=Path)
    cli.add_argument("--jobs",type=int,default=1)
    args=cli.parse_args()
    if args.spec:
        data=json.loads(args.spec.read_text(encoding="utf-8-sig"))
        if not args.out or args.out.suffix.lower()!=".json" or args.out.resolve() in (
                args.spec.resolve(),(SAVED/"repeats.json").resolve()):
            cli.error("Set --out to a separate file with a .json extension")
        build(data.get("spec",data),args.out,args.jobs)
    else:
        build(example(),SAVED/"repeats.json",args.jobs)
        verify()
