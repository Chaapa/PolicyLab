"""Matched replications of user proposals. Compare only surviving opening household IDs."""
from dataclasses import asdict, replace
from hashlib import sha256
import json

import numpy as np

from ..state.agents import Experiment
from ..state.engine import simulate
from ..state.policy import BASE
from ..state.programs import compile_rules
from ..state.regions import ACTIVE
from .bills import analyze
from .court import FIELDS as COURT
from .debate import summary as debate_summary
from .law import compile_law, from_text
from .property import SELF, FREE
from .rent_aid import TOTALS as RENT_AID
from .applications import TOTALS as APPLICATIONS
from .service import DEFAULTS, PAIRS, PATHS, calculate
from .settings import Conditions, model_id

COHORTS = ("tenants", "ownerFamilies", "lowIncome", "businessFamilies", "childFamilies")
TOTALS = ("budget", "owners", "stressed", "population", "employees", "domesticJobs", "plantsOpen",
          "corporate", "debt", "publicDebt", "rentMean", "aid", "tax", "divorces", "supportPaid",
          "careCost", "crimes", "defaults", "built", "purchases", "median", "gini",
          "investorDebt","investorIssued","investorLoss","investorSeized","newSold","housingGain",
          "biggest","groupLargest","visibleExcess","groupExcess","linksFound","servicing",
          "retainedJobs","joblessMonths","displaced","rehired","domesticPay","productionCredit","bankLoss",
          "aidDenied","localDebt","emergencyDebt","governmentInterest","mortgageRetained",
          "stateDefault","localWriteoff","bankFailures","banksClosed","recapitalized","bankAid",
          "plansMet","plansMissed","planExtra","planChoices","investment",
          "depositors","placed","rushClaims","rushPaid","rushQueued","depositLoss","claimedCover",
          "coverPaid","uninsuredLoss","saversHit","depositYield","lifeBudget","goalSpent","goalShort",
          "goalSwitches","schoolSpent","homeSpent","bufferSpent",
          "newDeposits","locked","releasedEarly","retainedSavers","workStudents","timeRefused",
          "careUsed","timeShort","studyUsed","workHours","freeHours","timeBudget","wealthChange",
          "gained","fell","negative","newNegative","endWealth",
          "banksReopened","reopenDenied","reopenSpent","returnBase","returnPresent","returnSavers","returnEver",
          "nurseryUsed","nannyUsed","nurseryPaid","nannyPaid","careBuyers","careWaiting","skillGain","skilled",
          "purchaseEligible","purchaseApplicants","cheaperToBuy","auditRequested","auditReserve","auditAvailable",
          "auditCost","casesReported","investigated","convicted","pendingCases","expiredCases","unavailableCases",
          "lateInvestigated","lateConvicted","lateRestored","latePublicRestored","lateFines","lateRemoved","warningCount",
          "income","payroll","pensions","continuedOther","outsidePay")
CARE = ("careStaff","careStaffHours","carePayroll","careInputs","careSurplus","careBudget","careAuthorized",
        "carePublic","careUnused","careDiscount","careExpansion","careAdded","careHelped","careShortHomes","careNoRequest")
OUTLOOK = ("forecastPeople","forecastHours","observedHours","forecastError","courseAtRisk",
           "reconsidered","choseWork","careAdjusted","careMoved")
OPTIONAL = frozenset(CARE+OUTLOOK+COURT+RENT_AID+APPLICATIONS)
TOTALS += CARE+OUTLOOK+COURT+RENT_AID+APPLICATIONS+("trainees",)
MODES = {"single":1, "laws":2, "assumptions":2}


def fingerprint(value):
    encoded = json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(",",":"))
    return sha256(encoded.encode()).hexdigest()


def number(value,lo,hi,label):
    if type(value) is not int or not lo<=value<=hi:
        raise ValueError(f"{label} — целое число от {lo} до {hi}.")
    return value


def proposal(draft):
    if isinstance(draft,dict) and set(draft)=={"law"}:
        return compile_law(draft["law"],ACTIVE.layout)
    if isinstance(draft,dict) and set(draft)=={"text"} and isinstance(draft["text"],str):
        result=analyze(draft["text"])
        if result["ready"]:
            result["law"]=from_text(result)
            return result
    raise ValueError("Проверьте текст проекта или загрузите допустимый JSON закона.")


