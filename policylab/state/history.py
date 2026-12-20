"""One-year housing hindcasts. No current population cells enter this exercise."""
from types import SimpleNamespace
import zipfile

import numpy as np
from .regions import ACTIVE
import pandas as pd

from .agents import Experiment, landlords
from .housing import settle_housing
from .inputs import DATA
from .library import digest, write_json
from .markets import Random
from .policy import BASE

FILE = DATA / "history" / "rent-check.json"
YEARS = (2022, 2023, 2024)


def sample(year, folder=DATA):
    path = (folder / "csv_hco.zip" if year == 2024 else
            folder / "history" / f"{year}-housing.zip")
    state = "ST" if year == 2022 else "STATE"
    fields = [state, "TYPEHUGQ", "WGTP", "NP", "TEN", "RNTP", "ADJHSG", "HINCP", "ADJINC"]
    with zipfile.ZipFile(path) as archive, archive.open("psam_h08.csv") as f:
        frame = pd.read_csv(f, usecols=fields)
    if not frame[state].eq(8).all():
        raise ValueError("Expected Colorado housing records")
    rows = frame.query("TYPEHUGQ == 1 and NP > 0 and WGTP > 0 and TEN == 3 and RNTP > 0").copy()
    if rows.empty or rows[fields].isna().any().any():
        raise ValueError("Incomplete rent sample")
    rows["rent"] = np.rint(rows.RNTP * rows.ADJHSG / 10000).astype("int64")
    rows["monthly"] = np.rint(rows.HINCP.clip(lower=0) * rows.ADJINC / 120000).astype("int64")
    meta = dict(year=year, records=len(rows), weighted=int(rows.WGTP.sum()),
                mean=float(np.average(rows.rent, weights=rows.WGTP)), sha256=digest(path),
                url=f"https://www2.census.gov/programs-surveys/acs/data/pums/{year}/1-Year/csv_hco.zip")
    return rows, meta


def project(rows, seed, n=3500):
    """Run only the rental market with fixed nominal income from the starting survey."""
    cfg = Experiment(households=n, seed=seed)
    rng = Random(seed, 0)
    ids = np.arange(1, n+1)
    draws = rng.get(ids, "historical renter", int(rows.WGTP.sum()))
    picked = rows.iloc[np.searchsorted(rows.WGTP.cumsum(), draws, side="right")]
    rent = picked.rent.to_numpy(copy=True)
    income = picked.monthly.to_numpy()
    h = SimpleNamespace(id=ids, tenure=ids*0+3, landlord=ids*0-1, region=rng.get(ids, "district", ACTIVE.layout.size),
                        place=rng.get(ids, "distance", 100), deposit=rent.copy(), home_cost=rent.copy(),
                        rent=rent, rent_due=ids*0, fees=ids*0, renewal=1+rng.get(ids, "anniversary", 12))
    world = SimpleNamespace(h=h, l=landlords(h, rng, cfg))
    for month in range(1, 13):
        status, _, _ = settle_housing(world, Random(seed, month), BASE, income.copy(), income)
    active = ~status["temp"]
    if not active.any():
        raise ArithmeticError("No contracts at the end of replay")
    # Anchor the sampled change to the full starting survey mean.
    change = float(h.rent[active].mean() - h.home_cost.mean())
    return change, float(100*status["temp"].mean())


def build(folder=DATA, seeds=range(42, 52)):
    sources, rows = [], []
    for year in YEARS:
        frame, source = sample(year, folder)
        sources.append(source)
        if year > YEARS[0]:
            row = rows[-1]
            row.update(observed=source["mean"], error=row["prediction"]-source["mean"],
                       flatError=row["base"]-source["mean"])
        if year != YEARS[-1]:
            changes, temporary = np.array([project(frame, seed) for seed in seeds]).T
            values = source["mean"] + changes
            rows.append(dict(start=year, end=year+1, base=source["mean"], prediction=float(values.mean()),
                             minimum=float(values.min()), maximum=float(values.max()),
                             temporary=float(temporary.mean())))
    return dict(rows=rows, sources=sources, seeds=list(seeds), sample=3500,
                mae=float(np.mean([abs(r["error"]) for r in rows])),
                flatMae=float(np.mean([abs(r["flatError"]) for r in rows])))


if __name__ == "__main__":
    results = build()
    write_json(FILE, results)
    print(results["rows"])
