"""Explanations constructed from the recorded postings only."""
from calendar import monthrange
from datetime import datetime

from .charts import LABELS, dollars, month
from .economy import WHY
from .rules import Product, Scenario

BOOK = "https://content.leg.colorado.gov/sites/default/files/2018_english_final_for_internet_1.pdf#page=85"
STUDY = "https://coag.gov/app/uploads/2023/01/Consumer-lending-study-Jan.-2023.pdf#page=26"
NAMES = {Product.BRIDGE: "Bridge", Product.FLEX: "Flex", Product.EXIT: "Closed"}


def divergent_period(a, b):
    rows = ["loan", "charge", "unpaid", "cash", "product_code"]
    mask = (a[rows] != b[rows]).any(axis=1)
    if mask.any():
        return mask[mask].index[0]
    return a.index[-1]


def description(row):
    if row.loan > 0:
        name = "Bridge" if row.product_code == 1 else "Flex"
        return f"{name} from outlet {int(row.lender)}"
    if row.unpaid > 0:
        return "Carry the unpaid balance"
    return "Cover bills without borrowing"


def offers(row, lenders, label):
    content = [f'<div><h3>{label}</h3><b>{description(row)}</b>']
    gift = (f"Gift available up to {dollars(row.gift_limit)}, used {dollars(row.gift)}"
            if row.gift_limit else "No family gift available")
    content.append(f'<div class="pl-offer"><p>{gift}</p><p>No loan · score {dollars(row.carry_score)}</p></div>')
    for f in lenders.itertuples():
        i = f.firm_id
        amount = row[f"offer_{i}"]
        price = row[f"price_{i}"]
        reason = WHY[row[f"reason_{i}"]]
        terms = ""
        if amount > 0:
            terms = (f"{dollars(amount)} + {dollars(price)} fee · due {row.due_date}"
                     f"<br>Score {dollars(row[f'score_{i}'])} · uncovered {dollars(row.gap - amount)}")
        content.append(f'<div class="pl-offer"><b>Outlet {i} · {NAMES[f.product]}</b>'
                       f'<p>{terms}</p><p>{reason}</p></div>')
    content.append("</div>")
    return "".join(content)


def explanation(row, cfg, cap):
    d = datetime.strptime(row.name, "%Y-%m")
    days = monthrange(d.year, d.month)[1]
    cash = (f'{dollars(row.cash0)} + {dollars(row.income)} + {dollars(row.transfers)}'
            f' − {dollars(row.tax)} + {dollars(row.gift)} + {dollars(row.loan)}'
            f' − {dollars(row.principal_paid)} − {dollars(row.fees_paid)}'
            f' − {dollars(row.late_paid)} − {dollars(row.bills_paid)}')
    bills = (f'{dollars(row.essentials)} + {dollars(row.shock)} + {dollars(row.unpaid0)}'
             f' − {dollars(row.bills_paid)}')
    fee = "No new contract"
    if row.product_code == 1:
        fee = f"Bridge · {cfg['bridge_bp']/100:g}% of {dollars(row.loan)}, half up"
        if cap:
            fee += (f", capped at {cfg['cap_bp']/100:g}% × {days}/365 × {dollars(row.loan)}, "
                    "rounded down to cents")
    if row.product_code == 2:
        fee = f"Flex · {cfg['flex_bp']/100:g}% of {dollars(row.loan)}, half up"
    return {
        "cash0": "Previous closing cash, or the initial donor reserve",
        "income": f"Gross wages after {dollars(row.lost_wages)} of lost shifts",
        "transfers": "Scenario transfer assigned once per household",
        "tax": f"Gross wages × {cfg['tax_bp']/100:g}%, truncated to cents",
        "principal_paid": f"Principal first, limited to {dollars(row.principal0)} outstanding",
        "fees_paid": f"Previous contract fee due {dollars(row.fee_due0)}, limited to cash after principal",
        "late_paid": f"Payment against {dollars(row.late_due0)} of prior penalties",
        "unpaid0": "Last month’s unpaid bills, excluding penalties",
        "essentials": "Housing plus a household-size allowance and a fixed cost adjustment",
        "shock": "Keyed monthly emergency bill, shared by all branches",
        "gift": f"Free family support up to {dollars(row.gift_limit)} before new credit",
        "gap": "Bills due less available cash after old debt, taxes and family help, floored at zero",
        "loan": f"{description(row)}. Limited to the gap, the product ceiling and one-quarter of net income",
        "charge": fee, "bills_paid": "The smaller of all bills due and available cash including credit",
        "cash": cash, "unpaid": bills,
        "principal": f"{dollars(row.principal0)} + {dollars(row.loan)} − {dollars(row.principal_paid)}",
        "fee_due": f"{dollars(row.fee_due0)} + {dollars(row.charge)} − {dollars(row.fees_paid)}",
        "late_due": f"{dollars(row.late_due0)} + {dollars(row.penalty)} − {dollars(row.late_paid)}",
    }


