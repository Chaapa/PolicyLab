"""Build privacy-preserving donor cells and a local, pinned state-law library."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import zipfile

import numpy as np
import pandas as pd

from .library import ARCHIVE, ORIGIN, build_index, digest, write_json
from .regions import ACTIVE
from .demography import prepare
from . import surveys

DATA = ACTIVE.people

CENSUS = "https://www2.census.gov/programs-surveys/acs/data/pums/2024/1-Year/"
SOURCES = {ARCHIVE: ORIGIN + ARCHIVE, surveys.ARCHIVE:surveys.CHAS,
           **{f"csv_{k}co.zip": CENSUS + f"csv_{k}co.zip" for k in "hp"}}
TIERS = ["Under $35k", "$35–70k", "$70–120k", "$120–200k", "$200k+"]
TENURE = {1: "Mortgage", 2: "Owned outright", 3: "Renter", 4: "Rent free"}


def donor_sample(folder=DATA, extra=()):
    """Keep calibration tables aligned with the exact donor cell construction."""
    def load(kind, columns):
        with zipfile.ZipFile(folder / f"csv_{kind}co.zip") as archive:
            with archive.open(f"psam_{kind}08.csv") as handle:
                frame = pd.read_csv(handle, usecols=columns.split(), dtype={"SERIALNO": str})
                if not frame.STATE.eq(8).all():
                    raise ValueError("Unexpected state in Colorado file")
                return frame

    housing = load("h", "STATE SERIALNO TYPEHUGQ WGTP NP TEN HINCP ADJINC ADJHSG RNTP SMOCP")
    people = load("p", "STATE SERIALNO SPORDER AGEP ESR COW WAGP WKHP ADJINC SEX RAC1P HISP SCHL DIS PWGTP "
                  + " ".join([*(f"PWGTP{i}" for i in range(1,81)), *extra]))
    occupied = housing.TYPEHUGQ.eq(1) & housing.NP.gt(0) & housing.WGTP.gt(0)
    h = housing[occupied].set_index("SERIALNO", verify_integrity=True).copy()
    p = people[people.SERIALNO.isin(h.index)].copy()
    if p.duplicated(["SERIALNO", "SPORDER"]).any() or not (p.groupby("SERIALNO").size().reindex(h.index) == h.NP).all():
        raise ValueError("Incomplete household membership")
    p["earnings"] = p.WAGP.fillna(0).clip(lower=0) * p.ADJINC / 1e6
    p["minor"] = (p.AGEP < 18).astype(int)
    eligible = (p.AGEP >= 18) & ((p.ESR.isin([1, 2]) & p.COW.eq(1)) | p.ESR.eq(3))
    employee = (p[eligible].sort_values(["earnings", "SPORDER"], ascending=[False, True])
                .drop_duplicates("SERIALNO").set_index("SERIALNO"))
    h["children"] = p.groupby("SERIALNO").minor.sum()
    h["kids"] = (h.children > 0).astype(int)
    h["worker"] = h.index.isin(employee.index).astype(int)
    h["size"] = h.NP
    h["annual"] = (h.HINCP * h.ADJINC / 1e6).clip(lower=0)
    h["tier"] = np.searchsorted([35_000, 70_000, 120_000, 200_000], h.annual, side="right")
    h["tenure"] = h.TEN.astype(int)
    h["housing"] = np.where(h.TEN.eq(3), h.RNTP.fillna(0), h.SMOCP.fillna(0)) * h.ADJHSG / 1e6
    h["labor"] = employee.earnings.reindex(h.index).fillna(0).clip(upper=h.annual)
    h["hours"] = employee.WKHP.clip(12, 40).reindex(h.index).fillna(0)
    h["hours"] = np.where((h.hours == 0) & h.worker.eq(1), 32, h.hours)
    keys = ["tier", "tenure", "worker", "kids"]
    fields = ["size", "children", "annual", "housing", "labor", "hours"]
    # Merge sparse cells with their parent group, preserving the total weight.
    for field in ("kids", "worker", "tier"):
        counts = h.groupby(keys).WGTP.transform("size")
        if counts.min() >= 20:
            break
        parents = [k for k in keys if k != field]
        collapse = counts.lt(20).groupby([h[k] for k in parents]).transform("max")
        if field in ("worker", "kids"):
            # Preserve the numerical worker and child shares in merged cells.
            key = field + "_key"
            h[key] = h[field].mask(collapse, -1)
            keys[keys.index(field)] = key
        else:
            h.loc[collapse, field] = 0
    rows = []
    source_cells = {}
    for _, group in h.groupby(keys):
        source_cells.update(dict.fromkeys(group.index, len(rows)))
        w = group.WGTP
        item = {name: round(float(np.average(group[name], weights=w)), 5)
                for name in fields + ["worker", "kids"]}
        item.update(weight=int(w.sum()), records=len(group), tenure=int(group.tenure.iloc[0]))
        if item["worker"] > 0:
            item["labor"] /= item["worker"]
            item["hours"] /= item["worker"]
        if item["kids"] > 0:
            item["children"] /= item["kids"]
        rows.append(item)
    cells = pd.DataFrame(rows)
    if cells.records.min() < 20 or cells.weight.sum() != h.WGTP.sum():
        raise ValueError("Invalid cell coverage")
    return housing, people, h, p, employee, cells, source_cells


def extract(folder=DATA):
    housing, people, h, p, employee, cells, source_cells = donor_sample(folder)
    cells.to_csv(folder / "cells.csv", float_format="%.6f", index=False)
    prepare(p, employee, source_cells, folder)
    surveys.prepare_chas(folder)
    report = dict(edition="2024 ACS 1-year PUMS, Colorado, state 08",
                  prepared_utc=datetime.now(timezone.utc).isoformat(),
                  sources={f: {"url": url, "sha256": digest(folder / f)} for f, url in SOURCES.items() if f.startswith("csv_")},
                  person_model_sha256=digest(folder/"person-model.json"),
                  evidence_sha256=digest(folder/"evidence.json"),
                  raw_housing_rows=len(housing), raw_person_rows=len(people), households=len(h),
                  people_in_housing=len(p), group_quarters=int((housing.TYPEHUGQ != 1).sum()),
                  excluded_vacant=int((housing.TYPEHUGQ.eq(1) & housing.NP.eq(0)).sum()),
                  weighted_households=int(h.WGTP.sum()), cells=len(cells), smallest_cell=int(cells.records.min()),
                  renter_pct=float(np.average(h.TEN.eq(3), weights=h.WGTP)*100),
                  worker_pct=float(np.average(h.worker, weights=h.WGTP)*100),
                  with_children_pct=float(np.average(h.kids, weights=h.WGTP)*100),
                  weighted_mean_income=float(np.average(h.annual, weights=h.WGTP)),
                  cells_sha256=digest(folder / "cells.csv"))
    write_json(folder / "acs.json", report)
    return report


def fetch():
    import requests
    DATA.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        dest = (ACTIVE.laws if name == ARCHIVE else DATA) / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            continue
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        pending = dest.with_suffix(".pending")
        pending.write_bytes(r.content)
        with zipfile.ZipFile(pending) as z:
            if z.testzip():
                raise ValueError(f"Corrupt archive {name}")
        pending.replace(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--cells-only", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        fetch()
    if not args.cells_only:
        print("Indexed headings", build_index()["headings"])
    print(extract())
