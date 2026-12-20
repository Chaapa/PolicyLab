"""Income handoff diagnostics are descriptive and must preserve the published panel."""
import csv
import json
from pathlib import Path

import numpy as np

from policylab.state.library import digest
from tools.income_continuity import transition, attribution, summary


def test_income_changes_include_boundaries_and_separate_zeroes():
    a = np.array([0,5,10,9,10,10])
    b = np.array([2,0,20,5,5,99])
    ids = np.array([True,True,True,True,True,False])
    change = transition(a,b,ids)
    assert change["positive"] == 4 and change["fromZero"] == 1
    assert change["toZero"] == 1 and change["halves"] == 2 and change["doubles"] == 1
    assert attribution(a,b,a,b,ids) == {"primarySteps":6,"otherSteps":0}
    assert attribution(a,b,a,a,ids) == {"primarySteps":0,"otherSteps":6}


def test_income_components_can_offset():
    # A wage rise would double income in isolation. A fall in other pay offsets part of it.
    x = np.array([100])
    keep = np.array([True])
    assert attribution(x,np.array([160]),np.array([0]),x,keep) == {"primarySteps":1,"otherSteps":-1}


def test_published_continuity_report():
    folder = Path(__file__).resolve().parents[1]/"docs/income-bridge"
    report = json.loads((folder/"continuity.json").read_text(encoding="utf-8"))
    path = folder/"continuity.csv"
    with path.open(encoding="utf-8") as file:
        rows = [{k:v if k in ("case","group") else int(v) for k,v in r.items()}
                for r in csv.DictReader(file)]
    assert len(rows)==240 and digest(path)==report["csv"]
    assert report["results"]==summary(rows)
    assert report["generator"]==digest(folder.parents[1]/"tools/income_continuity.py")
