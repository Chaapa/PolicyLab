"""Compile typed amendments and resolve an annual schedule from closed accounts."""
from decimal import Decimal
import numpy as np

from ..state.library import LANDING
from .bills import APPLICATIONS, CATALOG, description, factor, referendum, sources, value_error
from .property import FREE, SELF

BENEFITS = ("child","senior","dividend","rent_aid")
DEFAULT_BURDEN = 30
METRICS = {
    "stress": ("Семьи с недоплатой","%"),
    "vacancy": ("Свободное жильё","%"),
    "owners": ("Семьи в собственном жилье","%"),
    "budget": ("Остаток бюджета","$"),
    "removed": ("Отстранены за коррупцию","чел."),
    "convicted": ("Доказанные нарушения","случаев"),
}
OPERATORS = {"gte":"≥","gt":">","lte":"≤","lt":"<"}


def catalog(layout):
    """Use the same units, bounds and regional codes in the form and compiler."""
    return dict(instruments={k:dict(label=v.label,unit=v.unit,domain=v.domain,
                min=v.minimum/factor(k),max=v.maximum/factor(k),step=1/factor(k),
                base=None if v.base is None else v.base/factor(k),benefit=k in BENEFITS)
                for k,v in CATALOG.items()},metrics=METRICS,operators=OPERATORS,applications=APPLICATIONS.copy(),
                districts={d.code:d.local for d in layout.districts})


def integer(value,low,high,name):
    if type(value) is not int or not low<=value<=high:
        raise ValueError(f"{name} — укажите целое число от {low} до {high}.")
    return value


def scalar(value,scale):
    if type(value) not in (int,float):
        raise ValueError("Введите число в указанных единицах.")
    v = Decimal(str(value))
    if not v.is_finite() or abs(v)>10**14 or v*scale!=int(v*scale):
        raise ValueError("Проверьте диапазон и точность числа.")
    return int(v*scale)


def validate(row,layout):
    if not isinstance(row,dict) or not isinstance(row.get("key"),str) or row["key"] not in CATALOG:
        raise ValueError("Выберите инструмент из каталога.")
    key = row["key"]
    allowed = {"key","value","start","end","when"}
    if key in BENEFITS:
        allowed.update(("below","taper","district","tenure"))
    if key=="rent_aid":
        allowed.remove("tenure")
        allowed.update(("burden","applications"))
        integer(row.get("burden",DEFAULT_BURDEN),0,100,"Доля дохода семьи в процентах")
        if "applications" in row:
            p = row["applications"]
            if not isinstance(p,dict) or set(p)!=set(APPLICATIONS):
                raise ValueError("Для заявлений укажите долю подающих, срок, число проверок и полноту документов.")
            integer(p["takeup"],0,100,"Доля подающих заявление, %")
            integer(p["delay"],0,10,"Минимальный срок в годах")
            integer(p["capacity"],0,1000,"Проверки на 1 000 исходных семей")
            integer(p["documents"],0,100,"Полные комплекты документов, %")
    if key=="cap":
        allowed.update(("phase","basis"))
    if set(row)-allowed:
        raise ValueError("У этого инструмента нет указанного параметра или условия.")
    value = scalar(row.get("value"),factor(key))
    error = value_error(key,value)
    if error:
        raise ValueError(error)
    start = integer(row.get("start",2027),2027,2076,"Год начала")
    if "end" in row:
        integer(row["end"],start,2076,"Последний год")
    if "basis" in row and row["basis"] not in ("company","controller"):
        raise ValueError("Лимит должен относиться к компании или группе под общим контролем.")
    if "phase" in row:
        integer(row["phase"],1,25,"Срок продажи")
    if "below" in row:
        integer(row["below"],1,1000000,"Порог дохода")
    if "taper" in row:
        if "below" not in row:
            raise ValueError("Для плавного снижения выплаты задайте верхний порог дохода.")
        integer(row["taper"],0,row["below"]-1,"Начало снижения")
    if "district" in row and row["district"] not in tuple(d.code for d in layout.districts):
        raise ValueError("Район отсутствует в текущей конфигурации.")
    if "tenure" in row and row["tenure"] not in ("tenant","owner"):
        raise ValueError("Выберите проживание в аренде или собственном жилье.")
    if "when" in row:
        cond = row["when"]
        if (not isinstance(cond,dict) or set(cond)!={"metric","op","value"}
                or cond["metric"] not in tuple(METRICS) or cond["op"] not in tuple(OPERATORS)):
            raise ValueError("Укажите известный показатель, сравнение и порог.")
        metric = cond["metric"]
        if METRICS[metric][1]=="%":
            integer(scalar(cond["value"],100),0,10000,"Порог в сотых долях процента")
        else:
            integer(cond["value"],-10**14 if metric=="budget" else 0,10**14,"Порог")
    return value


def settings(c):
    key = c["key"]
    rules = {key:scalar(c["value"],factor(key))}
    if c.get("basis")=="controller":
        rules["consolidated"] = True
    if "phase" in c:
        rules["phase"] = c["phase"]
    if "below" in c:
        rules[key+"_below"] = c["below"]
    target = {k:c[k] for k in ("district","tenure","taper") if k in c}
    if key=="rent_aid":
        target["burden"] = c.get("burden",DEFAULT_BURDEN)
        if "applications" in c:
            target["applications"] = c["applications"].copy()
    if target:
        rules[key+"_target"] = target
    return rules


