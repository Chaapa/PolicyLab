"""Portable report and components shared with the Streamlit viewer."""
import json
from pathlib import Path

import pandas as pd

from .charts import LABELS, distribution, dollars, month, timeline
from .metrics import GROUPS
from .rules import SYNTHETIC, Scenario
from .story import BOOK, STUDY, NAMES, divergent_period, story

STYLE = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
MARK = ('<span class="pl-brand"><svg xmlns="http://www.w3.org/2000/svg" style="width:32px" viewBox="0 0 34 34" aria-hidden="true">'
        '<rect width="34" height="34" rx="9" fill="#00796C"/><path d="M8 25V10H20L26 16M8 25L19 14" '
        'fill="none" stroke="white" stroke-width="2.8" stroke-linecap="round"/>'
        '<circle cx="24" cy="23" r="3" fill="#E4AE57"/></svg>PolicyLab</span>')


def header(cfg):
    return (f'<div class="pl-top">{MARK}<div class="pl-chiprow"><span class="pl-chip">{SYNTHETIC}</span>'
            f'<small>{cfg["households"]:,} households · Jan 2018 – Dec 2019 · Seed {cfg["seed"]}'
            ' · No historical calibration</small></div></div>'
            '<h1>Who pays less, and who falls behind?</h1>'
            f'<p>A {cfg["cap_bp"]/100:g}% annual rate cap on new Bridge loans starts in February 2019. '
            'Compare each household with its own path under the original rules.</p>')


def cards(result):
    u = result["any_unpaid"]
    cost = result["cost"]
    paid = result["paid"]
    cards = [
        ("Lower charges", f'{cost["lower"]:,}', f'{cost["higher"]:,} higher · {cost["same"]:,} unchanged'),
        ("Paid less in fees", f'{paid["lower"]:,}', f'{paid["higher"]:,} paid more · cash payments'),
        ("New shortfalls", f'{u["higher"]:,}', f'{u["lower"]:,} households avoided a shortfall'),
        ("Any unpaid bills", f'{u["delta_pp"]:+.2f} pp', f'{u["base"]:,} → {u["policy"]:,} households'),
    ]
    content = "".join(f'<div class="pl-card">{label}<strong>{value}</strong><small>{sub}</small></div>'
                      for label, value, sub in cards)
    return f'<div class="pl-kpis">{content}</div>'


def overview(a, b, groups, result, field="income_group", metric="cost"):
    group = groups[(groups.field == field) & (groups.metric == metric)]
    summary = (f'<div class="pl-panel"><h3>What changed for lenders?</h3>'
               f'<p>New contracts and cash operating results in the selected window.</p>'
               '<table class="pl-log"><tr><th>Market</th><th>No reform</th><th>Policy</th></tr>')
    borrowers = result["borrower"]
    summary += (f'<tr><td>Distinct borrowers</td><td>{borrowers["base"]:,}</td>'
                f'<td>{borrowers["policy"]:,}</td></tr>')
    for col, label in [("loans", "Loans"), ("issued", "Principal issued"), ("profit", "Operating result"),
                       ("no_offer", "Gaps with no offer")]:
        def fmt(n):
            return dollars(n, 0) if col in ("issued", "profit") else f"{n:,}"
        summary += f"<tr><td>{label}</td><td>{fmt(a[col].sum())}</td><td>{fmt(b[col].sum())}</td></tr>"
    summary += ('</table><p>Gaps count household-months. A smaller loan can leave bills unpaid.</p></div>')
    return (cards(result) + '<div class="pl-grid">' + timeline(a, b) + timeline(a, b, "bills")
            + distribution(group, metric, GROUPS[field]) + summary + '</div>')


