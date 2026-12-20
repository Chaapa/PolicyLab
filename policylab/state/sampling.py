"""Survey-cell allocation for a small synthetic economy. Weights only enter reporting."""
from functools import lru_cache

import numpy as np
import pandas as pd

from .inputs import DATA


@lru_cache(maxsize=1)
def frame():
    return pd.read_csv(DATA / "cells.csv")


def balanced_cells(weights, ids, rng):
    """Minimum one per cell. Allocate the rest proportionally with one random offset."""
    w = np.asarray(weights, dtype=np.int64)
    n = len(ids)
    if n < len(w) or np.any(w <= 0):
        raise ValueError("A balanced panel needs at least one household per positive cell.")
    # Solve sum(max(1, lambda * weight)) = n before integer rounding.
    fixed = np.zeros(len(w), dtype=bool)
    while True:
        left = n - int(fixed.sum())
        total = int(w[~fixed].sum())
        small = (~fixed) & (left*w < total)
        if not small.any():
            break
        fixed |= small
    counts = np.ones(len(w), dtype=int)
    if left:
        offset = int(rng.get(ids[:1], "population allocation", total)[0])
        cumulative = (np.cumsum(w[~fixed])*left + offset)//total
        counts[~fixed] = np.diff(cumulative, prepend=0)
    cells = np.repeat(np.arange(len(w)), counts)
    order = np.argsort(rng.get(ids, "shuffle strata", 2**40), kind="stable")
    return cells[order]


def design(cell, balanced):
    masses = frame().weight.to_numpy()
    counts = np.bincount(cell, minlength=len(masses))
    if balanced:
        if np.any(counts == 0):
            raise ValueError("Incomplete coverage of the household frame")
        weights = (masses/counts)[cell]
    else:
        weights = np.full(len(cell), masses.sum()/len(cell))
    return weights, dict(covered=int((counts > 0).sum()), strata=len(counts),
                         smallest=int(counts.min()), singletons=int((counts == 1).sum()),
                         total_homes=int(masses.sum()),
                         effective=float(weights.sum()**2 / (weights @ weights)),
                         low=float(weights.min()), high=float(weights.max()))