def discussed(clauses,year):
    """One position per instrument. Prefer its current or next scheduled rate."""
    ordered = sorted(clauses,key=lambda c:c.get("start",2027))
    rules = {}
    for c in ordered:
        if c["key"] not in rules and c.get("end",2076)>=year:
            rules.update(settings(c))
    for c in reversed(ordered):
        if c["key"] not in rules:
            rules.update(settings(c))
    return rules


def compile_law(law,layout):
    if (not isinstance(law,dict) or set(law)!={"version","clauses"} or type(law["version"]) is not int
            or law["version"]!=1 or not isinstance(law["clauses"],list) or not law["clauses"]):
        raise ValueError("Нужен проект версии 1 с непустым списком норм clauses.")
    clauses = law["clauses"]
    periods,terms = {},[]
    for i,c in enumerate(clauses,1):
        try:
            value = validate(c,layout)
        except ValueError as exc:
            raise ValueError(f"Норма {i}. {exc}") from exc
        key = c["key"]
        start,end = c.get("start",2027),c.get("end",2076)
        for begin,finish,j in periods.setdefault(key,[]):
            if begin<=end and start<=finish:
                raise ValueError(f"Сроки норм {j} и {i} пересекаются. Разведите их по годам.")
        periods[key].append((start,end,i))
        spec = CATALOG[key]
        terms.append(dict(key=key,value=value,unit=spec.unit,base=spec.base,
                          **description(key,c.get("basis")=="controller")))
    ballot = any(referendum({t["key"]:t["value"]}) for t in terms)
    start = min(c.get("start",2027) for c in clauses)
    end = max(c["end"] for c in clauses) if all("end" in c for c in clauses) else None
    return dict(text=" + ".join(t["label"] for t in terms),law=law,structured=True,ready=True,
                rules=discussed(clauses,2026),terms=terms,package=len(clauses)>1,start=start,end=end,
                modifiers={},groups=list(dict.fromkeys(g for k in periods for g in CATALOG[k].groups)),
                monthly=[],needs=[],gaps=[],ballot=ballot,sources=sources(periods,ballot,"",False,[]),archive=LANDING)


def from_text(proposal):
    """Turn fully understood text into the same unit-preserving, editable document."""
    clauses = []
    for t in proposal["terms"]:
        k = t["key"]
        scale = factor(k)
        c = dict(key=k,value=t["value"]/scale if scale!=1 else t["value"],start=proposal["start"])
        if proposal["end"] is not None:
            c["end"] = proposal["end"]
        if k+"_below" in proposal["rules"]:
            c["below"] = proposal["rules"][k+"_below"]
        if k=="rent_aid":
            c.update(proposal["rules"]["rent_aid_target"])
        if k=="cap" and proposal["rules"].get("consolidated"):
            c["basis"] = "controller"
        if k=="cap" and "phase" in proposal["rules"]:
            c["phase"] = proposal["rules"]["phase"]
        clauses.append(c)
    return dict(version=1,clauses=clauses)


def condition_result(cond,prior):
    metric = cond["metric"]
    if metric=="stress":
        amount,total = prior["stressed"],prior["homes"]
    elif metric=="owners":
        amount,total = prior["owners"],prior["homes"]
    elif metric=="vacancy":
        amount,total = prior["units"]-prior["homes"],prior["units"]
    elif metric=="convicted" and prior.get("courtMode"):
        amount,total = prior["finalConvicted"],1
    else:
        amount,total = prior.get(metric),1
    if not total or amount is None:
        return None,None
    if METRICS[metric][1]=="%":
        # Compare exactly using the integer numerator, before rounding for display.
        diff = 10000*amount-total*scalar(cond["value"],100)
        measured = 100*amount/total
    else:
        diff = amount-cond["value"]
        measured = amount
    return measured,bool({"lt":diff<0,"lte":diff<=0,"gte":diff>=0,"gt":diff>0}[cond["op"]])


def resolve(clauses,year,effective,prior):
    rules,log = {},[]
    for i,c in enumerate(clauses):
        measured = None
        if year<c.get("start",2027):
            state = "pending"
        elif year>c.get("end",2076):
            state = "expired"
        elif effective is None or year<effective:
            state = "inactive"
        elif "when" in c:
            measured,ok = condition_result(c["when"],prior)
            state = "unknown" if ok is None else "active" if ok else "paused"
        else:
            state = "active"
        if state=="active":
            rules.update(settings(c))
        log.append(dict(index=i,state=state,observed=measured))
    return rules,log


def awards(family,rules,key):
    """Whole dollars per year, per recipient or per family for the rent ceiling."""
    h = family.h
    result = np.full(len(h.live),rules[key]*12,dtype=np.int64)
    target = rules.get(key+"_target",{})
    if "district" in target:
        area = next(i for i,d in enumerate(family.layout.districts) if d.code==target["district"])
        result[h.region!=area] = 0
    if "tenure" in target:
        title = family.units.title(h)
        mask = title==SELF if target["tenure"]=="owner" else (title!=SELF)&(title!=FREE)
        result[~mask] = 0
    if key+"_below" in rules:
        limit = rules[key+"_below"]*12
        if "taper" in target:
            width = limit-target["taper"]*12
            result = result*np.clip(limit-h.gross,0,width)//width
        else:
            result[h.gross>=limit] = 0
    return result
