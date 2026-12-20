"""Exercise alternative internal boundaries without activating another territory."""
import json

import pytest

from policylab.state.regions import District, Layout, catalog, law_folders, available_models
from policylab.state.production import MONETARY
from policylab.state.engine import simulate, Experiment
from policylab.society.service import experiment, EXAMPLE
from policylab.society.politics import passage


def test_nested_catalog(tmp_path):
    for code in ["AA","AA-09","AA-09-005","AA-090","BB-01"]:
        root=tmp_path.joinpath(*code.split("-"))
        root.mkdir(parents=True)
        (root/"region.json").write_text(json.dumps(dict(code=code,name=code,year=2026,
            laws="laws",population="population",simulation=True)))
    regions=catalog(tmp_path)
    assert regions["AA-09-005"].parent=="AA-09" and regions["AA"].parent is None
    assert len(law_folders("AA",tmp_path))==4
    assert set(law_folders("AA-09",tmp_path))=={regions[k].laws for k in ("AA-09","AA-09-005")}
    assert law_folders("AA-09-005",tmp_path)==[regions["AA-09-005"].laws]
    assert not available_models(tmp_path)
    with pytest.raises(ValueError):
        law_folders("AA-0",tmp_path)


def test_validate_layout():
    d=District("a","One","Один",0,3,1,1)
    for districts,committee in [((d,d),1), ((),1), ((d,),0), ((d,),4)]:
        with pytest.raises(ValueError):
            Layout(districts,committee)
    with pytest.raises(ValueError):
        Layout.parse(dict(committee=1,districts=[dict(name="No seats")]))


@pytest.mark.parametrize("size",[1,5])
def test_configured_layout_from_population_to_ballot(size):
    layout=Layout(tuple(District(f"A{i}",f"test{i}",f"area{i}",0,9,2,1) for i in range(size)),5)
    run=simulate(Experiment(1000,start=1,**MONETARY),baseline_only=True,layout=layout)
    assert set(run.people.district)=={d.name for d in layout.districts}
    out=experiment(run,dict(text=EXAMPLE,years=4))
    assert len(out["scope"]["layout"]["districts"])==size and "study" not in out
    for path in out["paths"].values():
        for r in path["rows"]:
            assert len(r["regions"])==size and sum(r["regions"])==r["population"]
            assert sum(r["politics"]["house"])==layout.house
            assert sum(r["politics"]["senate"])==layout.senate
            assert r["politics"]["officeholders"]==layout.house+layout.senate+1
            if r["year"]>2026:
                assert not r["sectorError"]
                assert size>1 or not r["moved"]
    assert passage(3,size*6,size*2,False,False,0,0,layout)[0]
    assert not passage(3,size*6-1,size*2,False,False,0,0,layout)[0]
