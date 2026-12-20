"""Compare no reform, adoption in 2027, and implementation after a successful vote."""
from copy import deepcopy
from dataclasses import asdict
import json

from ..state.agents import Experiment
from ..state.library import ROOT
from ..state.production import MONETARY
from .bills import EXAMPLE, analyze
from .families import Families
from .politics import CHANNELS, PARTIES, Politics

DEFAULT_YEARS = 20
DEFAULTS = dict(run=0, text=EXAMPLE, years=DEFAULT_YEARS, follow=1, branch=0, channels=dict.fromkeys(CHANNELS,True))
SAVED = ROOT/"runs"/"society"


def calculate(run,proposal,*,years,follow,branch,channels,details=True):
    population = Families(run,branch,follow)
    authority = Politics()
    passed = None
    paths = {}
    # Start with an unaltered December journal, including in the adoption scenario.
    for path in ("base","law","voted"):
        households, assembly = deepcopy(population),deepcopy(authority)
        effective = 2027 if path=="law" else None
        for year in range(2026,2027+years):
            active = effective is not None and year>=effective
            if year>2026:
                households.year(year,proposal["rules"] if active else {})
            row = households.history[-1]
            row["active"] = active
            vote = path!="base" and not active and (year-2026)%2==0
            politics = assembly.session(households,proposal,year,channels,active,details and vote)
            if path=="voted" and vote and politics["passed"]:
                effective = passed = year+1
            politics["vote"] = vote
            row["opinion"] = politics["support"]
            row["campaign"] = sum(politics["funding"])
            row["lobby"] = politics["totalLobby"]
            row["politics"] = politics
        paths[path] = dict(rows=households.history,inheritances=households.receipts[:70],
            purchases=households.moves[:60],effective=effective)
    first = paths["base"]["rows"][0]
    threshold = proposal["rules"].get("cap")
    return dict(proposal=proposal,paths=paths,effective=passed,parties=PARTIES,
                scope=dict(seed=run.cfg.seed,homes=run.cfg.households,people=first["population"],follow=follow,
                           branch=branch,channels=channels,years=years,config=asdict(run.cfg)),
                affected=sum(max(0,f["initial"]-threshold) for f in first["firms"]) if threshold is not None else None)


def experiment(run,payload):
    if (not isinstance(payload,dict) or set(payload)-set(DEFAULTS)-{"preview"}
            or type(payload.get("preview",False)) is not bool):
        raise ValueError("Неизвестный параметр эксперимента.")
    spec = {**DEFAULTS,**payload}
    proposal = analyze(payload.get("text"))
    if not proposal["ready"] or spec.get("preview",False):
        return dict(proposal=proposal)
    years,follow,branch,channels = [spec[k] for k in ("years","follow","branch","channels")]
    if (type(years) is not int or not 1<=years<=50 or type(follow) is not int
            or not 1<=follow<=run.cfg.households or type(branch) is not int or branch not in (0,1)
            or branch>=len(run.ending_worlds) or not isinstance(channels,dict) or set(channels)!=set(CHANNELS)
            or not all(type(v) is bool for v in channels.values())):
        raise ValueError("Проверьте горизонт от 1 до 50 лет, семью, исходную ветку и каналы влияния.")
    result = calculate(run,proposal,years=years,follow=follow,branch=branch,channels=channels)
    source = SAVED/"comparison.json"
    if (source.is_file() and run.cfg==Experiment(start=1,**MONETARY) and not branch
            and all(channels.values()) and years==DEFAULT_YEARS and proposal["rules"]=={"cap":100}):
        study = json.loads(source.read_text(encoding="utf-8"))
        if study["config"]==asdict(run.cfg) and study["years"]==years and study["rules"]==proposal["rules"]:
            result["study"] = study
    return result


def snapshot(run):
    result = experiment(run,DEFAULTS)
    from ..state.library import read_block
    for hit in result["proposal"]["sources"]:
        hit["excerpt"] = read_block(hit["id"])["body"][:3200]
    return result
