"""Compare no reform, adoption in 2027, and implementation after a successful vote."""
from copy import deepcopy
from dataclasses import asdict
import json

from ..state.agents import Experiment
from ..state.library import ROOT
from ..state.regions import ACTIVE
from ..state.production import MONETARY
from ..state.policy import BASE
from .bills import EXAMPLE, CATALOG, analyze
from .agenda import AMENDMENTS
from .families import Families
from .choices import PLANS
from .settings import Conditions, INITIAL, model_id
from .politics import CHANNELS, PARTIES, Politics

DEFAULT_YEARS = 20
DEFAULTS = dict(run=0, text=EXAMPLE, years=DEFAULT_YEARS, conditions=asdict(INITIAL), follow=1, branch=0, channels=dict.fromkeys(CHANNELS,True))
SAVED = ROOT/"runs"/"society"


def calculate(run,proposal,*,years,follow,branch,channels,details=True,conditions=INITIAL):
    population = Families(run,branch,follow,conditions)
    start,end = proposal.get("start",2027),proposal.get("end")
    authority = Politics()
    passed = None
    paths = {}
    # Start with an unaltered December journal, including in the adoption scenario.
    for path in ("base","law","voted"):
        households, assembly = deepcopy(population),deepcopy(authority)
        effective = start if path=="law" else None
        for year in range(2026,2027+years):
            active = effective is not None and year>=effective and (not end or year<=end)
            if year>2026:
                laws = assembly.laws(year)
                if active:
                    laws.update(proposal["rules"])
                households.year(year,laws)
            row = households.history[-1]
            row["active"] = active
            vote = ((path=="voted" and effective is None) or (path=="law" and year==2026))
            vote = vote and (year-2026)%2==0 and (end is None or year<end)
            politics = assembly.session(households,proposal,year,channels,active,details and vote,formal=vote and path=="voted")
            if path=="voted" and vote and politics["passed"]:
                effective = passed = max(start,year+1)
            politics["vote"] = vote
            row["opinion"] = politics["support"]
            row["campaign"] = sum(politics["funding"])
            row["lobby"] = politics["totalLobby"]
            row["politics"] = politics
        paths[path] = dict(rows=households.history,inheritances=households.receipts[:70],
            purchases=households.moves[:60],effective=effective)
    first = paths["base"]["rows"][0]
    threshold = proposal["rules"].get("cap")
    return dict(proposal=proposal,paths=paths,effective=passed,parties=PARTIES,plans=PLANS,
                amendments={k:dict(value=v,label=CATALOG[k].label,unit=CATALOG[k].unit) for k,v in AMENDMENTS.items()},
                scope=dict(region=ACTIVE.code,name=ACTIVE.name,layout=asdict(run.layout),seed=run.cfg.seed,homes=run.cfg.households,people=first["population"],follow=follow,
                           branch=branch,channels=channels,years=years,config=asdict(run.cfg),
                           conditions=asdict(conditions),model=model_id(),
                           carried=population.economy.economic_law,
                           schedules=sorted(population.economy.program),continued=population.plants.linked,
                           skipped=sorted({k for k,v in asdict(run.policy).items() if v!=getattr(BASE,k)
                                and k not in population.economy.economic_law} if branch else set())),
                affected=sum(max(0,f["initial"]-threshold) for f in first["firms"]) if threshold is not None else None)


def experiment(run,payload):
    if (not isinstance(payload,dict) or set(payload)-set(DEFAULTS)-{"preview"}
            or type(payload.get("preview",False)) is not bool):
        raise ValueError("Неизвестный параметр эксперимента.")
    spec = {**DEFAULTS,**payload}
    conditions = Conditions.parse(spec["conditions"])
    proposal = analyze(payload.get("text"))
    if not proposal["ready"] or spec.get("preview",False):
        return dict(proposal=proposal)
    years,follow,branch,channels = [spec[k] for k in ("years","follow","branch","channels")]
    if (type(years) is not int or not 1<=years<=50 or type(follow) is not int
            or not 1<=follow<=run.cfg.households or type(branch) is not int or branch not in (0,1)
            or branch>=len(run.ending_worlds) or not isinstance(channels,dict) or set(channels)!=set(CHANNELS)
            or not all(type(v) is bool for v in channels.values())):
        raise ValueError("Проверьте горизонт от 1 до 50 лет, семью, исходную ветку и каналы влияния.")
    result = calculate(run,proposal,years=years,follow=follow,branch=branch,channels=channels,conditions=conditions)
    source = SAVED/"comparison.json"
    if (source.is_file() and run.cfg==Experiment(start=1,**MONETARY) and not branch and run.layout==ACTIVE.layout
            and conditions==INITIAL and proposal["start"]==2027 and proposal["end"] is None
            and all(channels.values()) and years==DEFAULT_YEARS and proposal["rules"]=={"cap":100}):
        study = json.loads(source.read_text(encoding="utf-8"))
        if study.get("model")==result["scope"]["model"] and study["config"]==asdict(run.cfg) and study["years"]==years and study["rules"]==proposal["rules"]:
            result["study"] = study
    return result


def snapshot(run):
    result = experiment(run,DEFAULTS)
    from ..state.library import read_block
    for hit in result["proposal"]["sources"]:
        hit["excerpt"] = read_block(hit["id"])["body"][:3200]
    return result
