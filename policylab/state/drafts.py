"""Bilingual local bill reader. Only reviewed, bounded policy values can reach settlement."""
from decimal import Decimal
import http.client
import json
import os
import re

from .policy import BASE, RULES

PATTERNS = {
    "sharing": r"(?:worker|employee) profit[- ]shar(?:e|ing)|(?:share|pay|distribute|give)\b.*?\bprofits?\b.*?\b(?:employees|workers)\b|(?:дол\w*|част\w*) прибыли (?:для )?(?:работник\w*|сотрудник\w*)|(?:делить|отда\w*|направ\w*|распредел\w*|выплач\w*|платить|переда\w*).*?(?:прибыл\w*.*?(?:работник\w*|сотрудник\w*)|(?:работник\w*|сотрудник\w*).*?прибыл\w*)",
    "wage": r"minimum wage|wage floor|hourly wage|минимальн\w* (?:оплат\w*|ставк\w*|зарплат\w*|заработн\w*)|минималк\w*|мрот|оплат\w* труда",
    "sales": r"sales tax|налог\w* (?:с|на) продаж\w*",
    "business": r"corporate (?:income )?tax|business tax|налог\w* на прибыль|корпоративн\w* налог\w*|налог\w* (?:на|для) компани\w*",
    "income": r"personal (?:income )?tax|(?<!corporate )income tax|ндфл|подоходн\w* налог\w*|налог\w* на доход\w*",
    "late": r"late (?:charges?|fees?)|штраф\w* за просрочк\w*|пен[ия]\w* за (?:аренд\w*|просрочк\w*)",
    "deposit": r"(?:security )?deposit|залог\w*|депозит\w*",
    "screen": r"income screen|income requirement|требован\w* к доход\w*|порог доход\w*",
    "rent_growth": r"rent (?:increase|growth|cap)|рост\w* (?:цен\w* на )?(?:аренд\w*|квартплат\w*)|индексаци\w* аренд\w*|повышени\w* аренд\w*",
    "frequency": r"rent interval|интервал\w* (?:пересмотра|повышения)",
    "sick": r"sick (?:leave|time)|больничн\w*",
    "premium": r"famli|family leave premium|взнос\w* на семейн\w*",
    "entry": r"(?:more|new|additional) (?:shops|competitors|firms|companies)|market entry|нов\w* (?:компани\w*|предприяти\w*|фирм\w*|конкурент\w*)",
    "child": r"\bchild(?:ren)?\b|ребен\w*|ребенк\w*|детск\w* пособ\w*|на детей|детям",
    "senior": r"senior\w*|elderly|пенсионер\w*|пожил\w*|(?:старше|от)\s*65|65\+",
    "dividend": r"dividend|each resident|every (?:person|resident|citizen)|per (?:person|resident)|кажд\w* (?:жител\w*|граждан\w*|человек\w*)|базов\w* доход\w*|всем (?:жител\w*|граждан\w*|людям)",
    "hiring": r"payroll credit|hiring credit|мал\w* бизнес\w*|мал\w* предприяти\w*",
}
OLLAMA = os.environ.get("POLICYLAB_OLLAMA_MODEL", "").strip()


def complete_clause(key, text):
    """Match the whole clause so a negation, territory or exception cannot vanish."""
    from ..society.bills import PATTERNS as annual
    if re.search(r"\b(?:не|not|never|don't|нельзя|только|кроме|except|unless|лишь|для богатых)\b",text):
        return False
    if key == "sharing":
        return bool(re.fullmatch(
            r"(?:worker profit[- ]sharing \d+(?:\.\d+)?%|employee profit[- ]sharing \d+(?:\.\d+)?%|"
            r"(?:distribute|share|pay) \d+(?:\.\d+)?% of (?:positive )?(?:after-tax )?profits? (?:to|with) (?:employees|workers)|"
            r"(?:выплачивать|платить|передавать|отдавать) (?:сотрудникам|работникам) \d+(?:\.\d+)?% (?:чистой )?прибыли|"
            r"доля прибыли (?:для )?(?:сотрудников|работников) \d+(?:\.\d+)?%)",text))
    shape = re.sub(r"-?\d+(?:\.\d+)?", "#", text)
    if any(re.fullmatch(pattern,shape) for pattern in annual.get(key,())):
        return True
    name = "(?:" + PATTERNS[key] + ")"
    action = (r"(?:(?:ввести|установить|повысить|снизить|ограничить|выплачивать|платить|запретить|отменить|"
              r"обнулить|убрать|разрешить|set|limit|raise|lower|pay|give|waive|ban|abolish|remove|allow|no) )?(?:the )?")
    number = r"(?:до |to |of |at |на уровне |в размере |[=:] )?\$? ?#(?: ?(?:долларов|dollars?|usd|%|\$))?"
    period = r"(?: (?:per hour|per month|в час|в месяц|ежемесячно|месяц\w*|months?|час\w*|hours?|в год|per year))?"
    return bool(re.fullmatch(action+"(?:"+name+"(?:(?: |: )"+number+")?|"+number+" "+name+")"+period,shape))


