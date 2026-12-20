"""Check one-year owner-occupancy changes against separate Colorado survey years."""
import zipfile

import pandas as pd

from ..state.library import digest
from ..state.regions import ACTIVE


def ownership_history(rows):
    # Apply the model's unadjusted annual share change to an observed opening
    # share. This is a portability test, NOT a reconstruction of past economies.
    delta = sum(r["ownershipDrift"] for r in rows) / len(rows)
    observations = []
    for year in (2022,2023,2024):
        path = ACTIVE.people/("csv_hco.zip" if year==2024 else f"history/{year}-housing.zip")
        with zipfile.ZipFile(path) as archive, archive.open("psam_h08.csv") as f:
            frame = pd.read_csv(f,usecols=["TYPEHUGQ","NP","WGTP","TEN"])
        occupied = frame.query("TYPEHUGQ==1 and NP>0 and WGTP>0")
        weights = occupied.WGTP
        if not len(occupied) or not occupied.TEN.isin([1,2,3,4]).all():
            raise ValueError("Incomplete housing survey")
        share = float(weights[occupied.TEN.isin([1,2])].sum()*100/weights.sum())
        observations.append(dict(year=year,share=share,records=len(occupied),digest=digest(path)))
    results = []
    for start, end in zip(observations,observations[1:]):
        projected = start["share"]+delta
        results.append(dict(year=end["year"],start=start["share"],estimate=projected,actual=end["share"],
                            error=projected-end["share"],flat=start["share"]-end["share"]))
    return dict(observations=observations,rows=results,drift=delta,
                mae=sum(abs(e["error"]) for e in results)/len(results),
                flatMae=sum(abs(e["flat"]) for e in results)/len(results))
