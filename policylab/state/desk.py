"""Proposal preparation, source-aware drafting and optional loopback-only language models."""
from calendar import month_name
import http.client
import json
import re

from .drafts import parse_bill
from .policy import BASE, RULES
from .programs import HOME, FIRM, compile_rules, natural_grant

OFFICE = "https://content.leg.colorado.gov/agencies/office-legislative-legal-services/olls-bill-drafting-publications-services"
FORMAT = "https://content.leg.colorado.gov/sites/default/files/colorado-legislative-drafting-manual-accessible.pdf"
TAX = "https://content.leg.colorado.gov/agencies/legislative-council-staff/tabor"
CONSTITUTION = "https://content.leg.colorado.gov/agencies/office-legislative-legal-services/constitutional-requirements"
TARGET_NAMES = {"resident":"each resident","child":"each child under 18","senior":"each resident aged 65 or older",
                "worker":"each employed focal worker","company":"each operating firm","levy":"each household"}


def ollama(path, data=None, timeout=1):
    client = http.client.HTTPConnection("127.0.0.1",11434,timeout=timeout)
    try:
        if data is None:
            client.request("GET",path)
        else:
            client.request("POST",path,json.dumps(data),{"Content-Type":"application/json"})
        answer = client.getresponse()
        if answer.status != 200:
            raise ValueError("Ollama did not complete the request.")
        return json.loads(answer.read(250_000))
    except (OSError,ValueError,http.client.HTTPException) as exc:
        raise ValueError("Local model unavailable. Choose the built-in agent in Models.") from exc
    finally:
        client.close()


def model_names():
    try:
        # Only installed, non-cloud names can be selected. No automatic download.
        return sorted({m["name"] for m in ollama("/api/tags").get("models",[])
                       if isinstance(m.get("name"),str) and m["name"] and not m.get("remote_host")
                       and not re.search("cloud",m["name"],re.I)})[:60]
    except (ValueError,TypeError,AttributeError):
        return []


def consult(model, job, text):
    if model not in model_names() or not isinstance(text,str) or not 1<=len(text)<=9000:
        raise ValueError("Select an installed local model and provide a shorter input.")
    tasks = {
        "draft": ("Translate this proposal to JSON with keys changes (object of integer targets), "
                  "program (monthly formulas string), rejected (array of unsupported clauses). "
                  "Use only explicit amounts. Rates in bp = percent times 100. Dollar wage times 100. "
                  "Leave unspecified fields absent. Never invent amounts. Mark ambiguous clauses rejected. "
                  "For conditional transfers use a line like child = 100 if income < 4500 else 0. "
                  "Targets resident, child, worker, senior, levy are per recipient monthly USD using "
                  +str(sorted(HOME))+". Target company uses "+str(sorted(FIRM))+". "
                  "Use min, max and basic arithmetic. Supported targets and units "
                  +json.dumps({k:[r.label,r.unit] for k,r in RULES.items()})),
        "court": ("You are a Colorado policy simulation reviewer. Identify ambiguities and issues for human review "
                  "in the provided draft and checklist. Do not decide legal validity. No invented sources, "
                  "numbers or verdicts. Reply briefly in the language of the proposal."),
        "analysis": ("Explain only the supplied simulated result and question. Preserve the units and time period. "
                     "Do not invent data, probabilities or effects. Answer briefly in the question language.")
    }
    if job not in tasks:
        raise ValueError("Unsupported role.")
    args=dict(model=model,stream=False,options={"temperature":0,"num_predict":900},
              messages=[dict(role="system",content=tasks[job]),dict(role="user",content=text)])
    if job=="draft":
        args["format"]="json"
    try:
        result=ollama("/api/chat",args,timeout=60)["message"]["content"]
        if not isinstance(result,str) or not result.strip():
            raise ValueError("No model response.")
        if job!="draft":
            return result[:5000]
        parsed=json.loads(result)
        if not isinstance(parsed,dict) or set(parsed)-{"changes","program","rejected"}:
            raise ValueError("Unexpected draft fields.")
        return parsed
    except (KeyError,TypeError,ValueError) as exc:
        raise ValueError("Local model returned no usable result. Check Models or use the built-in agent.") from exc


def value(key, n):
    unit = RULES[key].unit
    if key=="rent_growth" and n==10_000:
        return "no modeled ceiling"
    if unit=="switch":
        return "permitted" if n else "waived"
    if unit=="bp":
        return f"{n/100:g}%"
    if unit=="cents/hour":
        return f"USD {n/100:.2f} per hour"
    return f"{n} {unit}"


def read_proposal(text):
    """Preserve unmatched provisions. One line may also contain several plain targets."""
    changes, program, rejected = {}, [], []
    for part in re.split(r"[\n;]+",text):
        part = part.strip()
        if not part:
            continue
        formula=natural_grant(part)
        if formula or re.match(r"^(resident|senior|child|worker|company|levy)\s*=",part):
            program.append(formula or part)
            continue
        if len(part)>2000:
            rejected.append(part)
            continue
        result=parse_bill(part)
        if changes.keys() & result["changes"].keys():
            rejected.append(part)
        else:
            changes.update(result["changes"])
            rejected.extend(result["rejected"])
    return dict(changes=changes,program="\n".join(program),rejected=rejected)


