"""Colorado ACS aggregates and a frozen test of simulated one-year share changes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path
import urllib.request
from zipfile import ZipFile

import numpy as np
import pandas as pd

from policylab.society.families import Families
from policylab.society.property import FREE, SELF
from policylab.society.service import DEFAULTS, SAVED
from policylab.society.politics import Politics
from policylab.society.settings import model_id
from policylab.state.library import digest, write_json
from policylab.state.regions import ACTIVE
from tools.society_families import opening

YEARS=(*range(2013,2020),*range(2021,2025))
FIELDS=("ownership","vacancy","rentBurden","employment","children","seniors")
SEEDS=tuple(range(42,62))
PANEL=ACTIVE.people/"history"/"acs-panel.json"
SOURCE="https://www2.census.gov/programs-surveys/acs/data/pums/{}/1-Year/csv_{}co.zip"


def archive(year,k):
    name="housing" if k=="h" else "people"
    return ACTIVE.people/(f"csv_{k}co.zip" if year==2024 else f"history/{year}-{name}.zip")


def survey(year):
    sources={}
    def table(k,fields):
        path=archive(year,k)
        with ZipFile(path) as z:
            csvname=f"ss{year%100}{k}co.csv" if year<=2016 else f"psam_{k}08.csv"
            with z.open(csvname) as stream:
                frame=pd.read_csv(stream,usecols=lambda name:name in fields.split()+["ST","STATE","SERIALNO"],
                                  dtype={"SERIALNO":str},skipinitialspace=True,na_values=[" "])
        state="ST" if year<2023 else "STATE"
        if frame.empty or not frame[state].eq(8).all():
            raise ValueError(f"Unexpected sample in {path}")
        sources[k]=dict(url=SOURCE.format(year,k),sha256=digest(path),records=len(frame))
        return frame

    housing=table("h","TYPE TYPEHUGQ NP WGTP TEN RNTP HINCP ADJHSG ADJINC")
    people=table("p","PWGTP ESR AGEP")
    group="TYPE" if "TYPE" in housing else "TYPEHUGQ"
    dwellings=housing[(housing[group]==1)&(housing.WGTP>0)]
    occupied=dwellings[dwellings.NP>0]
    tenants=occupied[(occupied.TEN==3)&(occupied.RNTP>0)&(occupied.HINCP>0)]
    residents=people[people.SERIALNO.isin(occupied.SERIALNO)&(people.PWGTP>0)]
    adults=residents[(residents.AGEP>=18)&residents.ESR.isin([1,2,3,6])]
    if (not occupied.TEN.isin([1,2,3,4]).all() or occupied.SERIALNO.duplicated().any()
            or len(residents)!=occupied.NP.sum() or tenants[["ADJINC","ADJHSG"]].isna().any().any()):
        raise ValueError(f"Incomplete ACS inputs for {year}")
    def share(frame,mask,weight="WGTP"):
        num=int(frame.loc[mask,weight].sum())
        den=int(frame[weight].sum())
        if not 0<=num<=den or not den:
            raise ValueError(f"Invalid weighted sample for {year}")
        return dict(numerator=num,denominator=den,sample=len(frame),share=100*num/den)
    values=dict(ownership=share(occupied,occupied.TEN.isin([1,2])),
                vacancy=share(dwellings,dwellings.NP==0),
                rentBurden=share(tenants,120*tenants.RNTP*tenants.ADJHSG>=3*tenants.HINCP*tenants.ADJINC),
                employment=share(adults,adults.ESR.isin([1,2]),"PWGTP"),
                children=share(residents,residents.AGEP<18,"PWGTP"),
                seniors=share(residents,residents.AGEP>=65,"PWGTP"))
    return dict(year=year,sources=sources,values=values)


def refresh(download=False):
    pinned=json.loads(PANEL.read_text(encoding="utf-8")) if PANEL.exists() else None
    if download and not pinned:
        raise ValueError("Restore the aggregate file with the source digests first")
    rows=[]
    for i,year in enumerate(YEARS):
        if download:
            for k in ("h","p"):
                path=archive(year,k)
                if not path.exists():
                    pending=path.with_suffix(".pending")
                    with urllib.request.urlopen(SOURCE.format(year,k),timeout=120) as stream:
                        pending.write_bytes(stream.read())
                    if digest(pending)!=pinned[i]["sources"][k]["sha256"]:
                        raise ValueError(f"Source version differs for {year} {k}")
                    pending.replace(path)
        row=survey(year)
        if pinned and row!=pinned[i]:
            raise ValueError(f"Survey version mismatch in {year}")
        rows.append(row)
        print(year,{k:round(v["share"],2) for k,v in row["values"].items()},flush=True)
    if not pinned:
        write_json(PANEL,rows)


def rates(f):
    h,p,b=f.h,f.p,f.units
    tenant=h.live & ~np.isin(b.title(h),[SELF,FREE]) & (h.gross>0)
    adult=p.alive & (p.age>=18)
    return dict(ownership=float(100*(b.title(h)[h.live]==SELF).mean()),
                vacancy=float(100*(1-h.live.sum()/len(b.owner))),
                rentBurden=float(100*(120*b.rent[h.unit[tenant]]>=3*h.gross[tenant]).mean()),
                employment=float(100*p.work[adult].mean()),
                children=float(100*(p.age[p.alive]<18).mean()),
                seniors=float(100*(p.age[p.alive]>=65).mean()))


def change(seed):
    population=Families(opening(10000,seed))
    assembly=Politics()
    assembly.session(population,None,2026,DEFAULTS["channels"],False,False)
    before=rates(population)
    population.year(2027,assembly.laws(2027))
    after=rates(population)
    return dict(seed=seed,opening=before,closing=after)


def transitions(panel,changes):
    """Fit only the amplitude on 2014–16. Earlier holdout predates the 2024 model inputs."""
    if [r["year"] for r in panel]!=list(YEARS) or [r["seed"] for r in changes]!=list(SEEDS):
        raise ValueError("Incomplete history or simulations")
    actual={}
    for r in panel:
        year=r["year"]
        for k in ("h","p"):
            src=r["sources"][k]
            if src["url"]!=SOURCE.format(year,k) or len(src["sha256"])!=64 or src["records"]<=0:
                raise ValueError("Invalid source")
        actual[year]={}
        for field in FIELDS:
            v=r["values"][field]
            if not (v["sample"]>0 and 0<=v["share"]<=100 and v["share"]==100*v["numerator"]/v["denominator"]):
                raise ValueError("Invalid weighted percentage")
            actual[year][field]=v["share"]
    rows,summary=[],{}
    for key in FIELDS:
        drift=sum(r["closing"][key]-r["opening"][key] for r in changes)/len(changes)
        train=[actual[y][key]-actual[y-1][key] for y in range(2014,2017)]
        # Select among pre-specified shrinkage factors using earlier observations only.
        factor=min((1,.75,.5,.25,0),key=lambda a:sum((x-drift*a)**2 for x in train))
        for end in YEARS:
            if end-1 not in actual:
                continue
            start=actual[end-1][key]
            obs=actual[end][key]
            split="fit" if end<=2016 else "control" if end<=2019 else "diagnostic"
            rec=dict(metric=key,split=split,year=end,actual=obs,flat=start,
                     trend=(2*start-actual[end-2][key]) if end-2 in actual else None,
                     model=start+drift,adjusted=start+factor*drift)
            for name in ("model","flat","trend","adjusted"):
                rec[name+"Error"]=rec[name]-obs if rec[name] is not None else None
            rows.append(rec)
        stats=dict(drift=drift,factor=factor)
        for split in ("fit","control","diagnostic"):
            subset=[r for r in rows if r["metric"]==key and r["split"]==split and r["trend"] is not None]
            stats[split]={name:sum(abs(r[name+"Error"]) for r in subset)/len(subset)
                          for name in ("model","flat","trend","adjusted")}
            stats[split]["count"]=len(subset)
        summary[key]=stats
    return rows,summary


def verify(folder=SAVED):
    report=json.loads((folder/"validation.json").read_text(encoding="utf-8"))
    panel=json.loads(PANEL.read_text(encoding="utf-8"))
    if report["model"]!=model_id() or report["panel"]!=panel or report["generator"]!=digest(Path(__file__)):
        raise ValueError("Rebuild historical checks")
    for r in panel:
        for k,src in r["sources"].items():
            path=archive(r["year"],k)
            if path.exists() and digest(path)!=src["sha256"]:
                raise ValueError(f"Survey changed at {path}")
    rows,summary=transitions(panel,report["changes"])
    with (folder/"validation.csv").open(encoding="utf-8") as file:
        table=list(csv.DictReader(file))
    if (report["rows"]!=rows or report["summary"]!=summary or
            table!=[{k:"" if v is None else str(v) for k,v in r.items()} for r in rows]):
        raise ValueError("Inconsistent historical scores")


def build(jobs):
    signature=model_id()
    panel=json.loads(PANEL.read_text(encoding="utf-8"))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        changes=list(pool.map(change,SEEDS))
    rows,summary=transitions(panel,changes)
    if model_id()!=signature:
        raise RuntimeError("Model changed during historical check")
    data=dict(model=signature,panel=panel,changes=changes,rows=rows,summary=summary,generator=digest(Path(__file__)))
    SAVED.mkdir(exist_ok=True,parents=True)
    write_json(SAVED/"validation.json",data)
    with (SAVED/"validation.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    verify()
    for k,item in summary.items():
        print(k,item['factor'],item['control'])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jobs",type=int,default=1)
    cli.add_argument("--refresh",action="store_true",help="Recompute ACS statistics from local ZIPs")
    cli.add_argument("--download",action="store_true",help="Fetch missing official archives and verify against pinned checksums")
    cli.add_argument("--verify",action="store_true")
    args=cli.parse_args()
    if args.refresh or args.download:
        refresh(args.download)
    elif args.verify:
        verify()
    else:
        build(args.jobs)