def sources(cfg):
    return f"""<div class="pl-divider" id="model-rules"><h2>Model rules and limits</h2>
    <p>Scenario assumptions · Synthetic profiles and offers. Model estimates · All outcomes in this report.
    No observed household records or causal estimates are used.</p>
    <details open><summary>How to read the comparison</summary>
    A new shortfall means bills were unpaid in at least one month under the selected policy and
    never under the baseline during the comparison window. The reverse counts as avoided.
    Net change is measured in percentage points across the same original households.
    Charges include new loan fees and penalties incurred. Cash fees paid include payments on older
    contracts, exclude principal and omit amounts still owing at the end. Neither measure ranks welfare.
    </details>
    <details><summary>Contract terms and sources</summary>
    Bridge lends up to {dollars(cfg['bridge_limit'])} for a fee of {cfg['bridge_bp']/100:g}%.
    Under the cap this fee cannot exceed principal × {cfg['cap_bp']/100:g}% × actual days / 365,
    rounded down to cents. Flex has a {dollars(cfg['flex_limit'])} limit, a {cfg['flex_bp']/100:g}% fee
    and a {cfg['flex_access_pct']}% eligibility threshold. These fictional contracts mature on the
    first of the next month. Only new offers change. Unpaid bills carry a {dollars(cfg['late_fee'])}
    monthly penalty. Operating costs and funding capacity are assumed.
    The <a href="{BOOK}" target="_blank" rel="noopener">Colorado 2018 Blue Book, pp. 79–81</a>
    motivates the policy switch. The <a href="{STUDY}" target="_blank" rel="noopener">2023 lending study,
    §2.1</a> motivates product substitution. Neither validates these prices or repayment schedules.
    The legal adapter remains inactive. See docs/model-card.md in the project.</details></div>"""


def render(folder):
    def load(name):
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))

    cfg = load("manifest")["config"]
    metrics = load("metrics")
    periods, firms, hh, people, traces, groups = (
        pd.read_parquet(folder / f"{name}.parquet") for name in
        ("periods", "firms", "households", "persons", "traces", "groups"))
    buttons, panels = [], []
    for i, scenario in enumerate((Scenario.RESPONSE, Scenario.FIXED, Scenario.REPEAL)):
        result = metrics[scenario]
        hid = result["examples"].get("Lower cost and a new shortfall", next(iter(result["examples"].values())))
        sample = traces[traces.household_id == hid]
        a, b = [sample[sample.scenario == s].set_index("period") for s in (Scenario.BASE, scenario)]
        d = divergent_period(a, b)
        base, policy = [periods[(periods.scenario == s) & (periods.period >= "2019-02")]
                        for s in (Scenario.BASE, scenario)]
        first = firms[(firms.scenario == scenario) & (firms.period == "2019-02")]
        menu = " · ".join(f"Outlet {r.firm_id} → {NAMES[r.product]}" for r in first.itertuples())
        if scenario == Scenario.REPEAL:
            menu += f" · Repeal in {month(cfg['repeal'][:7])}"
        buttons.append(f'<button aria-pressed="{str(i == 0).lower()}" onclick="show({i})">{LABELS[scenario]}</button>')
        panel = (f'<section {"" if not i else "hidden"}><div class="pl-label">Feb–Dec 2019 · Model estimates</div>'
                 f'<p>February menu · {menu}</p>'
                 + overview(base, policy, groups[groups.scenario == scenario], result)
                 + '<div class="pl-divider"><h2>Follow one household</h2>'
                 '<p>Illustrative case selected from the paired journals. Select an amount to inspect its calculation.</p></div>'
                 + story(a.loc[d], b.loc[d], hh[hh.household_id == hid].iloc[0],
                         people[people.household_id == hid], firms, scenario, cfg) + '</section>')
        panels.append(panel)
    html = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>PolicyLab · Synthetic demo</title><style>body{background:#f5f6f2;margin:0}'
            'main{max-width:1160px;margin:auto;padding:28px 4vw 60px}section[hidden]{display:none}'
            + STYLE + '</style></head><body><main class="pl">' + header(cfg)
            + '<nav class="pl-tabs">' + "".join(buttons) + '</nav>' + "".join(panels)
            + sources(cfg) + '</main><script>function show(i){document.querySelectorAll("section")'
            '.forEach((el,j)=>el.hidden=j!==i);document.querySelectorAll("button").forEach((el,j)=>'
            'el.setAttribute("aria-pressed",j===i))}</script></body></html>')
    (folder / "report.html").write_text(html, encoding="utf-8")