def parse_bill(text):
    if not isinstance(text,str) or not 1<=len(text.strip())<=2000:
        raise ValueError("Enter a proposal of up to 2,000 characters.")
    clean = re.sub(r"(?<=\d),(?=\d{3}\b)","",text.casefold().replace("ё","е"))
    clean = re.sub(r"(?<=\d),(?=\d)",".",clean)
    clean = re.sub(r"\s+", " ", clean.replace("\n",";"))
    clauses = re.split(r"[,;]|\s+(?:and|и|а также)\s+|(?<!\d)\.\s+",clean)
    changes, rejected = {}, []
    for raw in clauses:
        s = raw.strip(" .!?")
        if not s:
            continue
        keys = [k for k,pattern in PATTERNS.items() if re.search(pattern,s)]
        if "frequency" in keys and "rent_growth" in keys:
            keys.remove("rent_growth")
        if len(keys) != 1:
            rejected.append(raw.strip())
            continue
        key = keys[0]
        if not complete_clause(key,s):
            rejected.append(raw.strip())
            continue
        if key=="senior":
            s=re.sub(r"(?:старше|от)\s*65|65\+","",s)
        unit = RULES[key].unit
        numbers = re.findall(r"-?\d+(?:\.\d+)?",s)
        if key == "sharing" and (not re.search(r"\d\s*%", s)
                or re.search(r"\$|\b(?:revenue|gross|annual|quarterly|before tax|loss|losses)\b|выручк|убыт|годов|квартал|до налог", s)):
            rejected.append(raw.strip())
            continue
        waived = re.search(r"ban\b|abolish|no late|waive|remove|отмен\w*|запрет\w*|убрат\w*|без штраф\w*|обнул\w*",s)
        if waived and numbers:
            value=None
        elif key=="late" and not numbers:
            value = 0 if waived else 1 if re.search(r"разреш\w*|allow",s) else None
        elif waived and not numbers and key in ("income","sales","business","premium","deposit","child","dividend","senior"):
            value=0
        elif len(numbers)==1:
            value=Decimal(numbers[0])
            invalid = (re.search(r"\b(?:by|из|с)\s*[$]?\d+",s)
                       or re.search(r"\b(?:if|only|except|unless|below|above|under|excluding|кроме|только|исключая|если|при доходе|при условии|ниже|выше|не более чем на)\b",s)
                       or re.search(r"\b(?:billion|million|тыс|миллион\w*|тысяч\w*)\b",s)
                       or re.search(r"(?:подня|повыс|увелич|сниз|уменьш)\w*.*\bна\s*[$]?\d",s)
                       or re.search(r"ежегод|в год|a year|annual(?:ly)?|per year",s) and unit.startswith("USD")
                       or re.search(r"\b(?:евро|руб\w*|euro\w*)\b|[₽€]",s))
            if invalid or ("%" in s and unit not in ("bp","% of one rent","% of rent","% of initial firms")):
                value=None
            elif unit in ("bp","cents/hour"):
                value*=100
            elif key in ("deposit","screen") and "%" not in s and re.search(r"месяц\w*|months?|[xх]|раз\w*",s):
                value*=100
        else:
            value=None
        if value is None or value!=int(value) or key in changes or not RULES[key].low<=value<=RULES[key].high:
            rejected.append(raw.strip())
        else:
            changes[key]=int(value)
    BASE.amend(changes)
    return dict(changes=changes, rejected=rejected, mode="Local rules")


def local_model(text):
    """Optional loopback-only Ollama adapter. The model cannot choose a URL or run code."""
    if not OLLAMA or not isinstance(text,str) or not 1<=len(text.strip())<=2000:
        raise ValueError("Local model unavailable or proposal too long")
    spec = {k:dict(type="integer",minimum=v.low,maximum=v.high) for k,v in RULES.items()}
    schema = {"type":"object","properties":{
        "changes":{"type":"object","properties":spec,"additionalProperties":False},
        "rejected":{"type":"array","items":{"type":"string"}}},
        "additionalProperties":False,"required":["changes","rejected"]}
    units = {k:[v.label,v.unit] for k,v in RULES.items()}
    system = ("Translate only explicit absolute changes in a policy proposal. "
              "Use integer units. Convert percentage rates to basis points for bp. "
              "Convert hourly dollars to cents. A switch of 0 bans fees. "
              "List every unsupported or ambiguous clause in rejected. Omit unspecified fields. "
              "Never fill examples or defaults. Output JSON only. "+json.dumps(units))
    request = dict(model=OLLAMA,stream=False,format=schema,options={"temperature":0},
                   messages=[dict(role="system",content=system),dict(role="user",content=text)])
    client = http.client.HTTPConnection("127.0.0.1",11434,timeout=40)
    try:
        client.request("POST","/api/chat",json.dumps(request),{"Content-Type":"application/json"})
        response=client.getresponse()
        if response.status!=200:
            raise ValueError("Local model unavailable")
        parsed=json.loads(json.loads(response.read(40000))["message"]["content"])
        BASE.amend(parsed["changes"])
        if not isinstance(parsed["rejected"],list) or not all(isinstance(s,str) for s in parsed["rejected"]):
            raise ValueError("Invalid local reply")
        return dict(changes=parsed["changes"],rejected=parsed["rejected"],mode="Local model")
    except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException) as exc:
        raise ValueError("Local model failed. Try the built-in reader.") from exc
    finally:
        client.close()