FIELDS = [("cash0", "Opening cash"), ("income", "Gross wages"), ("transfers", "Transfers"),
          ("tax", "Tax paid"), ("principal_paid", "Principal paid"), ("fees_paid", "Loan fees paid"),
          ("late_paid", "Penalty paid"), ("unpaid0", "Prior unpaid bills"), ("essentials", "Essentials"),
          ("shock", "Unexpected bill"), ("gift", "Family gift"), ("gap", "Gap before credit"),
          ("loan", "New loan"), ("charge", "New loan fee"), ("bills_paid", "Bills paid"),
          ("cash", "Closing cash"), ("unpaid", "Unpaid bills"), ("principal", "Principal owed"),
          ("fee_due", "Fees owed"), ("late_due", "Penalties owed")]


def story(a, b, profile, people, firms, scenario, cfg):
    labels = [LABELS[Scenario.BASE], LABELS[scenario]]
    menus = [firms[(firms.period == a.name) & (firms.scenario == s)] for s in (Scenario.BASE, scenario)]
    adults = people[people.role == "Adult"].age
    age = f"{adults.min()//10*10}–{adults.max()//10*10+9}"
    head = (f'<span class="pl-label">Paired journals · H{int(profile.household_id)} · {month(a.name)}</span>'
            f'<h2>{profile.profile}</h2><p>{profile.adults} {"adult" if profile.adults == 1 else "adults"} aged {age}'
            f' · {profile.children} {"child" if profile.children == 1 else "children"}'
            f' · {profile.region} · {profile.sector} · {profile.housing}</p>')
    if a.gap == b.gap and a.loan != b.loan:
        head += (f'<div class="pl-note">Both paths start with a {dollars(a.gap)} gap after any family help. '
                 f'New credit changes from {dollars(a.loan)} to {dollars(b.loan)}. '
                 f'Unpaid bills change from {dollars(a.unpaid)} to {dollars(b.unpaid)}.</div>')
    accounting = [explanation(r, cfg, bool(f.cap.iloc[0])) for r, f in zip((a, b), menus)]
    rows = []
    for field, name in FIELDS:
        if field in ("late_paid", "late_due") and not cfg["late_fee"]:
            continue
        cls = ' class="pl-diff"' if a[field] != b[field] else ""
        cells = []
        for j, r in enumerate((a, b)):
            cells.append(f'<td><details class="pl-amount"><summary>{dollars(r[field])}</summary>'
                         f'<p>{accounting[j][field]}.<br>H{int(profile.household_id)} / {a.name} / {field}'
                         f'<br><a href="#model-rules">Model rules</a></p></details></td>')
        rows.append(f'<tr{cls}><td>{name}</td>{"".join(cells)}</tr>')
    table = (f'<table class="pl-log"><thead><tr><th>USD · select an amount</th><th>{labels[0]}</th>'
             f'<th>{labels[1]}</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')
    options = "".join(offers(r, m, name) for r, m, name in zip((a, b), menus, labels))
    decision = (f'<div class="pl-compare">{options}</div><div class="pl-note">'
                f'Lower scores take priority. Add the contract fee, {dollars(cfg["hassle"])} for taking a loan, '
                f'{cfg["gap_weight_bp"]/100:g}% of the uncovered bill and {dollars(cfg["late_fee"])} '
                'if any bills remain unpaid. The hassle and uncovered-bill weight are decision inputs only.'
                '<p>A funding lottery can rule out a preferred offer. Equal scores favor carrying the bill, '
                'then the lower outlet number.</p></div>')
    return f'<div class="pl-panel">{head}{table}{decision}</div>'