def design(origin,options):
    """Freeze the actual 2026 branch, independent of subsequent edits in the viewer."""
    if not isinstance(options,dict) or set(options)-{"mode","plans","years","count","seed","size","branch","follow"}:
        raise ValueError("Проверьте настройки серии.")
    branch=number(options.get("branch",0),0,len(origin.ending_worlds)-1,"Ветка 2026 года")
    cfg=replace(origin.cfg,households=options.get("size",origin.cfg.households),seed=options.get("seed",origin.cfg.seed))
    raw=dict(version=1,model=model_id(),region=ACTIVE.code,config=asdict(cfg),branch=branch,
             policy=asdict(origin.policy if branch else BASE),program=origin.program if branch else "",
             mode=options.get("mode","single"),years=options.get("years",5),count=options.get("count",5),
             follow=options.get("follow",1),plans=options.get("plans"))
    return validate(raw)


def validate(spec):
    keys={"version","model","region","config","branch","policy","program","mode","years","count","follow","plans"}
    if (not isinstance(spec,dict) or set(spec)!=keys or type(spec["version"]) is not int or spec["version"]!=1
            or spec["model"]!=model_id() or spec["region"]!=ACTIVE.code):
        raise ValueError("План серии должен соответствовать этой версии модели и региону.")
    config=spec["config"]
    if (not isinstance(config,dict) or set(config)!=asdict(Experiment()).keys() or
            not all(type(v) is int for v in config.values())):
        raise ValueError("Проверьте параметры населения.")
    n=number(config["households"],100,15000,"Семей")
    count=number(spec["count"],1,100,"Повторов")
    number(config["seed"],0,2**53-count,"Первое начальное число")
    number(spec["years"],1,50,"Лет")
    number(spec["follow"],1,n,"Семья")
    branch=number(spec["branch"],0,1,"Ветка")
    Experiment(**config)
    if (not isinstance(spec["program"],str) or not isinstance(spec["policy"],dict)
            or set(spec["policy"])!=asdict(BASE).keys()):
        raise ValueError("Проверьте начальные правила.")
    rules=compile_rules(spec["program"])
    policy=BASE.amend(spec["policy"])
    if not branch and (rules or policy!=BASE):
        raise ValueError("У исходной ветки нет поправок.")
    mode,plans=spec["mode"],spec["plans"]
    if (not isinstance(mode,str) or mode not in MODES or not isinstance(plans,list) or len(plans)!=MODES[mode]):
        raise ValueError("Выберите один закон или пару вариантов.")
    normalized=[]
    for plan in plans:
        if not isinstance(plan,dict) or "draft" not in plan or set(plan)-{"draft","conditions","channels"}:
            raise ValueError("Укажите проект и условия варианта.")
        proposal(plan["draft"])
        conditions=Conditions.parse(plan.get("conditions",{}))
        channels=plan.get("channels",DEFAULTS["channels"])
        if (not isinstance(channels,dict) or channels.keys()!=DEFAULTS["channels"].keys()
                or not all(type(v) is bool for v in channels.values())):
            raise ValueError("Проверьте каналы влияния.")
        normalized.append(dict(draft=plan["draft"],conditions=asdict(conditions),channels=channels))
    a,b=normalized[0],normalized[-1]
    if mode=="laws" and (a["conditions"]!=b["conditions"] or a["channels"]!=b["channels"]):
        raise ValueError("Для сравнения законов нужны одинаковые условия и каналы влияния.")
    if mode=="assumptions" and a["draft"]!=b["draft"]:
        raise ValueError("Для проверки допущений нужен один закон.")
    return {**spec,"plans":normalized}


def contrasts(spec):
    pairs={}
    for slot in "AB"[:len(spec["plans"])]:
        for name,(left,right) in PAIRS.items():
            pairs[slot+"."+name]=(slot+"."+left,slot+"."+right)
    if len(spec["plans"])==2:
        for key in ("law","voted","base","absent"):
            pairs["BA."+key]=("B."+key,"A."+key)
    return pairs


def cohorts(f):
    h=f.h
    owner=f.units.title(h)
    return dict(tenants=(owner!=SELF)&(owner!=FREE),ownerFamilies=owner==SELF,
                lowIncome=h.gross<35000,businessFamilies=h.business>0,childFamilies=h.kids>0)


