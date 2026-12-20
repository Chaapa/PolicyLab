"""Small numerical language for monthly transfers and charges. Never executes source."""
import ast
from functools import reduce
import operator
import re

import numpy as np

HOME = {"income", "wages", "rent", "cash", "people", "children", "seniors", "renter",
        "employed", "month", "debt"}
FIRM = {"staff", "jobs", "payroll", "sales", "capital", "month", "entrant"}
TARGETS = ("resident", "child", "senior", "worker", "levy", "company")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
       ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}


def calculate(node, values):
    """Walk a whitelist. All arithmetic uses numeric arrays and constants."""
    part = lambda arg: calculate(arg, values)
    if isinstance(node, ast.Name) and node.id in values:
        return np.asarray(values[node.id], dtype=float)
    if isinstance(node, ast.Constant) and type(node.value) in (float, int) and abs(node.value) <= 100_000_000:
        return float(node.value)
    if isinstance(node, ast.BinOp):
        if type(node.op) in (ast.Add, ast.Sub, ast.Mult):
            return OPS[type(node.op)](part(node.left), part(node.right))
        if isinstance(node.op, ast.Div) and isinstance(node.right, ast.Constant) and part(node.right) > 0:
            return part(node.left) / part(node.right)
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in OPS:
        return OPS[type(node.ops[0])](part(node.left), part(node.comparators[0]))
    if isinstance(node, ast.BoolOp):
        return reduce(np.logical_and if isinstance(node.op, ast.And) else np.logical_or,
                      (part(arg) for arg in node.values))
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.Not):
            return np.logical_not(part(node.operand))
        if isinstance(node.op, ast.USub):
            return -part(node.operand)
    if isinstance(node, ast.IfExp):
        return np.where(part(node.test), part(node.body), part(node.orelse))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        if node.func.id in ("max", "min") and 2 <= len(node.args) <= 5:
            return reduce(np.maximum if node.func.id == "max" else np.minimum,
                          (part(arg) for arg in node.args))
    raise ValueError("Check variable names, comparisons and arithmetic. Divide by positive constants only.")


def compile_rules(source):
    if not isinstance(source, str) or len(source) > 4000:
        raise ValueError("Use up to 4,000 characters for formula rules.")
    rules = {}
    for i, line in enumerate(source.splitlines(), 1):
        if not line.strip():
            continue
        target, sep, expr = line.partition("=")
        target, expr = target.strip(), expr.strip()
        if not sep or target not in TARGETS or target in rules or "#" in expr:
            raise ValueError(f"Line {i} needs one distinct target from " + ", ".join(TARGETS))
        try:
            tree = ast.parse(expr, mode="eval").body
            if len(list(ast.walk(tree))) > 100:
                raise ValueError("Expression is too complex.")
            env = FIRM if target == "company" else HOME
            with np.errstate(all="raise"):
                trial = calculate(tree, dict.fromkeys(env, 1))
            if not np.all(np.isfinite(trial)):
                raise ValueError("Expected finite amounts")
            if not any(isinstance(n,ast.Name) and n.id in env for n in ast.walk(tree)):
                if not 0 <= trial <= 1_000_000:
                    raise ValueError("Constant payment is out of range")
        except (ValueError, SyntaxError, RecursionError, ArithmeticError, TypeError) as exc:
            raise ValueError(f"Invalid formula on line {i}. Use an amount or 'amount if condition else 0'.") from exc
        rules[target] = tree
    return rules


def amount(rules, key, context):
    if key not in rules:
        return 0
    try:
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            values = np.asarray(calculate(rules[key], context), dtype=float)
            if np.any(~np.isfinite(values)) or np.any(values < 0) or np.any(values > 1_000_000):
                raise ValueError(f"{key} must return $0 to $1,000,000 per recipient per month.")
            return np.rint(values * 100).astype(np.int64)
    except ArithmeticError as exc:
        raise ValueError("Formula overflow. Check the monthly amounts.") from exc


def household_rules(rules, h, work, gross, month):
    env = dict(month=month, income=gross/100, wages=work["wages"]/100,
               people=h.size, children=h.kids, seniors=h.seniors, employed=work["employed"],
               renter=h.tenure == 3, cash=h.cash/100, rent=h.rent/100,
               debt=(h.bills+h.rent_due+h.fees)/100)
    return {k: amount(rules, k, env) for k in TARGETS if k != "company"}


def direct_extras(run, lo, hi):
    """Map grants to their actual recipients, including the focal worker when employed."""
    if not run.program:
        return 0
    frame = run.law.households
    selected = frame[frame.month.between(lo,hi)]
    people = run.residents
    homes = people.home.to_numpy()-1
    fields = ["extra_"+k for k in ("child","resident","worker","senior")]
    rates = selected.groupby("id")[fields].sum().reindex(run.people.id)
    return (rates.extra_resident.to_numpy()[homes]
            + rates.extra_worker.to_numpy()[homes]*people.focal.to_numpy()
            + rates.extra_child.to_numpy()[homes]*people.child.to_numpy()
            + rates.extra_senior.to_numpy()[homes]*people.senior.to_numpy())


def natural_grant(text):
    """A deliberately narrow, fully matched conditional sentence in either language."""
    target = r"(?:each |every |per )?(child|senior|resident|worker|renter|ребенку|на ребенка|пенсионеру|жителю|работнику|арендатору)"
    condition = r"(?:if (?:household )?income (?:is )?|при доходе (?:семьи )?)(below|under|above|ниже|меньше|выше|больше|<=|>=|<|>)\s*\$?(\d+)(?:\s*(?:per month|в месяц|долларов))?"
    s = re.sub(r"\s+", " ", text.lower().replace("ё","е").strip(" \n.!"))
    match = re.fullmatch(r"(?:pay |платить |выплачивать |выплата )?\$?(\d+)\s*(?:долларов |usd )?(?:to )?(?:каждому )?"+target+r",?\s+"+condition,s)
    if not match:
        return ""
    n, who, op, threshold = match.groups()
    who = {"ребенку":"child","на ребенка":"child","пенсионеру":"senior","жителю":"resident",
           "работнику":"worker","арендатору":"renter"}.get(who,who)
    sign = "<" if op in ("ниже","меньше","below","under") else ">" if op in ("выше","больше","above") else op
    prefix = "renter and " if who=="renter" else ""
    if who=="renter":
        who = "resident"
    return f"{who} = {n} if {prefix}income {sign} {threshold} else 0"