def prepare(payload):
    if not isinstance(payload,dict) or set(payload)-{"text","program","changes","start","model","interpret"}:
        raise ValueError("Invalid proposal fields.")
    text, model = payload.get("text",""),payload.get("model","")
    start = payload.get("start",4)
    if type(start) is not int or not 1<=start<=12 or not isinstance(text,str) or len(text)>4000:
        raise ValueError("Choose one month in 2026 and a proposal of up to 4,000 characters.")
    changes, program = payload.get("changes",{}), payload.get("program","")
    rejected=[]
    source="Reviewed terms"
    if payload.get("interpret") is True:
        if not text.strip():
            raise ValueError("Write a proposal first.")
        if model:
            parsed=consult(model,"draft",text)
            source="Ollama · "+model
        else:
            parsed=read_proposal(text)
            source="Built-in reader"
        changes,program,rejected=parsed.get("changes",{}),parsed.get("program",""),parsed.get("rejected",[])
    if not isinstance(changes,dict) or not isinstance(rejected,list) or not all(isinstance(v,str) for v in rejected):
        raise ValueError("Invalid rule mapping.")
    BASE.amend(changes)
    changes={k:v for k,v in changes.items() if v!=getattr(BASE,k)}
    rules=compile_rules(program)
    program=program.strip()
    topics=sorted({RULES[k].domain for k in changes} | ({"Budget"} if set(rules)-{"levy"} else set())
                  | ({"Tax"} if "levy" in rules else set()))
    tax=any(changes.get(k,0)>getattr(BASE,k) for k in ("business","income","sales")) or "levy" in rules
    funding=any(k in changes for k in ("senior","child","dividend","hiring")) or bool(set(rules)-{"levy"})
    checks=[]
    def issue(title,note,url):
        checks.append(dict(title=title,note=note,url=url))
    if rejected or not (changes or rules):
        issue("Unmapped provisions","Identify an explicit mechanism for each clause before economic testing.",OFFICE)
    if len(topics)>1:
        issue("Single subject","Explain how the provisions serve one connected purpose. Different topics are a review flag, not a finding.",CONSTITUTION)
    if tax:
        issue("Revenue measure","This scenario routes a rate increase or a new levy to voters. Real classification needs review.",TAX)
    if "wage" in changes:
        issue("Constitutional wage provision","Check the constitutional floor and the proper amendment procedure. The simulated floor is an economic assumption.",CONSTITUTION)
    if funding:
        issue("Funding","Specify appropriation, duration, eligible recipients and administration. The model debits its treasury.",FORMAT)
    issue("Legal drafting","Check the complete text, cross-references, timing and procedure with legislative counsel.",OFFICE)
    lines=["POLICYLAB   /   COLORADO   /   RESEARCH DRAFT",
           "Simulation only. Unfiled. No legal effect.","",
           "A BILL FOR AN ACT","Concerning "+(", ".join(topics).lower() or "a proposed public measure")+".","",
           "Be it enacted by the General Assembly of the State of Colorado:",""]
    if text.strip():
        lines+=["Statement of purpose as submitted",text.strip(),""]
    number=1
    for key,v in changes.items():
        rule=RULES[key]
        anchor=("Review "+rule.citation if key=="wage" else "Amend C.R.S. "+rule.citation) if rule.citation else "New provision. Section number reserved"
        lines += [f"SECTION {number}. {anchor}. {rule.label}.",
                  f"For the covered transactions the applicable value shall be {value(key,v)}.",
                  "Current model value: "+value(key,getattr(BASE,key))+".","Scope: "+rule.scope,
                  *(["Reference: "+rule.url] if rule.url else []),""]
        number+=1
    for key in rules:
        line=next(r for r in program.splitlines() if r.partition("=")[0].strip()==key)
        action="collect a supplemental charge from" if key=="levy" else "pay an allowance to"
        lines += [f"SECTION {number}. New provision. Monthly rule for {TARGET_NAMES[key]}.",
                  f"The state shall {action} {TARGET_NAMES[key]} under the following monthly schedule in USD.",
                  line.strip(),*(["Collection is limited to positive gross income after ordinary income tax and employee premiums."] if key=="levy" else []),""]
        number+=1
    if rules:
        lines+=["Definitions for the modeled schedule",
                "income = gross monthly household income. wages = focal worker pay. cash, rent and debt use opening balances.",
                "people, children and seniors are household counts. renter and employed are indicators. month runs from 1 to 12.",
                "Firm rules use reference staff, filled jobs, payroll, local sales, opening capital and entrant status.",""]
    lines += [f"SECTION {number}. Implementation and financing.",
              "The state shall administer the schedule. Funding and responsible office remain for legislative review.",
              f"SECTION {number+1}. Effective date (assumed for simulation).",
              f"This act shall apply from {month_name[start]} 1, 2026, subject to all required approvals.",
              "The simulation ends December 31, 2026. No legislative sunset is inferred.","",
              "REVIEW NOTES (outside proposed text)"]
    lines += [item["title"]+" — "+item["note"]+"\n"+item["url"] for item in checks]
    if rejected:
        lines+=["Unresolved terms",*rejected]
    return dict(text=text,changes=changes,program=program,source=source,rejected=rejected,
                ready=bool(changes or rules) and not rejected,topics=topics,tax=tax,checks=checks,
                document="\n".join(lines),start=start)