def household(f,index,year,wealth):
    """Cash flows and closing stocks for an ID, without silently following another family."""
    h,b=f.h,f.units
    if not h.live[index]:
        return None
    record=dict(unit=int(h.unit[index])+1,owner=int(b.title(h)[index]),wealth=int(wealth[index]),
                cash=int(h.cash[index]),loan=int(h.loan[index]),gross=int(h.gross[index]),
                arrears=int(h.arrears[index]),fund=int(h.fund[index]))
    if year>2026:
        record.update(tax=int(h.assessed[index]),aid=int(f.grants[index]),purchase=int(f.purchase[index]),
                      borrowed=int(f.borrowed[index]),rent=int(b.rent_paid[index]),
                      principal=int(b.principal_paid[index]),balance=f.book.record(index))
        record["rentAid"] = int(f.rent_paid_aid[index]) if f.rent_paid_aid is not None else 0
        if f.rent_assessment and f.rent_assessment.decisions:
            record["rentApplication"] = f.rent_assessment.decisions.record(index)
    return record


def capture(f,row,focus):
    n=f.original
    money=f.wealth()[:n].copy()
    return dict(wallet=money,live=f.h.live[:n].copy(),
                values={key:row.get(key,0 if key in OPTIONAL and row["year"]>2026 else None) for key in TOTALS},
                detail=household(f,focus-1,row["year"],money) if focus else None)


def difference(left,right,masks):
    out={k:(round(a-right["values"][k],8) if a is not None and right["values"][k] is not None else None)
         for k,a in left["values"].items()}
    common=left["live"] & right["live"]
    delta=left["wallet"]-right["wallet"]
    seen,samples={},{}
    for k,target in masks.items():
        ids=np.flatnonzero(common & target)
        seen[k]=len(ids)
        out[k]=round(float(delta[ids].mean()),6) if len(ids) else None
        if len(ids):
            samples[k]=int(ids[np.abs(delta[ids]).argmax()])+1
    return dict(delta=out,matched=seen,examples=samples)


def replicate(spec,seed,progress=None,*,detail=None,focus=None):
    """One new starting population per seed, reused exactly across A and B."""
    cfg=Experiment(**spec["config"])
    number(seed,cfg.seed,cfg.seed+spec["count"]-1,"Начальное число")
    branch=spec["branch"]
    focus=number(spec["follow"] if focus is None else focus,1,cfg.households,"Семья") if detail else None
    pairs=contrasts(spec)
    if detail is not None and (not isinstance(detail,str) or detail not in pairs):
        raise ValueError("Неизвестная пара траекторий.")
    total=12+(12-cfg.start+1 if branch else 0)+len(spec["plans"])*len(PATHS)*(spec["years"]+1)
    step=0
    def tick(*_):
        nonlocal step
        step+=1
        if progress:
            progress(step,total)
    run=simulate(replace(cfg,seed=seed),BASE.amend(spec["policy"]),progress=tick,
                 baseline_only=not branch,program=spec["program"])
    snapshots={}
    masks=None
    dates={}
    debate={}
    checks=0
    for letter,plan in zip("AB",spec["plans"]):
        def observe(path,f,row):
            nonlocal masks
            tick()
            if masks is None:
                masks=cohorts(f)
            key=letter+"."+path
            if not detail or key in pairs[detail]:
                snapshots.setdefault(key,[]).append(capture(f,row,focus))
        result=calculate(run,proposal(plan["draft"]),years=spec["years"],follow=spec["follow"],
                         branch=branch,channels=plan["channels"],details=False,
                         conditions=Conditions(**plan["conditions"]),observe=observe)
        voted=result["paths"]["voted"]
        debate[letter]=debate_summary(result["debate"])
        dates[letter]=dict(approved=result["approved"],effective=result["effective"],
                           applied=voted["firstApplied"],votes=[r["year"] for r in voted["rows"] if r["politics"]["formal"]])
        checks+=sum(p["audit"]["total"] for p in result["paths"].values())
        del result
    if detail:
        left,right=pairs[detail]
        return dict(seed=seed,focus=focus,pair=detail,groups=[k for k,m in masks.items() if m[focus-1]],
                    left=left,right=right,years=[dict(year=2026+i,left=a["detail"],right=b["detail"],
                    delta=a["detail"]["wealth"]-b["detail"]["wealth"] if a["detail"] and b["detail"] else None)
                    for i,(a,b) in enumerate(zip(snapshots[left],snapshots[right],strict=True))])
    panels={}
    for name,(left,right) in pairs.items():
        panels[name]=[difference(a,b,masks) for a,b in zip(snapshots[left],snapshots[right],strict=True)]
    return dict(seed=seed,groups={k:int(m.sum()) for k,m in masks.items()},dates=dates,checks=checks,
                panels=panels,debate=debate)
